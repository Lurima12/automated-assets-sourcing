#!/usr/bin/env python3
"""kit_tool.py — stdlib-only helper for Automated Assets Sourcing kits.

Commands:
  python3 kit_tool.py init <kit>      create folders, scan files, draft/refresh manifest.json
  python3 kit_tool.py ingest <kit>    move files from inbox/ into slot folders by SLOTID prefix
  python3 kit_tool.py verify <kit>    validate manifest, files, media type, licences, safety
  python3 kit_tool.py credits <kit>   write credits.md from manifest.json

Exit codes: 0 ok, 1 verification errors, 2 usage/IO error.
Safety: rejects executables, scripts, installers, macro-enabled documents and
scripted/zip-traversal archives by extension, magic bytes and zip inspection.
It never executes or extracts a downloaded file.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import io
import json
import re
import shutil
import struct
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

SCHEMA = "asset-kit/1"
SLOT_FOLDERS = ["01-images", "02-fonts", "03-icons", "04-textures", "05-templates", "06-mockups"]
PREFIX_DIR = {
    "IMG": "01-images",
    "FONT": "02-fonts",
    "ICON": "03-icons",
    "TEX": "04-textures",
    "TPL": "05-templates",
    "MOCK": "06-mockups",
}
PREFIX_KIND = {
    "IMG": "image",
    "FONT": "font",
    "ICON": "icon",
    "TEX": "texture",
    "TPL": "template",
    "MOCK": "mockup",
}
FOLDER_KIND = {v: PREFIX_KIND[k] for k, v in PREFIX_DIR.items()}
KIT_FOLDERS = ["00-brief"] + SLOT_FOLDERS + ["inbox", "references"]
SLOT_RE = re.compile(r"^([A-Z]+-\d+)(?:[_-]|$)")

UNSAFE_EXTS = {
    # executables / installers / system components
    ".exe", ".msi", ".msp", ".dll", ".com", ".scr", ".pif", ".cpl", ".msc",
    ".bat", ".cmd", ".ps1", ".psm1", ".vbs", ".vbe", ".wsf", ".wsh", ".hta",
    ".lnk", ".reg", ".scf", ".jar", ".war", ".apk", ".dmg", ".pkg", ".app",
    ".deb", ".rpm", ".appimage", ".iso", ".img", ".chm", ".swf",
    # scripts
    ".sh", ".bash", ".zsh", ".csh", ".py", ".pyw", ".rb", ".pl", ".php",
    ".js", ".jse", ".mjs", ".cjs",
    # macro-enabled / legacy office documents
    ".docm", ".xlsm", ".pptm", ".dotm", ".xltm", ".potm", ".xlam", ".ppam",
    ".sldm", ".xla", ".doc", ".xls", ".ppt",
}


def _today():
    return datetime.date.today().isoformat()


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# --------------------------------------------------------------------------- #
# Media detection (bytes only, never executes anything)
# --------------------------------------------------------------------------- #

def _png_dims(data):
    if len(data) >= 24 and data[12:16] == b"IHDR":
        return struct.unpack(">II", data[16:24])
    return None, None


def _jpeg_dims(data):
    i, n = 2, len(data)
    sof = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}
    while i + 9 < n:
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker == 0xFF:
            i += 1
            continue
        if marker in (0xD8, 0x01, 0xD9) or 0xD0 <= marker <= 0xD7:
            i += 2
            continue
        seglen = struct.unpack(">H", data[i + 2:i + 4])[0]
        if marker in sof and i + 9 <= n:
            h, w = struct.unpack(">HH", data[i + 5:i + 9])
            return w, h
        i += 2 + seglen
    return None, None


def _webp_dims(data):
    chunk = data[12:16]
    if chunk == b"VP8X" and len(data) >= 30:
        w = 1 + int.from_bytes(data[24:27], "little")
        h = 1 + int.from_bytes(data[27:30], "little")
        return w, h
    if chunk == b"VP8 " and len(data) >= 30:
        w = struct.unpack("<H", data[26:28])[0] & 0x3FFF
        h = struct.unpack("<H", data[28:30])[0] & 0x3FFF
        return w, h
    if chunk == b"VP8L" and len(data) >= 25:
        bits = int.from_bytes(data[21:25], "little")
        w = 1 + (bits & 0x3FFF)
        h = 1 + ((bits >> 14) & 0x3FFF)
        return w, h
    return None, None


def _svg_dims(root):
    def num(v):
        if v is None:
            return None
        m = re.match(r"^\s*([0-9.]+)\s*(px)?\s*$", str(v))
        return int(float(m.group(1))) if m else None

    w = num(root.get("width"))
    h = num(root.get("height"))
    vb = root.get("viewBox")
    if vb:
        parts = re.split(r"[ ,]+", vb.strip())
        if len(parts) == 4:
            try:
                vw, vh = float(parts[2]), float(parts[3])
                if w is None and h is None:
                    return int(round(vw)), int(round(vh))
                if w is None and h is not None and vh:
                    w = int(round(h * vw / vh))
                if h is None and w is not None and vw:
                    h = int(round(w * vh / vw))
            except ValueError:
                pass
    return w, h


def _sniff_archive(data):
    """Inspect zip central directory without extracting. Returns unsafe reason or None."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            names = zf.namelist()
    except Exception:
        return None
    for name in names:
        norm = name.replace("\\", "/")
        if norm.startswith("/") or re.match(r"^[A-Za-z]:", norm) or ".." in norm.split("/"):
            return "archive contains unsafe path: %s" % name
        ext = Path(norm).suffix.lower()
        if ext in UNSAFE_EXTS:
            return "archive contains active file type (%s): %s" % (ext, name)
    return None


def detect_media(path):
    """Inspect a file's bytes. Returns dict: media_type, family, width, height, unsafe."""
    data = path.read_bytes()
    ext = path.suffix.lower()

    def res(mt, family, w=None, h=None, unsafe=None):
        return {"media_type": mt, "family": family, "width": w, "height": h, "unsafe": unsafe}

    if ext in UNSAFE_EXTS:
        return res("application/octet-stream", "unsafe", unsafe="disallowed active file extension %s" % ext)

    if data[:2] == b"MZ":
        return res("application/x-msdownload", "unsafe", unsafe="Windows executable (MZ/PE header)")
    if data[:4] == b"\x7fELF":
        return res("application/x-executable", "unsafe", unsafe="ELF executable")
    if data[:4] in (b"\xfe\xed\xfa\xce", b"\xfe\xed\xfa\xcf", b"\xce\xfa\xed\xfe", b"\xcf\xfa\xed\xfe"):
        return res("application/x-mach-binary", "unsafe", unsafe="Mach-O executable")
    if data[:4] == b"\xca\xfe\xba\xbe":
        return res("application/java-archive", "unsafe", unsafe="Java class / universal binary (0xCAFEBABE)")

    head = data[:4096]
    low = head.lstrip(b"\xef\xbb\xbf \t\r\n").lower()
    if low.startswith(b"#!"):
        return res("text/x-shellscript", "unsafe", unsafe="script file (shebang line)")

    if data[:8] == b"\x89PNG\r\n\x1a\n":
        w, h = _png_dims(data)
        return res("image/png", "image", w, h)
    if data[:3] == b"\xff\xd8\xff":
        w, h = _jpeg_dims(data)
        return res("image/jpeg", "image", w, h)
    if data[:6] in (b"GIF87a", b"GIF89a") and len(data) >= 10:
        w, h = struct.unpack("<HH", data[6:10])
        return res("image/gif", "image", w, h)
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        w, h = _webp_dims(data)
        return res("image/webp", "image", w, h)

    if data[:4] in (b"wOFF", b"wOF2", b"OTTO", b"ttcf") or data[:4] in (b"\x00\x01\x00\x00", b"true"):
        mt = {
            b"wOFF": "font/woff",
            b"wOF2": "font/woff2",
            b"OTTO": "font/otf",
            b"ttcf": "font/collection",
            b"\x00\x01\x00\x00": "font/ttf",
            b"true": "font/ttf",
        }[data[:4]]
        return res(mt, "font")

    if data[:5] == b"%PDF-":
        return res("application/pdf", "pdf")

    if data[:4] in (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08"):
        unsafe = _sniff_archive(data)
        return res("application/zip", "unsafe" if unsafe else "archive", unsafe=unsafe)

    if low.startswith(b"<!doctype html") or low.startswith(b"<html"):
        return res("text/html", "html")

    if low.startswith(b"<?xml") or low.startswith(b"<svg") or b"<svg" in low:
        text = data.decode("utf-8", "replace")
        if re.search(r"<script\b", text, re.I) or re.search(r"\son[a-z]+\s*=", text, re.I) or "javascript:" in text.lower():
            return res("image/svg+xml", "unsafe", unsafe="SVG contains script or event handler")
        try:
            root = ET.fromstring(text)
            if root.tag.split("}")[-1].lower() == "svg":
                w, h = _svg_dims(root)
                return res("image/svg+xml", "image", w, h)
        except Exception:
            pass
        return res("application/xml", "unknown")

    try:
        data[:512].decode("utf-8")
        return res("text/plain", "text")
    except UnicodeDecodeError:
        return res("application/octet-stream", "unknown")


def technical_for(path):
    det = detect_media(path)
    tech = {
        "bytes": path.stat().st_size,
        "sha256": sha256_of(path),
        "media_type": det["media_type"],
        "width": det["width"],
        "height": det["height"],
    }
    return tech, det


def safe_resolve(kit, rel):
    try:
        p = (kit / rel).resolve()
        k = kit.resolve()
    except Exception:
        return None
    if p == k or k in p.parents:
        return p
    return None


def load_manifest(kit):
    mp = kit / "manifest.json"
    if not mp.exists():
        return None
    return json.loads(mp.read_text(encoding="utf-8"))


# --------------------------------------------------------------------------- #
# init
# --------------------------------------------------------------------------- #

def cmd_init(kit):
    kit = Path(kit).resolve()
    kit.mkdir(parents=True, exist_ok=True)
    for f in KIT_FOLDERS:
        (kit / f).mkdir(exist_ok=True)
    mp = kit / "manifest.json"
    manifest = None
    if mp.exists():
        try:
            manifest = json.loads(mp.read_text(encoding="utf-8"))
        except Exception as exc:
            print("ERROR manifest.json is not valid JSON: %s" % exc)
            return 2
    if manifest is None:
        manifest = {
            "schema": SCHEMA,
            "created": _today(),
            "project": kit.name,
            "tier": "",
            "deliverable": {},
            "slots": [],
            "references": [],
            "blocked": [],
        }
    manifest["schema"] = SCHEMA
    manifest.setdefault("slots", [])
    manifest.setdefault("references", [])
    manifest.setdefault("blocked", [])

    by_file = {s.get("file"): s for s in manifest["slots"] if s.get("file")}
    declared_extra = set()
    for s in manifest["slots"]:
        for ef in (s.get("extra_files") or []):
            declared_extra.add(ef)
    added = refreshed = 0
    for folder in SLOT_FOLDERS:
        d = kit / folder
        for p in sorted(d.iterdir()):
            if not p.is_file() or p.name.startswith("."):
                continue
            rel = p.relative_to(kit).as_posix()
            if rel in declared_extra:
                continue
            try:
                tech, det = technical_for(p)
            except Exception as exc:
                print("SKIP %s — unreadable (%s)" % (rel, exc))
                continue
            slot = by_file.get(rel)
            if slot is not None:
                slot["technical"] = tech
                refreshed += 1
                continue
            m = SLOT_RE.match(p.name)
            slot_id = m.group(1) if m else "UNASSIGNED"
            kind = FOLDER_KIND.get(folder, "image")
            slot = {
                "slot_id": slot_id,
                "role": "",
                "kind": kind,
                "spec": {},
                "priority": "must",
                "status": "needs-review",
                "origin": "downloaded",
                "file": rel,
                "source": {
                    "provider": "",
                    "page_url": "",
                    "download_url": "",
                    "title": "",
                    "author": "",
                },
                "license": {
                    "name": "UNKNOWN",
                    "url": "",
                    "seen": "",
                    "commercial": False,
                    "modify": False,
                    "attribution_required": False,
                    "attribution_text": "",
                },
                "technical": tech,
                "curation": {
                    "score": 0,
                    "why": "",
                    "alternates_reviewed": 0,
                    "alternates_kept": 0,
                },
                "notes": "auto-added by kit_tool init — fill curation + source + licence, then verify",
            }
            if det.get("unsafe"):
                slot["status"] = "blocked"
                slot["notes"] = "UNSAFE FILE: %s — remove from the kit" % det["unsafe"]
            manifest["slots"].append(slot)
            by_file[rel] = slot
            added += 1

    known_refs = {r.get("path") for r in manifest["references"]}
    ref_dir = kit / "references"
    for p in sorted(ref_dir.rglob("*")):
        if p.is_file() and p.name != "README.md":
            rel = p.relative_to(kit).as_posix()
            if rel not in known_refs:
                manifest["references"].append({"name": p.stem, "path": rel, "notes": ""})

    mp.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("init: %s" % kit)
    print("  slots added: %d, refreshed: %d, total: %d" % (added, refreshed, len(manifest["slots"])))
    print("  next: fill source/licence fields in manifest.json, then run: python3 kit_tool.py verify %s" % kit)
    return 0


# --------------------------------------------------------------------------- #
# ingest
# --------------------------------------------------------------------------- #

def cmd_ingest(kit):
    kit = Path(kit).resolve()
    inbox = kit / "inbox"
    if not inbox.is_dir():
        print("ingest: no inbox/ folder in %s" % kit)
        return 0
    moved = []
    skipped = []
    for p in sorted(inbox.iterdir()):
        if not p.is_file() or p.name.startswith("."):
            continue
        ext = p.suffix.lower()
        det = detect_media(p)
        if ext in UNSAFE_EXTS or det.get("unsafe"):
            skipped.append((p.name, "UNSAFE file (%s) — left in inbox, do not open" % (det.get("unsafe") or ext)))
            continue
        m = SLOT_RE.match(p.name)
        if not m or m.group(1).split("-")[0] not in PREFIX_DIR:
            skipped.append((p.name, "name does not start with a slot ID like IMG-01_"))
            continue
        folder = PREFIX_DIR[m.group(1).split("-")[0]]
        dest = kit / folder / p.name
        if dest.exists():
            skipped.append((p.name, "destination already exists: %s" % dest.relative_to(kit).as_posix()))
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(p), str(dest))
        moved.append("%s -> %s" % (p.name, dest.relative_to(kit).as_posix()))
    for x in moved:
        print("moved  " + x)
    for name, why in skipped:
        print("SKIP   %s — %s" % (name, why))
    print("ingest: %d moved, %d skipped" % (len(moved), len(skipped)))
    if moved:
        return cmd_init(kit)
    return 0


# --------------------------------------------------------------------------- #
# verify
# --------------------------------------------------------------------------- #

def cmd_verify(kit):
    kit = Path(kit).resolve()
    errors, warnings = [], []

    def err(msg):
        errors.append(msg)

    def warn(msg):
        warnings.append(msg)

    try:
        manifest = load_manifest(kit)
    except Exception as exc:
        print("ERROR manifest.json is not valid JSON: %s" % exc)
        return 1
    if manifest is None:
        print("ERROR manifest.json not found in %s" % kit)
        return 1
    if manifest.get("schema") != SCHEMA:
        err("manifest schema must be '%s'" % SCHEMA)

    slots = manifest.get("slots")
    if not isinstance(slots, list) or not slots:
        err("manifest has no slots")
        slots = []

    blocked_list = manifest.get("blocked") or []
    blocked_ids = {}
    for b in blocked_list:
        sid = b.get("slot_id")
        if not sid or not (b.get("reason") or "").strip():
            err("blocked[] entry missing slot_id or reason")
        else:
            blocked_ids[sid] = b

    counts = {"ready": 0, "needs-review": 0, "blocked": 0, "missing": 0}
    seen_ids = set()
    for i, slot in enumerate(slots):
        sid = slot.get("slot_id") or "slot#%d" % (i + 1)
        if sid in seen_ids:
            err("%s: duplicate slot_id" % sid)
        seen_ids.add(sid)
        status = slot.get("status", "")
        if status not in counts:
            err("%s: invalid status %r (use ready|needs-review|blocked|missing)" % (sid, status))
            continue
        counts[status] += 1
        kind = slot.get("kind") or PREFIX_KIND.get(sid.split("-")[0], "")
        if not kind:
            err("%s: missing kind" % sid)
        origin = slot.get("origin", "downloaded")
        if origin not in ("downloaded", "generated"):
            err("%s: origin must be 'downloaded' or 'generated' (got %r)" % (sid, origin))
        if origin == "generated":
            if not slot.get("generated_with"):
                warn("%s: generated asset — record generated_with" % sid)
            if status == "ready" and not slot.get("approved_by_user"):
                warn("%s: generated asset marked ready without approved_by_user" % sid)
            if status == "ready":
                warn("%s: generated asset counted as ready — downloaded assets are the default" % sid)

        file_rel = slot.get("file")
        for ef in slot.get("extra_files") or []:
            ep = safe_resolve(kit, ef) if isinstance(ef, str) else None
            if ep is None or not ep.is_file():
                err("%s: extra file missing: %s" % (sid, ef))
            else:
                edet = detect_media(ep)
                if edet.get("unsafe"):
                    err("%s: UNSAFE extra file rejected (%s): %s" % (sid, edet["unsafe"], ef))
        if status in ("ready", "needs-review"):
            if not file_rel:
                err("%s: status '%s' requires a file" % (sid, status))
            else:
                p = safe_resolve(kit, file_rel)
                if p is None:
                    err("%s: file path escapes kit: %s" % (sid, file_rel))
                elif not p.is_file():
                    err("%s: file missing: %s" % (sid, file_rel))
                else:
                    st = p.stat()
                    if st.st_size == 0:
                        err("%s: file is empty: %s" % (sid, file_rel))
                    det = detect_media(p)
                    tech = slot.get("technical") or {}
                    if det.get("unsafe"):
                        err("%s: UNSAFE FILE rejected (%s): %s" % (sid, det["unsafe"], file_rel))
                    else:
                        fam = det["family"]
                        if kind == "font":
                            if fam != "font":
                                err("%s: declared font but file is %s: %s" % (sid, det["media_type"], file_rel))
                        elif fam == "html":
                            err("%s: file looks like HTML, not %s: %s" % (sid, kind, file_rel))
                        elif fam == "image":
                            pass
                        elif fam in ("pdf", "archive") and kind in ("template", "mockup"):
                            warn("%s: %s is an archive/pdf — confirm the user can open it as a template" % (sid, file_rel))
                        else:
                            err("%s: %s file has media type %s, not a valid %s: %s" % (sid, kind, det["media_type"], kind, file_rel))

                        if tech:
                            if tech.get("sha256") and tech["sha256"] != sha256_of(p):
                                err("%s: sha256 mismatch — file changed after init; re-run init" % sid)
                            if tech.get("bytes") is not None and tech["bytes"] != st.st_size:
                                err("%s: byte size mismatch — re-run init" % sid)
                        else:
                            warn("%s: technical block missing — run init" % sid)

                        spec = slot.get("spec") or {}
                        w, h = det.get("width"), det.get("height")
                        if kind != "font" and fam == "image":
                            for dim, have, key in (("width", w, "min_width"), ("height", h, "min_height")):
                                need = spec.get(key)
                                if not need:
                                    continue
                                if have is None:
                                    warn("%s: cannot read %s to check %s %s" % (sid, dim, key, need))
                                elif have < int(need):
                                    msg = "%s: %s %d < %s %d" % (sid, dim, have, key, int(need))
                                    if status == "ready":
                                        err(msg)
                                    else:
                                        warn(msg)

                    base = p.name
                    if not (base.startswith(sid + "_") or base.startswith(sid + "-")):
                        warn("%s: filename does not start with '%s_': %s" % (sid, sid, base))
                        if sid == "UNASSIGNED":
                            err("%s: filename must start with a slot ID like IMG-01_: %s" % (sid, base))

                    lic = slot.get("license") or {}
                    src = slot.get("source") or {}
                    lic_name = (lic.get("name") or "").strip()
                    if status == "ready":
                        cur = slot.get("curation") or {}
                        if not (cur.get("why") or "").strip():
                            warn("%s: ready slot has no curation.why — record why it fits the brief" % sid)
                        if origin == "downloaded" and not str(src.get("page_url", "")).startswith(("http://", "https://")):
                            err("%s: ready requires source.page_url" % sid)
                        if origin == "downloaded" and not (src.get("author") or "").strip():
                            err("%s: ready requires source.author" % sid)
                        if not lic_name or lic_name.upper() in ("UNKNOWN", "TBD"):
                            err("%s: ready requires a licence name" % sid)
                        if not lic.get("seen"):
                            err("%s: ready requires license.seen (date)" % sid)
                        if lic.get("commercial") is not True:
                            err("%s: licence must allow commercial use (license.commercial = true)" % sid)
                        if lic.get("modify") is not True:
                            err("%s: licence must allow modification (license.modify = true)" % sid)
                        if lic.get("attribution_required") and not (lic.get("attribution_text") or "").strip():
                            err("%s: attribution required but attribution_text is empty" % sid)
                    else:
                        if not lic_name or lic_name.upper() in ("UNKNOWN", "TBD"):
                            warn("%s: needs-review — licence not recorded yet" % sid)
                        if origin == "downloaded" and not src.get("page_url"):
                            warn("%s: needs-review — source page not recorded" % sid)
        else:  # blocked / missing
            if slot.get("file"):
                warn("%s: %s slot still lists a file (%s) — remove it" % (sid, status, slot.get("file")))
                p = safe_resolve(kit, slot["file"])
                if p is not None and p.is_file():
                    det = detect_media(p)
                    if det.get("unsafe"):
                        err("%s: UNSAFE FILE rejected (%s): %s — remove it from the kit" % (sid, det["unsafe"], slot["file"]))
            if sid not in blocked_ids and not (slot.get("notes") or "").strip():
                err("%s: %s slot needs a note or a blocked[] entry with reason" % (sid, status))

    refs = manifest.get("references") or []
    for r in refs:
        rp = r.get("path")
        if not rp:
            err("references[] entry missing path")
            continue
        full = safe_resolve(kit, rp)
        if full is None or not full.exists():
            err("reference path missing: %s" % rp)
    if refs and not (kit / "references" / "README.md").exists():
        warn("references/README.md missing — write the style-cue notes")
    if (not refs) and (kit / "references").is_dir() and not (kit / "references" / "README.md").exists():
        if any(p for p in (kit / "references").iterdir()):
            warn("references/README.md missing — write the style-cue notes")

    if slots and not (kit / "credits.md").exists():
        warn("credits.md missing — run: python3 kit_tool.py credits <kit>")

    for w in warnings:
        print("WARN  " + w)
    for e in errors:
        print("ERROR " + e)
    print(
        "verify: %d slot(s) — ready %d, needs-review %d, blocked %d, missing %d"
        % (len(slots), counts["ready"], counts["needs-review"], counts["blocked"], counts["missing"])
    )
    print(
        "RESULT: %s (%d error%s, %d warning%s)"
        % ("FAIL" if errors else "PASS", len(errors), "" if len(errors) == 1 else "s", len(warnings), "" if len(warnings) == 1 else "s")
    )
    return 1 if errors else 0


# --------------------------------------------------------------------------- #
# credits
# --------------------------------------------------------------------------- #

def _credit_line(slot):
    lic = slot.get("license") or {}
    src = slot.get("source") or {}
    title = src.get("title") or slot.get("role") or slot.get("slot_id") or "Untitled"
    author = src.get("author") or "Unknown author"
    name = lic.get("name") or "licence not recorded"
    text = '"%s" by %s — %s' % (title, author, name)
    if src.get("page_url"):
        text += ". Source: %s" % src["page_url"]
    if lic.get("attribution_text"):
        text += ". Credit: %s" % lic["attribution_text"]
    if slot.get("origin") == "generated":
        text += ". GENERATED with %s (user-approved, not a downloaded asset)" % (slot.get("generated_with") or "unknown tool")
    return text


def cmd_credits(kit):
    kit = Path(kit).resolve()
    try:
        manifest = load_manifest(kit)
    except Exception as exc:
        print("ERROR manifest.json is not valid JSON: %s" % exc)
        return 2
    if manifest is None:
        print("ERROR manifest.json not found in %s" % kit)
        return 2
    slots = manifest.get("slots", [])
    ready = [s for s in slots if s.get("status") == "ready"]
    review = [s for s in slots if s.get("status") == "needs-review"]
    blocked = [s for s in slots if s.get("status") in ("blocked", "missing")]
    req = [s for s in ready if (s.get("license") or {}).get("attribution_required")]
    noattr = [s for s in ready if not (s.get("license") or {}).get("attribution_required")]

    lines = [
        "# Credits & Licences",
        "",
        "Generated from manifest.json on %s. Confirm each licence at its source page before publishing." % _today(),
        "",
        "## Attribution required (%d)" % len(req),
        "",
    ]
    if req:
        for s in req:
            lines.append("- **%s** (%s) — %s" % (s.get("slot_id"), s.get("file"), _credit_line(s)))
    else:
        lines.append("None.")
    lines += ["", "## No attribution required — keep for your records (%d)" % len(noattr), ""]
    if noattr:
        for s in noattr:
            lines.append("- **%s** (%s) — %s" % (s.get("slot_id"), s.get("file"), _credit_line(s)))
    else:
        lines.append("None.")
    lines += ["", "## Needs review (%d)" % len(review), ""]
    if review:
        for s in review:
            lines.append("- **%s** (%s) — %s" % (s.get("slot_id"), s.get("file"), _credit_line(s)))
    else:
        lines.append("None.")
    lines += ["", "## Blocked / missing (%d)" % len(blocked), ""]
    if blocked:
        bmap = {b.get("slot_id"): b for b in manifest.get("blocked") or []}
        for s in blocked:
            b = bmap.get(s.get("slot_id"), {})
            reason = b.get("reason") or s.get("notes") or "no reason recorded"
            lines.append("- **%s** — %s" % (s.get("slot_id"), reason))
    else:
        lines.append("None.")
    lines += [
        "",
        "## Obligations",
        "",
        "- Ship the licence text for every font and icon set (OFL.txt, LICENSE) beside the files.",
        "- CC BY: credit the author, link the licence, and note the changes you made.",
        "- Never re-sell assets as standalone stock or redistribute them as a competing library.",
        "- Files in references/ are the user's study material, not deliverable assets.",
        "- Generated assets, if any, are labelled above and need the user's approval before publishing.",
        "",
    ]
    out = kit / "credits.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print("credits: wrote %s" % out)
    return 0


# --------------------------------------------------------------------------- #

def main(argv=None):
    ap = argparse.ArgumentParser(description="Automated Assets Sourcing kit helper (Python 3 stdlib only).")
    sub = ap.add_subparsers(dest="cmd")
    for name in ("init", "ingest", "verify", "credits"):
        p = sub.add_parser(name)
        p.add_argument("kit", help="path to the asset-kit folder")
    args = ap.parse_args(argv)
    if not args.cmd:
        ap.print_help()
        return 2
    try:
        if args.cmd == "init":
            return cmd_init(args.kit)
        if args.cmd == "ingest":
            return cmd_ingest(args.kit)
        if args.cmd == "verify":
            return cmd_verify(args.kit)
        if args.cmd == "credits":
            return cmd_credits(args.kit)
    except OSError as exc:
        print("ERROR %s" % exc)
        return 2
    return 2


if __name__ == "__main__":
    sys.exit(main())
