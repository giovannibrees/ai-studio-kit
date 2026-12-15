#!/usr/bin/env python3
# Copyright (c) 2026 Giovanni Brees. Free to use, not for resale: see LICENSE.
"""Cut continuity check: the last frame of every shot next to the first frame of the next shot, with the background
objects that must carry over (people far away, cars, buses, trucks, bicycles) measured in both.

A moving background object keeps its state across a cut: a bus that drives away keeps getting smaller, a far walker who
walks away gets farther, nobody appears or vanishes. Sizes are compared relative to the tallest person in frame, so a wide
cut to a medium of the same moment still compares fairly.

Usage: python3 cut_check.py cutlist.json out_dir
cutlist.json: [{"id": "2A", "clip": "takes/2A.mp4", "in": 0.5, "out": 3.5,
                "moving": {"bus": "away", "person": "away"}}, ...]
  moving: optional, per COCO label, "away" (must not grow), "toward" (must not shrink), "parked" (must not change much).
  framing: optional, "close" for a close-up whose background is a narrow, defocused slice: counts are not compared into or
  out of it (things leave the frame), only the size of objects seen on both sides of the cut.
Exit 1 when a pair fails; the pair sheets in out_dir go to the reviewer either way."""
import sys, json, os, subprocess, cv2, numpy as np
import detect
BG = {'bus', 'car', 'truck', 'bicycle', 'motorcycle', 'person'}

def frame(clip, t):
    p = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{max(t, 0):.3f}', '-i', clip, '-frames:v', '1', '-f', 'image2pipe',
                        '-vcodec', 'png', '-'], capture_output=True).stdout
    return cv2.imdecode(np.frombuffer(p, np.uint8), cv2.IMREAD_COLOR)

def census(img):
    obs = [o for o in detect.objects(img) if o[0] in BG]
    lead = max([o[2][3] - o[2][1] for o in obs if o[0] == 'person'] or [img.shape[0]])
    out = {}
    for lab, sc, (x0, y0, x1, y1) in obs:
        h = (y1 - y0) / lead
        if lab == 'person' and h > 0.8: continue          # the leads themselves
        out.setdefault(lab, []).append(round(h, 3))
    return {k: sorted(v, reverse=True) for k, v in out.items()}, obs

def draw(img, obs, title):
    v = img.copy()
    for lab, sc, (x0, y0, x1, y1) in obs:
        cv2.rectangle(v, (int(x0), int(y0)), (int(x1), int(y1)), (0, 255, 255), 2)
        cv2.putText(v, lab, (int(x0), int(y0) - 6), 0, 0.8, (0, 255, 255), 2)
    cv2.putText(v, title, (16, 40), 0, 1.2, (255, 255, 255), 3)
    return cv2.resize(v, (960, int(960 * v.shape[0] / v.shape[1])))

def main(cl, out):
    shots = json.load(open(cl)); os.makedirs(out, exist_ok=True); fails = []
    for a, b in zip(shots, shots[1:]):
        fa, fb = frame(a['clip'], a['out'] - 0.05), frame(b['clip'], b['in'])
        ca, oa = census(fa); cb, ob = census(fb)
        notes = []
        close = 'close' in (a.get('framing'), b.get('framing'))
        for lab in sorted(set(ca) | set(cb)):
            na, nb = len(ca.get(lab, [])), len(cb.get(lab, []))
            if not close and lab in ('bus', 'truck') and na != nb: notes.append(f'{lab} count {na} -> {nb}')
            if not close and lab == 'person' and abs(na - nb) >= 2: notes.append(f'far people {na} -> {nb}')
            way = (b.get('moving') or a.get('moving') or {}).get(lab)
            if na and nb:
                ra, rb = ca[lab][0], cb[lab][0]
                if way == 'away' and rb > ra * 1.15: notes.append(f'{lab} moving away but grows {ra} -> {rb}')
                if way == 'toward' and rb < ra * 0.85: notes.append(f'{lab} coming toward but shrinks {ra} -> {rb}')
                if way == 'parked' and not 0.7 < rb / ra < 1.4: notes.append(f'parked {lab} changes size {ra} -> {rb}')
        sheet = np.hstack([draw(fa, oa, f"{a['id']} last"), draw(fb, ob, f"{b['id']} first")])
        cv2.imwrite(os.path.join(out, f"cut_{a['id']}_{b['id']}.jpg"), sheet, [cv2.IMWRITE_JPEG_QUALITY, 85])
        print(f"{a['id']} -> {b['id']}: " + ('; '.join(notes) if notes else 'ok') + f"   {ca} | {cb}")
        if notes: fails.append((a['id'], b['id'], notes))
    print('CUT CHECK ' + ('FAILED' if fails else 'PASSED (still send the pair sheets to the reviewer)'))
    sys.exit(1 if fails else 0)

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
