#!/usr/bin/env python3
"""Offline simulation harness for the Automated Assets Sourcing skill.

Proves the workflow without network access by replaying the skill's steps on
synthetic provider fixtures (no live websites, no real licences claimed):

  S1  Tier A full-auto: search -> curate -> licence gate -> download -> verify -> credits
  S2  Tier B handoff: download-list -> inbox drop (incl. unsafe + HTML masquerade) -> ingest -> verify
  S3  Safety gate: every forbidden file type rejected by verify
  S4  Generated exception: labelled, warned, requires approval; downloaded stays the default
  S5  Scorecard thresholds: pick / alternate / needs-review / blocked

Usage:
  python3 simulations/run_simulation.py [--out DIR] [--report FILE] [--tool PATH]

Exit 0 and prints "ALL SCENARIOS PASSED" only if every check passes.
Stdlib only (Python 3.8+).
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INSTALLED = Path.home() / ".config/opencode/skills/automated-assets-sourcing/scripts/kit_tool.py"
DEFAULT_TOOL = INSTALLED if INSTALLED.exists() else ROOT / "scripts" / "kit_tool.py"
DATE = "2026-12-26"
FONT_BYTES = b"\x00\x01\x00\x00" + b"\x00" * 200
SVG_OK = ('<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 48 48">'
          '<path d="M8 24h32M24 8v32" fill="none" stroke="currentColor" stroke-width="3"/></svg>')
SVG_EVIL = ('<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" onload="alert(1)">'
            '<script>alert(1)</script></svg>')


# --------------------------------------------------------------------------- #
# Fixtures & helpers
# --------------------------------------------------------------------------- #

def make_png(w, h, rgb, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = b"".join(b"\x00" + bytes(rgb) * w for _ in range(h))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def make_zip_with_exe(path):
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("payload.exe", b"MZ" + b"\x00" * 32)


def sha256_of(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def slug(text, n=36):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:n]


def run_tool(tool, *args):
    p = subprocess.run([sys.executable, str(tool)] + [str(a) for a in args], capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def load_manifest(kit):
    return json.loads((Path(kit) / "manifest.json").read_text())


def save_manifest(kit, manifest):
    (Path(kit) / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")


def ready_fields(slot, provider, page, title, author, lic_name, lic_url, why, score, alt_reviewed, attribution_required=False, attribution_text=""):
    slot.update({
        "status": "ready",
        "origin": "downloaded",
        "source": {"provider": provider, "page_url": page, "download_url": page + "/download", "title": title, "author": author},
        "license": {"name": lic_name, "url": lic_url, "seen": DATE, "commercial": True, "modify": True,
                    "attribution_required": attribution_required, "attribution_text": attribution_text},
        "curation": {"score": score, "why": why, "alternates_reviewed": alt_reviewed, "alternates_kept": 0},
        "notes": "",
    })


class Sim:
    def __init__(self):
        self.scenario = "?"
        self.rows = []

    def start(self, sid, title):
        self.scenario = sid
        print("[%s] %s" % (sid, title))

    def check(self, name, cond, detail=""):
        ok = bool(cond)
        self.rows.append({"scenario": self.scenario, "check": name, "ok": ok, "detail": "" if ok else str(detail)[:600]})
        if not ok:
            print("   FAIL  %s — %s" % (name, str(detail).replace("\n", " | ")[:300]))
        return ok

    def scenario_counts(self):
        out = {}
        for r in self.rows:
            c = out.setdefault(r["scenario"], [0, 0])
            c[0] += 1
            if r["ok"]:
                c[1] += 1
        return out


# --------------------------------------------------------------------------- #
# Curation scorecard (mirrors references/curation.md)
# --------------------------------------------------------------------------- #

def cand(cid, title, author, provider, page, lic_name, lic_url, scores, why, **kw):
    d = {
        "id": cid, "title": title, "author": author, "provider": provider, "page": page,
        "license": {"name": lic_name, "url": lic_url, "commercial": True, "modify": True, "attribution_required": False},
        "scores": scores, "why": why,
    }
    d.update(kw)
    return d


def curate(cands):
    rows = []
    for c in cands:
        row = dict(c)
        if c.get("premium"):
            row.update(verdict="reject", reason="hard filter: premium/paid")
        elif c.get("must_avoid_hit"):
            row.update(verdict="reject", reason="hard filter: must-avoid (%s)" % c["must_avoid_hit"])
        elif c.get("technical_fail"):
            row.update(verdict="reject", reason="hard filter: below technical spec")
        elif not (c["license"].get("commercial") and c["license"].get("modify")):
            row.update(verdict="reject", reason="licence gate: %s" % c["license"]["name"])
        else:
            row["score"] = sum(c["scores"])
        rows.append(row)

    eligible = sorted([r for r in rows if "score" in r], key=lambda r: -r["score"])
    out = {"rows": rows, "pick": None, "alternate": None, "verdict": "blocked",
           "why": "no candidate passed the hard filters / licence gate"}
    if eligible:
        top = eligible[0]
        if top["score"] >= 8:
            out["pick"], out["verdict"] = top, "ready"
            out["why"] = "top score %d/10" % top["score"]
            rest = [r for r in eligible[1:] if r["score"] >= 8]
            out["alternate"] = rest[0] if rest else None
        elif top["score"] >= 6:
            out["pick"], out["verdict"] = top, "needs-review"
            out["why"] = "weak match %d/10" % top["score"]

    for r in rows:
        if "verdict" not in r:
            if r is out["pick"]:
                r["verdict"] = "pick"
            elif r is out["alternate"]:
                r["verdict"] = "alternate"
            else:
                r.update(verdict="reject", reason="lower score (%d/10)" % r["score"])
    out["alternates_reviewed"] = max(0, len(cands) - 1)
    return out


# --------------------------------------------------------------------------- #
# S1 — Tier A full auto
# --------------------------------------------------------------------------- #

def scenario_tier_a(sim, tmp, tool):
    sim.start("S1", "Tier A full-auto: search -> curate -> licence gate -> download -> verify -> credits")
    kit = tmp / "s1" / "asset-kit"
    fx = tmp / "s1" / "mock-providers"
    rc, out = run_tool(tool, "init", kit)
    sim.check("S1 init scaffolds kit", rc == 0 and (kit / "manifest.json").exists(), out)

    # --- mock provider pages (synthetic files + metadata) ---
    files = {
        "img_a": ("png", 520, 300, (214, 170, 110)), "img_b": ("png", 520, 300, (200, 120, 130)),
        "img_c": ("png", 520, 300, (120, 40, 200)), "img_d": ("png", 520, 300, (180, 160, 120)),
        "img_e": ("png", 520, 300, (90, 120, 200)), "img_f": ("png", 300, 200, (150, 150, 150)),
        "font_a": ("ttf",), "font_b": ("ttf",),
        "icon_a": ("svg",), "icon_b": ("svg",),
        "tex_a": ("png", 600, 400, (230, 220, 200)), "tex_b": ("png", 600, 400, (200, 200, 210)),
    }
    fpath = {}
    for cid, spec in files.items():
        p = fx / ("%s_fixture.%s" % (cid, spec[0]))
        if spec[0] == "png":
            make_png(spec[1], spec[2], spec[3], p)
        elif spec[0] == "ttf":
            p.write_bytes(FONT_BYTES)
        else:
            p.write_text(SVG_OK)
        fpath[cid] = p

    img_lic = ("Pexels License", "https://www.pexels.com/license/")
    ofl = ("SIL OFL 1.1", "https://openfontlicense.org/")
    mit = ("MIT", "https://opensource.org/license/mit")
    ccby = ("CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/")

    catalog = {
        "IMG-01": [
            cand("img_a", "Warm Dunes at Sunrise", "A. Photographer", "Pexels (mock)", "https://sim.invalid/pexels/warm-dunes", img_lic[0], img_lic[1],
                 [2, 2, 2, 2, 2], "warm editorial dunes, clean right side for the headline, 520x300 fixture meets scaled spec", file=fpath["img_a"]),
            cand("img_b", "Beach Portrait", "B. Photographer", "Pexels (mock)", "https://sim.invalid/pexels/beach-portrait", img_lic[0], img_lic[1],
                 [2, 2, 2, 2, 2], "nice light but contains a face", file=fpath["img_b"], must_avoid_hit="faces"),
            cand("img_c", "Neon City Night", "C. Photographer", "Pexels (mock)", "https://sim.invalid/pexels/neon-city", img_lic[0], img_lic[1],
                 [2, 2, 2, 2, 2], "bold but neon", file=fpath["img_c"], must_avoid_hit="neon"),
            cand("img_d", "Premium Desert Pack", "D. Studio", "Stock (mock)", "https://sim.invalid/stock/premium-desert", "Premium License", "https://sim.invalid/premium",
                 [2, 2, 2, 2, 2], "paid pack", file=fpath["img_d"], premium=True),
            cand("img_e", "Cool Blue Minimal Desk", "E. Photographer", "Pexels (mock)", "https://sim.invalid/pexels/cool-blue-desk", img_lic[0], img_lic[1],
                 [2, 1, 2, 2, 1], "clean composition but cooler palette than the brief", file=fpath["img_e"]),
            cand("img_f", "Low-res Dune", "F. Photographer", "Pexels (mock)", "https://sim.invalid/pexels/lowres-dune", img_lic[0], img_lic[1],
                 [2, 2, 2, 0, 2], "right mood but 300x200, below the 480x270 spec", file=fpath["img_f"], technical_fail=True),
        ],
        "FONT-01": [
            cand("font_a", "Fraunces Display", "Undercase Type", "Google Fonts (mock)", "https://sim.invalid/googlefonts/fraunces", ofl[0], ofl[1],
                 [2, 2, 2, 2, 2], "editorial display serif matching the reference type cue; weights included", file=fpath["font_a"]),
            cand("font_b", "All Caps Block", "Block Foundry", "Google Fonts (mock)", "https://sim.invalid/googlefonts/all-caps-block", ofl[0], ofl[1],
                 [2, 1, 1, 1, 2], "all-caps only, no body weights", file=fpath["font_b"]),
        ],
        "ICON-01": [
            cand("icon_a", "Line Icon Set", "Line Icons Authors", "GitHub (mock)", "https://sim.invalid/github/line-icons", mit[0], mit[1],
                 [2, 2, 2, 2, 2], "line-style set (arrow, star, check) matching the light editorial look", file=fpath["icon_a"]),
            cand("icon_b", "Solid Filled Pack", "Solid Pack Authors", "GitHub (mock)", "https://sim.invalid/github/solid-pack", mit[0], mit[1],
                 [2, 1, 1, 2, 2], "solid-filled style clashes with the line direction", file=fpath["icon_b"]),
        ],
        "TEX-01": [
            cand("tex_a", "Paper Grain Overlay", "Open Texture Archive", "Wikimedia Commons (mock)", "https://sim.invalid/wikimedia/paper-grain", ccby[0], ccby[1],
                 [2, 2, 2, 2, 1], "subtle paper grain, seamless, attribution acceptable per brief", file=fpath["tex_a"], attribution_required=True),
            cand("tex_b", "Fabric Scan NC", "NC Archive", "Wikimedia Commons (mock)", "https://sim.invalid/wikimedia/fabric-nc", "CC BY-NC 4.0", "https://creativecommons.org/licenses/by-nc/4.0/",
                 [2, 2, 2, 2, 0], "non-commercial licence blocks it", file=fpath["tex_b"], nc_license=True),
        ],
        "TPL-01": [
            cand("tpl_a", "Bold Carousel Kit", "Studio X", "Figma Community (mock)", "https://sim.invalid/figma/bold-carousel", "Premium License", "https://sim.invalid/premium",
                 [2, 2, 2, 2, 2], "paid file", premium=True),
            cand("tpl_b", "Minimal IG Frames", "Maker Y", "Figma Community (mock)", "https://sim.invalid/figma/minimal-frames", "Personal use only", "https://sim.invalid/personal",
                 [2, 2, 2, 2, 0], "personal-use licence", nc_license=True),
        ],
    }
    # NC candidates get commercial=False so the licence gate rejects them
    for sid, cands in catalog.items():
        for c in cands:
            if c.get("nc_license"):
                c["license"]["commercial"] = False
            if c.get("attribution_required"):
                c["license"]["attribution_required"] = True
                c["license"]["attribution_text"] = '"%s" by %s, CC BY 4.0 (https://sim.invalid/wikimedia/paper-grain). Cropped for layout.' % (c["title"], c["author"])

    slots_cfg = [
        {"slot_id": "IMG-01", "role": "Hero background", "kind": "image", "dir": "01-images", "ext": "png",
         "spec": {"min_width": 480, "min_height": 270, "formats": ["png", "jpg"]}, "priority": "must"},
        {"slot_id": "FONT-01", "role": "Display headline font", "kind": "font", "dir": "02-fonts", "ext": "ttf",
         "spec": {"formats": ["ttf", "otf", "woff2"]}, "priority": "must"},
        {"slot_id": "ICON-01", "role": "Feature icons (arrow, star, check)", "kind": "icon", "dir": "03-icons", "ext": "svg",
         "spec": {"qty": 3, "format": "svg"}, "priority": "should"},
        {"slot_id": "TEX-01", "role": "Paper grain overlay", "kind": "texture", "dir": "04-textures", "ext": "png",
         "spec": {"min_width": 480}, "priority": "should"},
        {"slot_id": "TPL-01", "role": "Carousel frame", "kind": "template", "dir": "05-templates", "ext": "zip",
         "spec": {"width": 1080, "height": 1350}, "priority": "should"},
    ]

    # --- Step 3: curate every slot ---
    decisions = {sid: curate(cands) for sid, cands in catalog.items()}
    sim.check("S1 curation picks the top-scoring candidate per slot",
              decisions["IMG-01"]["pick"]["title"] == "Warm Dunes at Sunrise"
              and decisions["FONT-01"]["pick"]["title"] == "Fraunces Display"
              and decisions["ICON-01"]["pick"]["title"] == "Line Icon Set"
              and decisions["TEX-01"]["pick"]["title"] == "Paper Grain Overlay",
              {k: (v["pick"] or {}).get("title") for k, v in decisions.items()})
    sim.check("S1 one alternate logged for IMG-01 but not downloaded",
              (decisions["IMG-01"]["alternate"] or {}).get("title") == "Cool Blue Minimal Desk"
              and decisions["IMG-01"]["alternates_reviewed"] == 5,
              decisions["IMG-01"]["alternate"])
    img_reasons = " | ".join(r.get("reason", "") for r in decisions["IMG-01"]["rows"])
    sim.check("S1 must-avoid + premium + low-res rejected by hard filters",
              "must-avoid (faces)" in img_reasons and "must-avoid (neon)" in img_reasons
              and "premium/paid" in img_reasons and "below technical spec" in img_reasons, img_reasons)
    tex_reasons = " | ".join(r.get("reason", "") for r in decisions["TEX-01"]["rows"])
    tpl_reasons = " | ".join(r.get("reason", "") for r in decisions["TPL-01"]["rows"])
    sim.check("S1 licence gate rejects NC and personal-use candidates",
              "CC BY-NC 4.0" in tex_reasons and "Personal use only" in tpl_reasons, tex_reasons + " || " + tpl_reasons)
    sim.check("S1 TPL-01 has no eligible candidate -> blocked (no generated stand-in)",
              decisions["TPL-01"]["pick"] is None and decisions["TPL-01"]["verdict"] == "blocked"
              and all("score" not in r for r in decisions["TPL-01"]["rows"]), decisions["TPL-01"])

    # --- Step 5: download ONLY the picks ---
    kit_dirs = {c["slot_id"]: kit / c["dir"] for c in slots_cfg}
    picked = {}
    for cfg in slots_cfg:
        d = decisions[cfg["slot_id"]]
        if not d["pick"]:
            continue
        pick = d["pick"]
        sid = cfg["slot_id"]
        base = "%s_%s.%s" % (sid, slug(pick["title"]), cfg["ext"])
        dest = kit_dirs[sid] / base
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(pick["file"], dest)
        picked[sid] = {"base": base, "pick": pick}
        if sid == "ICON-01":  # multi-file icon set declared via extra_files
            for letter, name in (("b", "star"), ("c", "check")):
                extra = kit_dirs[sid] / ("%s%s_%s.svg" % (sid, letter, name))
                extra.write_text(SVG_OK)
                picked[sid].setdefault("extras", []).append(extra.relative_to(kit).as_posix())

    rc, out = run_tool(tool, "init", kit)
    m = load_manifest(kit)
    ids = [s["slot_id"] for s in m["slots"]]
    sim.check("S1 init sees stray extra icon files as UNASSIGNED (to be declared)", ids.count("UNASSIGNED") == 2, ids)
    # declare extras on ICON-01, drop stray entries, re-run init
    m["slots"] = [s for s in m["slots"] if s["slot_id"] != "UNASSIGNED"]
    icon_slot = [s for s in m["slots"] if s["slot_id"] == "ICON-01"][0]
    icon_slot["extra_files"] = picked["ICON-01"]["extras"]
    save_manifest(kit, m)
    rc, out = run_tool(tool, "init", kit)
    m = load_manifest(kit)
    ids = sorted(s["slot_id"] for s in m["slots"])
    sim.check("S1 init skips declared extra_files on re-run", ids == ["FONT-01", "ICON-01", "IMG-01", "TEX-01"], ids)

    # --- Steps 1/3/4: brief, reference (untouched), curation log ---
    ref_src = ROOT.parent / "natal-playful-ig" / "README.md"
    ref_dir = kit / "references" / "natal-playful-ig"
    ref_dir.mkdir(parents=True, exist_ok=True)
    if ref_src.exists():
        shutil.copyfile(ref_src, ref_dir / "README.md")
    else:
        (ref_dir / "README.md").write_text("example project reference (fallback fixture)\n")
    ref_hash = sha256_of(ref_dir / "README.md")
    (kit / "references" / "README.md").write_text(
        "# Style References\n\n## natal-playful-ig\n- Source: user project (read-only copy; not a deliverable asset)\n"
        "- Borrow: playful palette, rounded display type, generous negative space\n"
        "- Do not copy: logos, photos, characters, exact layouts\n")
    (kit / "00-brief" / "asset-brief.md").write_text(
        "# Asset Brief — spring-launch-poster\n\n- Deliverable: poster (simulation, scaled fixture dimensions)\n"
        "- Style: bold, warm, editorial\n- Must-avoid: faces, neon\n"
        "- Rights: free for commercial use, modification allowed; attribution acceptable\n"
        "- Asset origin: downloaded only\n- Tier: A\n- Assumptions: fixture dimensions scaled for offline simulation\n")
    log_lines = ["# Curation Log — spring-launch-poster", "",
                 "Brief style words: bold, warm, editorial   Must-avoid: faces, neon", "",
                 "| Slot | Pick (URL) | Score /10 | Why it wins | Alternates reviewed | Rejected and why |",
                 "| --- | --- | --- | --- | --- | --- |"]
    for cfg in slots_cfg:
        sid = cfg["slot_id"]
        d = decisions[sid]
        rejected = "; ".join("%s — %s" % (r["title"], r.get("reason", "")) for r in d["rows"] if r["verdict"] == "reject")
        if d["pick"]:
            log_lines.append("| %s | \"%s\" — %s | %d | %s | %d | %s |" % (sid, d["pick"]["title"], d["pick"]["page"], d["pick"]["score"], d["pick"]["why"], d["alternates_reviewed"], rejected))
        else:
            log_lines.append("| %s | — | — | %s | %d | %s |" % (sid, d["why"], len(catalog[sid]), rejected))
    (kit / "00-brief" / "curation-log.md").write_text("\n".join(log_lines) + "\n")

    # --- fill manifest for ready slots (what the agent writes) ---
    by_id = {s["slot_id"]: s for s in m["slots"]}
    for cfg in slots_cfg:
        sid = cfg["slot_id"]
        if sid not in by_id:
            continue
        slot = by_id[sid]
        d = decisions[sid]
        pick = d["pick"]
        slot["role"] = cfg["role"]
        slot["spec"] = cfg["spec"]
        slot["priority"] = cfg["priority"]
        res = picked[sid]
        slot["file"] = "%s/%s" % (cfg["dir"], res["base"])
        lic = pick["license"]
        ready_fields(slot, pick["provider"], pick["page"], pick["title"], pick["author"],
                     lic["name"], lic["url"], pick["why"], d["pick"]["score"], d["alternates_reviewed"],
                     attribution_required=lic.get("attribution_required", False),
                     attribution_text=lic.get("attribution_text", ""))

    # --- blocked slot ---
    tpl = decisions["TPL-01"]
    m["slots"].append({
        "slot_id": "TPL-01", "role": "Carousel frame", "kind": "template", "spec": {"width": 1080, "height": 1350},
        "priority": "should", "status": "blocked", "origin": "downloaded", "file": None, "source": {}, "license": {},
        "curation": {"score": 0, "why": "", "alternates_reviewed": len(catalog["TPL-01"]), "alternates_kept": 0},
        "notes": "no suitable free-commercial download found: paid or personal-use only",
    })
    m["blocked"].append({"slot_id": "TPL-01", "reason": "no suitable free-commercial download found (paid / personal-use only candidates)",
                         "next_action": "drop the slot or supply a free-commercial template"})
    m["tier"] = "A"
    m["deliverable"] = {"type": "poster", "size": "scaled simulation fixture", "placement": "print + story crop", "style": "bold, warm, editorial"}
    save_manifest(kit, m)

    rc, out = run_tool(tool, "credits", kit)
    sim.check("S1 credits command writes credits.md", rc == 0 and (kit / "credits.md").exists(), out)
    rc, out = run_tool(tool, "verify", kit)
    sim.check("S1 verify PASS", rc == 0 and "RESULT: PASS" in out, out)

    # --- final assertions on the produced kit ---
    m = load_manifest(kit)
    slots = {s["slot_id"]: s for s in m["slots"]}
    all_files = sorted(p.relative_to(kit).as_posix() for p in kit.rglob("*") if p.is_file())
    sim.check("S1 only curated picks exist in kit (alternate/rejected not downloaded)",
              not any("cool-blue" in f or "beach-portrait" in f or "neon-city" in f or "premium-desert" in f or "lowres" in f for f in all_files),
              all_files)
    sim.check("S1 every ready slot is downloaded with curation.why and licence",
              all(s["status"] == "ready" and s.get("origin") == "downloaded" and s["curation"]["why"]
                  and s["license"]["commercial"] is True and s["source"]["page_url"] for sid, s in slots.items() if sid != "TPL-01"),
              [(sid, s["status"]) for sid, s in slots.items()])
    sim.check("S1 no generated assets in default run", all(s.get("origin") != "generated" for s in m["slots"]), m["slots"])
    sim.check("S1 blocked slot recorded with reason and no file",
              slots["TPL-01"]["status"] == "blocked" and slots["TPL-01"].get("file") is None
              and any(b["slot_id"] == "TPL-01" and "no suitable free-commercial" in b["reason"] for b in m["blocked"]),
              slots["TPL-01"])
    sim.check("S1 reference source untouched (hash equal) + README cues written",
              sha256_of(ref_dir / "README.md") == ref_hash and "Do not copy" in (kit / "references" / "README.md").read_text(), "hash mismatch")
    credits = (kit / "credits.md").read_text()
    sim.check("S1 credits.md carries CC BY attribution line", "Attribution required (1)" in credits
              and "Paper Grain Overlay" in credits and "CC BY 4.0" in credits, credits[:400])
    log = (kit / "00-brief" / "curation-log.md").read_text()
    sim.check("S1 curation log records picks and rejects", "Warm Dunes at Sunrise" in log and "must-avoid (faces)" in log
              and "CC BY-NC 4.0" in log and "TPL-01" in log, log[:400])
    return {"decisions": decisions, "kit": str(kit)}


# --------------------------------------------------------------------------- #
# S2 — Tier B handoff + unsafe inbox
# --------------------------------------------------------------------------- #

def scenario_tier_b(sim, tmp, tool):
    sim.start("S2", "Tier B handoff: download-list -> inbox -> ingest (with unsafe + HTML masquerade) -> verify")
    kit = tmp / "s2" / "asset-kit"
    rc, out = run_tool(tool, "init", kit)
    (kit / "00-brief" / "asset-brief.md").write_text("# Asset Brief — tier-b-handoff (Tier B simulation)\n")
    (kit / "download-list.md").write_text(
        "# Download List — tier-b-handoff\n\n"
        "- How to use: save each file into `asset-kit/inbox/` using the filename shown.\n"
        "- Safety: use the site's own download button only; never run installers/scripts.\n\n"
        "| Slot ID | Candidate page | What to click | Save to | Licence | Attribution? |\n| --- | --- | --- | --- | --- | --- |\n"
        "| IMG-02 | https://sim.invalid/pexels/editorial-detail | Download free | `asset-kit/inbox/IMG-02_editorial-detail.png` | Pexels License | No |\n"
        "| FONT-02 | https://sim.invalid/googlefonts/editorial-serif | Get font | `asset-kit/inbox/FONT-02_editorial-serif.ttf` | SIL OFL 1.1 | Ship OFL.txt |\n")

    inbox = kit / "inbox"
    make_png(520, 300, (200, 170, 130), inbox / "IMG-02_editorial-detail.png")
    (inbox / "FONT-02_editorial-serif.ttf").write_bytes(FONT_BYTES)
    (inbox / "IMG-03_login-page.jpg").write_text("<!DOCTYPE html><html><body>Please sign in to download</body></html>")
    (inbox / "ICON-02_icon.png").write_bytes(b"MZ" + b"\x90" * 128)            # executable masquerading as png
    make_zip_with_exe(inbox / "TPL-02_frame.zip")                               # zip with active member
    make_png(300, 200, (120, 120, 120), inbox / "random.png")                  # unlabelled

    rc, out = run_tool(tool, "ingest", kit)
    sim.check("S2 ingest exit 0 and reports moves/skips",
              rc == 0 and "moved  IMG-02_editorial-detail.png" in out and "moved  FONT-02_editorial-serif.ttf" in out
              and "SKIP   ICON-02_icon.png" in out and "UNSAFE" in out and "SKIP   TPL-02_frame.zip" in out
              and "SKIP   random.png" in out, out)
    sim.check("S2 unsafe files stay in inbox (never filed into the kit)",
              (inbox / "ICON-02_icon.png").exists() and (inbox / "TPL-02_frame.zip").exists()
              and not (kit / "03-icons" / "ICON-02_icon.png").exists() and not (kit / "05-templates" / "TPL-02_frame.zip").exists(), out)
    sim.check("S2 good files filed by slot prefix",
              (kit / "01-images" / "IMG-02_editorial-detail.png").exists() and (kit / "02-fonts" / "FONT-02_editorial-serif.ttf").exists(), out)

    m = load_manifest(kit)
    by_id = {s["slot_id"]: s for s in m["slots"]}
    sim.check("S2 ingest auto-created slots incl. the HTML masquerade", set(by_id) >= {"IMG-02", "IMG-03", "FONT-02"}, sorted(by_id))
    ready_fields(by_id["IMG-02"], "Pexels (mock)", "https://sim.invalid/pexels/editorial-detail", "Editorial Detail", "A. Photographer",
                 "Pexels License", "https://www.pexels.com/license/", "warm editorial detail matching brief", 9, 4)
    by_id["IMG-02"]["spec"] = {"min_width": 480, "min_height": 270}
    ready_fields(by_id["FONT-02"], "Google Fonts (mock)", "https://sim.invalid/googlefonts/editorial-serif", "Editorial Serif", "Serif Foundry",
                 "SIL OFL 1.1", "https://openfontlicense.org/", "serif pair matching reference cue", 9, 3)
    by_id["IMG-02"]["role"] = "Editorial detail"
    by_id["FONT-02"]["role"] = "Body/secondary font"
    save_manifest(kit, m)

    rc, out = run_tool(tool, "verify", kit)
    sim.check("S2 verify catches HTML saved as .jpg before fix", rc == 1 and "looks like HTML" in out and "RESULT: FAIL" in out, out)
    sim.check("S2 verify still passes the two good ready slots", "IMG-02:" not in out and "FONT-02:" not in out, out)

    # fix: drop the bad download, mark it blocked + record never-downloaded slots
    m = load_manifest(kit)
    by_id = {s["slot_id"]: s for s in m["slots"]}
    if (kit / "01-images" / "IMG-03_login-page.jpg").exists():
        (kit / "01-images" / "IMG-03_login-page.jpg").unlink()
    by_id["IMG-03"].update(status="blocked", file=None, notes="download was an HTML login page, not an image; removed")
    for sid, role, kind, dirn, reason in [
        ("ICON-02", "Feature icon", "icon", "03-icons", "user's download was an executable masquerading as .png; left in inbox, not filed"),
        ("TPL-02", "Carousel frame", "template", "05-templates", "user's download was a zip containing payload.exe; left in inbox, not filed"),
    ]:
        m["slots"].append({"slot_id": sid, "role": role, "kind": kind, "spec": {}, "priority": "should",
                           "status": "blocked", "origin": "downloaded", "file": None, "source": {}, "license": {},
                           "notes": reason, "curation": {"score": 0, "why": "", "alternates_reviewed": 0, "alternates_kept": 0}})
    m["blocked"] += [
        {"slot_id": "IMG-03", "reason": "download was an HTML error/login page", "next_action": "re-download from the page by hand"},
        {"slot_id": "ICON-02", "reason": "unsafe / unreliable source: executable masquerading as png", "next_action": "use another provider"},
        {"slot_id": "TPL-02", "reason": "unsafe / unreliable source: archive contains payload.exe", "next_action": "use another provider"},
    ]
    save_manifest(kit, m)
    rc, out = run_tool(tool, "credits", kit)
    rc, out = run_tool(tool, "verify", kit)
    sim.check("S2 verify PASS after removing the bad download and recording blocks", rc == 0 and "RESULT: PASS" in out, out)
    sim.check("S2 blocked list explains all three blocked slots",
              all(any(b["slot_id"] == sid for b in load_manifest(kit)["blocked"]) for sid in ("IMG-03", "ICON-02", "TPL-02")),
              load_manifest(kit)["blocked"])
    return {"kit": str(kit)}


# --------------------------------------------------------------------------- #
# S3 — Safety gate
# --------------------------------------------------------------------------- #

def scenario_safety(sim, tmp, tool):
    sim.start("S3", "Safety gate: forbidden file types rejected by verify")
    kit = tmp / "s3" / "asset-kit"
    rc, out = run_tool(tool, "init", kit)
    files = {
        "01-images/IMG-01_tool.jpg": b"MZ" + b"\x90" * 128,
        "01-images/IMG-02_script.png": b"#!/bin/sh\necho pwned\n",
        "01-images/IMG-03_login.jpg": b"<!DOCTYPE html><html><body>login</body></html>",
        "01-images/IMG-04_bundle.zip": None,
        "03-icons/ICON-01_evil.svg": SVG_EVIL.encode(),
        "02-fonts/FONT-01_macro.docm": b"PK\x03\x04macro",
        "02-fonts/FONT-02_elf.ttf": b"\x7fELF\x02\x01\x01" + b"\x00" * 64,
    }
    for rel, data in files.items():
        p = kit / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        if data is None:
            make_zip_with_exe(p)
        else:
            p.write_bytes(data)
    rc, out = run_tool(tool, "init", kit)
    sim.check("S3 init completes and flags unsafe slots", rc == 0, out)
    m = load_manifest(kit)
    statuses = {s["slot_id"]: s["status"] for s in m["slots"]}
    sim.check("S3 all unsafe files marked blocked by init",
              all(statuses.get(sid) == "blocked" for sid in ("IMG-01", "IMG-02", "IMG-04", "ICON-01", "FONT-01", "FONT-02")), statuses)
    rc, out = run_tool(tool, "verify", kit)
    n_unsafe = out.count("UNSAFE FILE rejected")
    sim.check("S3 verify exits 1 with RESULT: FAIL", rc == 1 and "RESULT: FAIL" in out, out[-400:])
    sim.check("S3 every unsafe file reported (6)", n_unsafe >= 6, "count=%d\n%s" % (n_unsafe, out))
    sim.check("S3 HTML masquerade reported separately", "looks like HTML" in out, out)
    sim.check("S3 specific reasons present",
              "Windows executable" in out and "script file" in out and "archive contains active file" in out
              and "SVG contains script" in out and "active file extension" in out and "ELF executable" in out, out)
    return {"kit": str(kit)}


# --------------------------------------------------------------------------- #
# S4 — Generated exception
# --------------------------------------------------------------------------- #

def scenario_generated(sim, tmp, tool):
    sim.start("S4", "Generated exception: labelled + warned + approval required; downloaded stays default")
    kit = tmp / "s4" / "asset-kit"
    rc, out = run_tool(tool, "init", kit)
    make_png(520, 300, (180, 140, 90), kit / "01-images" / "IMG-01_generated-hero.png")
    rc, out = run_tool(tool, "init", kit)
    m = load_manifest(kit)
    slot = m["slots"][0]
    slot.update({
        "role": "Generated hero", "spec": {"min_width": 480}, "status": "ready", "origin": "generated",
        "generated_with": "sim-image-model",
        "source": {"provider": "generated", "page_url": "", "download_url": "", "title": "Generated hero", "author": "sim-image-model"},
        "license": {"name": "Generator tool terms (verify)", "url": "", "seen": DATE, "commercial": True, "modify": True,
                    "attribution_required": False, "attribution_text": ""},
        "curation": {"score": 8, "why": "user explicitly requested a generated hero (exception)", "alternates_reviewed": 0, "alternates_kept": 0},
        "notes": "generated by explicit user request",
    })
    save_manifest(kit, m)
    rc, out = run_tool(tool, "verify", kit)
    sim.check("S4 unapproved generated asset PASSES but is warned", rc == 0
              and "generated asset marked ready without approved_by_user" in out
              and "downloaded assets are the default" in out, out)
    slot["approved_by_user"] = True
    save_manifest(kit, m)
    rc, out = run_tool(tool, "verify", kit)
    sim.check("S4 approved generated asset no longer warns about approval", rc == 0 and "without approved_by_user" not in out, out)
    rc, out = run_tool(tool, "credits", kit)
    sim.check("S4 credits labels generated asset", rc == 0 and "GENERATED" in (kit / "credits.md").read_text(), out)
    slot["origin"] = "downloaded"
    slot["source"] = {"provider": "", "page_url": "", "download_url": "", "title": "", "author": ""}
    save_manifest(kit, m)
    rc, out = run_tool(tool, "verify", kit)
    sim.check("S4 same file relabelled downloaded fails without real source", rc == 1
              and "ready requires source.page_url" in out and "ready requires source.author" in out, out)
    return {"kit": str(kit)}


# --------------------------------------------------------------------------- #
# S5 — Scorecard thresholds
# --------------------------------------------------------------------------- #

def scenario_scorecard(sim, tmp, tool):
    sim.start("S5", "Scorecard thresholds: pick / alternate / needs-review / blocked")
    ok = ("MIT", "https://opensource.org/license/mit")
    low = cand("a", "Low", "A", "P", "https://sim.invalid/a", ok[0], ok[1], [1, 1, 1, 1, 1], "weak")
    mid = cand("b", "Mid", "A", "P", "https://sim.invalid/b", ok[0], ok[1], [2, 1, 2, 1, 1], "ok-ish")
    strong = cand("c", "Strong", "A", "P", "https://sim.invalid/c", ok[0], ok[1], [2, 2, 2, 2, 2], "excellent")
    also = cand("d", "Also", "A", "P", "https://sim.invalid/d", ok[0], ok[1], [2, 2, 2, 1, 1], "good alternate")
    r1 = curate([low])
    r2 = curate([mid])
    r3 = curate([strong, also, low])
    sim.check("S5 score 5 -> blocked (nothing picked)", r1["verdict"] == "blocked" and r1["pick"] is None, r1)
    sim.check("S5 score 7 -> needs-review with the weak pick", r2["verdict"] == "needs-review" and r2["pick"]["id"] == "b", r2)
    sim.check("S5 top 10 -> pick Strong, alternate Also kept", r3["verdict"] == "ready"
              and r3["pick"]["id"] == "c" and (r3["alternate"] or {}).get("id") == "d", r3)
    return {}


# --------------------------------------------------------------------------- #
# Report & main
# --------------------------------------------------------------------------- #

def build_report(sim, tool, out_dir, elapsed_checks):
    counts = sim.scenario_counts()
    scenarios = [
        ("S1", "Tier A full-auto: curate -> licence gate -> download -> verify -> credits"),
        ("S2", "Tier B handoff: download-list -> inbox -> ingest (unsafe + HTML drop) -> verify"),
        ("S3", "Safety gate: forbidden file types rejected"),
        ("S4", "Generated exception: labelled, warned, approval required"),
        ("S5", "Scorecard thresholds"),
    ]
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    all_ok = all(r["ok"] for r in sim.rows)
    lines = [
        "# Simulation Report — Automated Assets Sourcing",
        "",
        "- **Run:** %s" % now,
        "- **Tool under test:** `%s`" % tool,
        "- **Mode:** offline replay on synthetic provider fixtures — no network, no live provider pages, no real licences claimed",
        "- **Result:** **%s** — %d/%d checks passed across %d scenarios" % ("PASS" if all_ok else "FAIL", sum(1 for r in sim.rows if r["ok"]), len(sim.rows), len(counts)),
        "",
        "| Scenario | Checks | Result |",
        "| --- | --- | --- |",
    ]
    for sid, title in scenarios:
        total, passed = counts.get(sid, [0, 0])
        lines.append("| %s — %s | %d/%d | %s |" % (sid, title, passed, total, "PASS" if total and passed == total else "FAIL"))
    lines += [
        "",
        "## What each scenario proves",
        "",
        "- **S1 Tier A:** the scorer picks the highest-scoring candidate per slot, rejects must-avoid / premium / low-res / NC / personal-use candidates, logs one alternate without downloading it, blocks a slot with no eligible candidate instead of generating one, keeps the user's reference untouched, packages the kit, passes `verify`, and generates the CC BY attribution line in `credits.md`.",
        "- **S2 Tier B:** a download list can be handed to the user; `ingest` files good downloads by slot prefix, leaves unsafe files in `inbox/`, `verify` catches an HTML login page saved as `.jpg`, and the kit passes only after the bad download is removed and the slots are recorded as blocked.",
        "- **S3 Safety gate:** PE executable, shell script, HTML masquerade, zip with `payload.exe`, scripted SVG, macro-enabled document and ELF binary are all rejected by `init`/`verify`.",
        "- **S4 Generated exception:** a generated asset is labelled, warned until approved, shown as GENERATED in credits, and cannot be relabelled `downloaded` without a real source.",
        "- **S5 Scorecard:** low score blocks, mid score becomes needs-review, high score is picked with an alternate kept.",
        "",
        "## Limits (honest scope)",
        "",
        "- This simulation validates the workflow rules, decision gates, helper tooling, and package contract. It does **not** exercise live provider websites, real downloads, account login (Figma Community / Canva), or real provider terms — those are validated in a live Tier A/B run.",
        "- Fixture files are synthetic (solid-colour PNGs, a stub TTF, minimal SVGs) and scaled down; they are not deliverables.",
        "- Licence/provider facts remain summaries to verify at download time.",
        "",
    ]
    if not all_ok:
        lines += ["## Failures", ""]
        for r in sim.rows:
            if not r["ok"]:
                lines.append("- **%s / %s** — %s" % (r["scenario"], r["check"], r["detail"]))
        lines.append("")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Offline simulation for the Automated Assets Sourcing skill.")
    ap.add_argument("--out", help="directory to keep simulation artifacts (default: temp dir, removed)")
    ap.add_argument("--report", help="write the markdown report to this file")
    ap.add_argument("--tool", default=str(DEFAULT_TOOL), help="path to kit_tool.py (default: installed copy, else project copy)")
    args = ap.parse_args(argv)

    tool = Path(args.tool).resolve()
    if not tool.exists():
        print("ERROR tool not found: %s" % tool)
        return 2
    if args.out:
        out_dir = Path(args.out).resolve()
        if out_dir.exists():
            shutil.rmtree(out_dir)
        out_dir.mkdir(parents=True)
    else:
        out_dir = Path(tempfile.mkdtemp(prefix="aas-sim-"))
    print("simulation: Automated Assets Sourcing")
    print("tool      : %s" % tool)
    print("artifacts : %s" % out_dir)
    print()

    sim = Sim()
    for fn in (scenario_tier_a, scenario_tier_b, scenario_safety, scenario_generated, scenario_scorecard):
        try:
            fn(sim, out_dir, tool)
        except Exception as exc:  # a crashed scenario is a failed check, not a harness crash
            sim.check("%s crashed" % fn.__name__, False, repr(exc))
        print()

    report = build_report(sim, tool, out_dir, None)
    if args.report:
        rp = Path(args.report)
        rp.parent.mkdir(parents=True, exist_ok=True)
        rp.write_text(report, encoding="utf-8")
        print("report written: %s" % rp)

    counts = sim.scenario_counts()
    for sid in sorted(counts):
        total, passed = counts[sid]
        print("%s: %d/%d checks %s" % (sid, passed, total, "PASS" if passed == total else "FAIL"))

    if not args.out:
        shutil.rmtree(out_dir, ignore_errors=True)
    ok = all(r["ok"] for r in sim.rows)
    print()
    print("ALL SCENARIOS PASSED" if ok else "SIMULATION FAILED (%d failed checks)" % sum(1 for r in sim.rows if not r["ok"]))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
