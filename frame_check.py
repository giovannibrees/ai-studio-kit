#!/usr/bin/env python3
# Copyright (c) 2026 Giovanni Brees. Free to use, not for resale: see LICENSE.
"""Automatic start-frame check, before any person looks at a frame and before any video credit.

python3 frame_check.py <frame.png> --people N [--actors DIR] [--cups N] [--text-ok]
python3 frame_check.py --batch checks.json       # {"frames_dir": "...", "actors": "...", "frames": {"A02": {"people": 1, "who": ["Alex"], "cups": 1}}}

Checks per frame:
- people: the number of people in frame equals --people (a product or hands shot uses 0)
- identity: with --actors DIR (one folder per actor holding real photos, e.g. actors/Alex/front.png), every face larger than
  40 px must match one of the actors expected in the shot (OpenCV YuNet + SFace, same-person threshold 0.363)
- cups: no more cups than --cups (rule: one cup per person)
- text: readable words or numbers (tesseract, confidence 70+) fail unless --text-ok
Prints PASS or FAIL per frame; exit 1 when anything fails. Detectors count objects; they do not judge physics or continuity,
so the independent reviewer still looks at every frame (docs/REVIEW_CHECKLIST.md)."""
import json, sys, argparse, shutil, subprocess, re, os
from pathlib import Path
import cv2
from detect import objects, people
M = Path(__file__).resolve().parent / 'models'; SAME = 0.363
_det = _rec = None
def faces(bgr):
    global _det, _rec
    if _det is None:
        _det = cv2.FaceDetectorYN.create(str(M / 'face_detection_yunet_2023mar.onnx'), '', (320, 320), 0.8)
        _rec = cv2.FaceRecognizerSF.create(str(M / 'face_recognition_sface_2021dec.onnx'), '')
    _det.setInputSize((bgr.shape[1], bgr.shape[0])); _, f = _det.detect(bgr)
    return [_rec.feature(_rec.alignCrop(bgr, r)) for r in (f if f is not None else []) if r[2] >= 40]
_bank = {}
def bank(d):
    if d not in _bank:
        _bank[d] = {}
        for a in sorted(Path(d).iterdir()):
            if a.is_dir():
                fs = [x for p in sorted(a.glob('*')) if p.suffix.lower() in ('.png', '.jpg', '.jpeg') for x in faces(cv2.imread(str(p)))[:1]]
                if fs: _bank[d][a.name] = fs
    return _bank[d]
def ocr(path):
    if not shutil.which('tesseract'): return []
    rows = subprocess.run(['tesseract', str(path), '-', '--psm', '11', 'tsv'], capture_output=True, text=True).stdout.splitlines()[1:]
    return [f[11].strip() for f in (l.split('\t') for l in rows) if len(f) == 12 and float(f[10] or 0) >= 70 and (re.fullmatch(r'[A-Za-z]{4,}', f[11].strip()) or re.search(r'\d{2,}', f[11]))]
def check(path, n_people, actors=None, who=None, cups=None, text_ok=False):
    bgr = cv2.imread(str(path)); fails = []; info = {}
    if bgr is None: return ['cannot read frame'], info
    n = len(people(bgr)); info['people'] = n
    if n != n_people: fails.append(f'{n} people, expected {n_people}')
    if actors:
        b = bank(actors); info['faces'] = []; fs = faces(bgr)
        if n_people > 0 and who and not fs: fails.append('UNKNOWN: ' + ', '.join(who) + ' expected but no face is measurable (turned away, too small or covered): check by eye')
        for f in fs:
            name, s = max(((k, max(float(_rec.match(f, r, cv2.FaceRecognizerSF_FR_COSINE)) for r in v)) for k, v in b.items()), key=lambda x: x[1], default=('unknown', 0.0))
            info['faces'].append((name if s >= SAME else 'unknown', round(s, 2)))
            if s < SAME: fails.append(f'face matches no actor (best {name} {s:.2f})')
            elif who and name not in who: fails.append(f'{name} in frame, expected {", ".join(who)}')
    if cups is not None:
        c = sum(o[0] == 'cup' for o in objects(bgr)); info['cups'] = c
        if c > cups: fails.append(f'{c} cups, at most {cups} expected')
    if not text_ok:
        w = ocr(path)
        if w: fails.append('readable text: ' + ' '.join(w[:5]))
    return fails, info
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('frame', nargs='?'); ap.add_argument('--batch'); ap.add_argument('--people', type=int, default=1)
    ap.add_argument('--actors'); ap.add_argument('--cups', type=int); ap.add_argument('--text-ok', action='store_true'); a = ap.parse_args(); bad = 0
    if a.batch:
        j = json.load(open(a.batch)); fd = Path(j['frames_dir'])
        for k, s in j['frames'].items():
            p = next((fd / (k + e) for e in ('.png', '.jpg') if (fd / (k + e)).exists()), None)
            if p is None: print(k, 'no frame'); bad += 1; continue
            fails, info = check(p, s.get('people', 1), j.get('actors'), s.get('who'), s.get('cups'), s.get('text_ok', False)); bad += bool(fails)
            print(k, 'PASS' if not fails else 'FAIL', '; '.join(fails), info)
    else:
        fails, info = check(a.frame, a.people, a.actors, None, a.cups, a.text_ok); bad = bool(fails)
        print(os.path.basename(a.frame), 'PASS' if not fails else 'FAIL', '; '.join(fails), info)
    sys.exit(1 if bad else 0)
if __name__ == '__main__': main()
