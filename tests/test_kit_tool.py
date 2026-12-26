#!/usr/bin/env python3
"""Tests for scripts/kit_tool.py — stdlib only, runs with: python3 tests/test_kit_tool.py"""
import json
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOL = HERE.parent / "scripts" / "kit_tool.py"


def run(*args):
    p = subprocess.run([sys.executable, str(TOOL)] + [str(a) for a in args],
                       capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def make_png(w, h, path):
    raw = b"".join(b"\x00" + b"\xff\x00\x00" * w for _ in range(h))

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)

    sig = b"\x89PNG\r\n\x1a\n"
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    idat = zlib.compress(raw)
    Path(path).write_bytes(sig + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b""))


SVG_OK = '<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 48 48"><rect width="48" height="48"/></svg>'
SVG_BAD = '<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" onload="alert(1)"><script>x</script></svg>'
FONT = b"\x00\x01\x00\x00" + b"\x00" * 200


def fill_ready(slot, **kw):
    slot["status"] = "ready"
    slot["source"].update({"provider": "Unsplash", "page_url": "https://unsplash.com/photos/x",
                           "title": "Dawn", "author": "Jane Doe"})
    slot["license"].update({"name": "Unsplash License", "url": "https://unsplash.com/license",
                            "seen": "2026-12-26", "commercial": True, "modify": True,
                            "attribution_required": False, "attribution_text": ""})
    slot.update(kw)


def main():
    tmp = Path(tempfile.mkdtemp(prefix="aas-test-"))
    failures = []

    def check(name, cond, detail=""):
        if not cond:
            failures.append("%s %s" % (name, detail))
            print("FAIL", name, detail)
        else:
            print("ok  ", name)

    try:
        # ---------- good kit ----------
        kit = tmp / "good-kit"
        for d in ["00-brief", "01-images", "02-fonts", "03-icons", "references/demo"]:
            (kit / d).mkdir(parents=True)
        make_png(240, 120, kit / "01-images" / "IMG-01_dawn-ridge.png")
        (kit / "02-fonts" / "FONT-01_open.ttf").write_bytes(FONT)
        (kit / "03-icons" / "ICON-01_star.svg").write_text(SVG_OK)
        (kit / "03-icons" / "ICON-01b_plus.svg").write_text(SVG_OK)
        (kit / "references" / "demo" / "note.txt").write_text("example project")
        (kit / "references" / "README.md").write_text("# refs")
        rc, out = run("init", kit)
        check("init good exit 0", rc == 0, out)
        m = json.loads((kit / "manifest.json").read_text())
        by_id = {s["slot_id"]: s for s in m["slots"]}
        check("init first pass sees stray extra as UNASSIGNED", "UNASSIGNED" in by_id, str(by_id))
        # declare the extra file on its parent slot, drop the stray entry, re-run init
        m["slots"] = [s for s in m["slots"] if s["slot_id"] != "UNASSIGNED"]
        by_id["ICON-01"]["extra_files"] = ["03-icons/ICON-01b_plus.svg"]
        (kit / "manifest.json").write_text(json.dumps(m, indent=2))
        rc, out = run("init", kit)
        m = json.loads((kit / "manifest.json").read_text())
        by_id = {s["slot_id"]: s for s in m["slots"]}
        check("init skips declared extra_files", set(by_id) == {"IMG-01", "FONT-01", "ICON-01"}, str(by_id))
        check("init reads png dims", by_id["IMG-01"]["technical"]["width"] == 240, str(by_id["IMG-01"]["technical"]))
        check("init records reference", len(m["references"]) == 1, str(m["references"]))
        fill_ready(by_id["IMG-01"], spec={"min_width": 200, "min_height": 100})
        fill_ready(by_id["FONT-01"], origin="downloaded")
        by_id["FONT-01"]["license"]["name"] = "SIL OFL 1.1"
        by_id["FONT-01"]["source"]["page_url"] = "https://fonts.google.com/specimen/X"
        fill_ready(by_id["ICON-01"])
        m["slots"].append({"slot_id": "TPL-01", "role": "Frame", "kind": "template", "spec": {},
                           "priority": "should", "status": "blocked", "origin": "downloaded",
                           "file": None, "source": {}, "license": {}, "notes": "only paid matches"})
        m["blocked"].append({"slot_id": "TPL-01", "reason": "only paid matches", "next_action": "drop slot"})
        (kit / "manifest.json").write_text(json.dumps(m, indent=2))
        rc, out = run("verify", kit)
        check("verify good PASS", rc == 0 and "RESULT: PASS" in out, out)
        rc, out = run("credits", kit)
        check("credits exit 0", rc == 0 and (kit / "credits.md").exists(), out)
        rc, out = run("verify", kit)
        check("verify after credits PASS", rc == 0, out)
        check("credits lists attribution section", "Attribution required" in (kit / "credits.md").read_text())

        # ---------- bad kit: safety + licence + technical ----------
        bad = tmp / "bad-kit"
        for d in ["01-images", "03-icons", "inbox"]:
            (bad / d).mkdir(parents=True)
        (bad / "01-images" / "IMG-01_page.jpg").write_text("<!DOCTYPE html><html><body>login</body></html>")
        (bad / "01-images" / "IMG-02_tool.png").write_bytes(b"MZ" + b"\x90" * 100)
        (bad / "01-images" / "IMG-03_script.png").write_bytes(b"#!/bin/sh\necho hi\n")
        (bad / "01-images" / "IMG-04_tiny.png")  # placeholder replaced below
        make_png(100, 100, bad / "01-images" / "IMG-04_tiny.png")
        (bad / "01-images" / "IMG-05_nc.png")
        make_png(240, 120, bad / "01-images" / "IMG-05_nc.png")
        make_png(240, 120, bad / "01-images" / "IMG-06_nolink.png")
        with zipfile.ZipFile(bad / "01-images" / "TPL-01_bundle.zip", "w") as zf:
            zf.writestr("evil.exe", "MZ")
        (bad / "03-icons" / "ICON-01_bad.svg").write_text(SVG_BAD)
        rc, out = run("init", bad)
        check("init bad exit 0", rc == 0, out)
        bm = json.loads((bad / "manifest.json").read_text())
        bid = {s["slot_id"]: s for s in bm["slots"]}
        check("init blocks exe-magic file", bid["IMG-02"]["status"] == "blocked" and "UNSAFE" in bid["IMG-02"]["notes"], str(bid["IMG-02"]))
        check("init blocks script file", bid["IMG-03"]["status"] == "blocked", str(bid["IMG-03"]))
        check("init blocks zip-with-exe", bid["TPL-01"]["status"] == "blocked", str(bid.get("TPL-01")))
        check("init blocks svg-with-script", bid["ICON-01"]["status"] == "blocked", str(bid.get("ICON-01")))
        # replace IMG-04 after init to trigger sha256 + size mismatch
        make_png(100, 101, bad / "01-images" / "IMG-04_tiny.png")
        # IMG-01: ready but HTML masquerade + licence ok
        fill_ready(bid["IMG-01"])
        bid["IMG-01"]["license"].update({"commercial": False, "modify": False, "name": "CC BY-NC 4.0"})
        # IMG-04: tiny vs spec
        fill_ready(bid["IMG-04"], spec={"min_width": 500})
        # IMG-05: ready but NC + missing attribution text
        fill_ready(bid["IMG-05"])
        bid["IMG-05"]["license"].update({"name": "CC BY 4.0", "commercial": False, "modify": True,
                                         "attribution_required": True, "attribution_text": ""})
        # IMG-06: ready but no source page/author
        fill_ready(bid["IMG-06"])
        bid["IMG-06"]["source"].update({"page_url": "", "author": ""})
        # missing file
        bm["slots"].append({"slot_id": "TEX-01", "role": "grain", "kind": "texture", "spec": {},
                            "priority": "should", "status": "ready", "file": "04-textures/TEX-01_grain.png",
                            "source": {}, "license": {}})
        # blocked without reason
        bm["slots"].append({"slot_id": "FONT-01", "role": "x", "kind": "font", "spec": {},
                            "priority": "should", "status": "blocked", "file": None, "notes": ""})
        # generated ready without approval
        make_png(300, 300, bad / "01-images" / "IMG-07_gen.png")
        bm["slots"].append({"slot_id": "IMG-07", "role": "gen", "kind": "image", "spec": {}, "priority": "should",
                            "status": "ready", "origin": "generated", "generated_with": "model-x",
                            "file": "01-images/IMG-07_gen.png", "source": {"page_url": "", "author": ""},
                            "license": {"name": "tool terms", "seen": "2026-12-26", "commercial": True,
                                        "modify": True, "attribution_required": False}, "notes": ""})
        (bad / "manifest.json").write_text(json.dumps(bm, indent=2))
        rc, out = run("verify", bad)
        check("verify bad FAIL", rc == 1, out)
        for needle in [
            "UNSAFE FILE rejected",
            "looks like HTML",
            "sha256 mismatch",  # replaced IMG-04 after init
            "width 100 < min_width 500",
            "licence must allow commercial use",
            "attribution required but attribution_text is empty",
            "ready requires source.page_url",
            "file missing: 04-textures/TEX-01_grain.png",
            "blocked slot needs a note or a blocked[] entry",
            "generated asset marked ready without approved_by_user",
        ]:
            check("bad verify reports: " + needle[:38], needle in out, out)

        # ---------- ingest ----------
        ing = tmp / "ingested-kit"
        (ing / "inbox").mkdir(parents=True)
        (ing / "inbox" / "ICON-01_star.svg").write_text(SVG_OK)
        (ing / "inbox" / "evil.exe").write_bytes(b"MZ" + b"\x00" * 20)
        (ing / "inbox" / "random.png").write_bytes(b"\x89PNG\r\n\x1a\n")
        rc, out = run("ingest", ing)
        check("ingest exit 0", rc == 0, out)
        check("ingest moved good svg", (ing / "03-icons" / "ICON-01_star.svg").exists(), out)
        check("ingest left unsafe in inbox", (ing / "inbox" / "evil.exe").exists() and "UNSAFE" in out, out)
        check("ingest skipped unlabelled", (ing / "inbox" / "random.png").exists(), out)
        check("ingest created manifest", (ing / "manifest.json").exists(), out)

        # ---------- credits on bad kit (should still generate, with labels) ----------
        rc, out = run("credits", bad)
        check("credits bad exit 0", rc == 0)
        txt = (bad / "credits.md").read_text()
        check("credits labels generated", "GENERATED" in txt, txt)
        check("credits lists blocked", "Blocked / missing" in txt)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print()
    if failures:
        print("FAILED: %d" % len(failures))
        return 1
    print("ALL TESTS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
