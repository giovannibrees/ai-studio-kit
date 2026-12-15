#!/usr/bin/env python3
# Copyright (c) 2026 Giovanni Brees. Free to use, not for resale: see LICENSE.
"""Free checks of the delivery path with synthetic clips (no credits, no keys): python3 tests/test_delivery.py
Covers: master size and aspect, short takes, narration that does not fit, soundtrack kept by finish.py, take length check."""
import json, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import cut, finish, kie

def ff(*a): subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True)
def clip(path, secs, size="1920x1080", fps=30): path.parent.mkdir(parents=True, exist_ok=True); ff("-f", "lavfi", "-i", f"testsrc2=s={size}:r={fps}:d={secs}", "-pix_fmt", "yuv420p", str(path))
def tone(path, secs): path.parent.mkdir(parents=True, exist_ok=True); ff("-f", "lavfi", "-i", f"sine=f=440:d={secs}", str(path))
def streams(path): return subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height", "-of", "csv=p=0", str(path)], capture_output=True, text=True).stdout.split()

def project(d, aspect=None, take_secs=6.0, vo_secs=2.0):
    p = Path(d); b = {"rows": [{"id": "s01", "seconds": 5, "vo": "x"}, {"id": "s02", "seconds": 5}]}
    if aspect: b["aspect"] = aspect
    for r in b["rows"]:
        clip(p / "takes" / r["id"] / "t1.mp4", take_secs, "1080x1920" if aspect == "9:16" else "1920x1080")
        clip(p / "finals" / f"{r['id']}.mp4", take_secs, "1080x1920" if aspect == "9:16" else "1920x1080")
        (p / "takes" / r["id"] / "takes.json").write_text(json.dumps({"t1": {"clean": [0, take_secs]}}))
    tone(p / "vo" / "lines" / "s01.mp3", vo_secs); (p / "music").mkdir(exist_ok=True)
    return p, b, {"clips": {r["id"]: {"take": "t1"} for r in b["rows"]}}

ok = True
def check(name, cond, detail=""):
    global ok; ok &= bool(cond); print("PASS" if cond else "FAIL", name, detail)

with tempfile.TemporaryDirectory() as d:
    p, b, ap = project(d); out = cut.build(p, b, ap, final=True); s = streams(out)
    check("16:9 final is 1920x1080 with sound", "video,1920,1080" in s and "audio" in s, str(s))
    out = cut.build(p, b, ap, final=False); check("16:9 draft is 1280x720", "video,1280,720" in streams(out))
    fin = Path(d) / "finished.mp4"; finish.finish(str(p / "cut" / "final.mp4"), str(fin), crf=30)
    check("finish.py keeps the soundtrack", "audio" in streams(fin), str(streams(fin)))
with tempfile.TemporaryDirectory() as d:
    p, b, ap = project(d, aspect="9:16"); out = cut.build(p, b, ap, final=True)
    check("9:16 final is 1080x1920", "video,1080,1920" in streams(out), str(streams(out)))
with tempfile.TemporaryDirectory() as d:
    p, b, ap = project(d, take_secs=2.0)
    try: cut.build(p, b, ap, final=True); check("short take stops the cut", False)
    except SystemExit as e: check("short take stops the cut", "needs" in str(e))
    check("kie.healthy rejects a 2 s take for a 5 s row", not kie.healthy(p / "takes" / "s01" / "t1.mp4", 5))
    check("kie.healthy accepts it when 2 s was asked", kie.healthy(p / "takes" / "s01" / "t1.mp4", 2))
with tempfile.TemporaryDirectory() as d:
    p, b, ap = project(d, vo_secs=7.0)
    try: cut.build(p, b, ap, final=True); check("narration longer than its row stops the cut", False)
    except SystemExit as e: check("narration longer than its row stops the cut", "narration" in str(e))
sys.exit(0 if ok else 1)
