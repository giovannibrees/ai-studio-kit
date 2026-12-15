#!/usr/bin/env python3
# Copyright (c) 2026 Giovanni Brees. Free to use, not for resale: see LICENSE.
"""Lip-sync check: mouth opening per frame (MediaPipe face landmarks) against the speech envelope.
Reports best correlation, the lag at which it peaks (+ = mouth late), and mouth motion while nobody speaks.
This shows gross timing problems only. It cannot prove the right words, mouth shapes or speaker, and "face" below 0.8 means
the score is not reliable. A person still watches and listens.
Usage: python3 lipcheck.py clip.mp4 [audio.wav]  (default audio: the clip's own track)."""
import sys, subprocess, numpy as np, cv2, mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
def mouth_series(path):
    lm = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), 'models/face_landmarker.task')), num_faces=3))
    cap = cv2.VideoCapture(path); fps = cap.get(cv2.CAP_PROP_FPS); out = []
    while True:
        ok, fr = cap.read()
        if not ok: break
        r = lm.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)))
        if not r.face_landmarks: out.append(np.nan); continue
        f = max(r.face_landmarks, key=lambda p: abs(p[10].y - p[152].y))   # largest face = speaker
        out.append(abs(f[13].y - f[14].y) / max(1e-6, abs(f[10].y - f[152].y)))
    return np.array(out), fps
def envelope(path, fps, n):
    a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', '16000', '-f', 's16le', '-'], capture_output=True).stdout, np.int16).astype(np.float32)
    hop = 16000 / fps; a = np.pad(a, (0, max(0, int(n * hop) + 1 - len(a)))); e = np.array([np.sqrt(np.mean(a[int(i * hop):int((i + 1) * hop)] ** 2) + 1e-9) for i in range(n)])
    return e / (e.max() + 1e-9)
def check(clip, audio=None):
    m, fps = mouth_series(clip); n = len(m); e = envelope(audio or clip, fps, n)
    ok = ~np.isnan(m); mm = np.where(ok, m, np.nanmean(m)); mm = (mm - mm.mean()) / (mm.std() + 1e-9); ee = (e - e.mean()) / (e.std() + 1e-9)
    best = max(((np.mean(mm[max(0, L):n + min(0, L)] * ee[max(0, -L):n - max(0, L)]), L) for L in range(-8, 9)))
    sil = e < 0.08; mf = np.where(ok, m, np.nanmean(m)); motion = np.abs(np.diff(mf, prepend=mf[0]))
    return dict(face=round(float(ok.mean()), 2), corr=round(float(best[0]), 2), lag_s=round(best[1] / fps, 2), silent_motion=round(float(motion[sil].mean() / (motion[~sil].mean() + 1e-9)) if sil.any() and (~sil).any() else -1, 2))
if __name__ == '__main__':
    print(check(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
