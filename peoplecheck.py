#!/usr/bin/env python3
# Copyright (c) 2026 Giovanni Brees. Free to use, not for resale: see LICENSE.
"""Counts people per sampled frame and reports the maximum, so a take that gains a person (a listener walking in, an extra
at the frame edge) fails before anyone sees it. Usage: python3 peoplecheck.py <expected> clip.mp4 [...]. Exit 1 on a FAIL."""
import sys, os, cv2
from detect import people
exp = int(sys.argv[1]); bad = 0
for p in sys.argv[2:]:
    cap = cv2.VideoCapture(p); n, i, worst = [0], 0, (0, 0)
    while True:
        ok, fr = cap.read()
        if not ok: break
        if i % 6 == 0:
            c = len(people(fr)); n.append(c)
            if c > worst[0]: worst = (c, i)
        i += 1
    bad += max(n) > exp
    print(os.path.basename(p), 'max people', max(n), 'at frame', worst[1], 'FAIL' if max(n) > exp else 'ok')
sys.exit(1 if bad else 0)
