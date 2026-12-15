#!/usr/bin/env python3
# Copyright (c) 2026 Giovanni Brees. Free to use, not for resale: see LICENSE.
"""Identity drift in a clip: SFace similarity of the largest face in each sampled frame against a reference image (default: the clip's first frame).
Usage: python3 idcheck.py clip.mp4 [ref.jpg]. SFace same-person threshold is 0.363 (a guide, not calibrated
for generated faces: side views score low when correct). Prints UNKNOWN and exits 2 when the face is measurable in under half the samples."""
import sys, os, cv2, numpy as np
M = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'models/')
if not os.path.exists(M + 'face_detection_yunet_2023mar.onnx'): raise SystemExit('models missing: run ./get_models.sh first')
det = cv2.FaceDetectorYN.create(M + 'face_detection_yunet_2023mar.onnx', '', (320, 320), 0.6); rec = cv2.FaceRecognizerSF.create(M + 'face_recognition_sface_2021dec.onnx', '')
def feat(img):
    det.setInputSize((img.shape[1], img.shape[0])); _, f = det.detect(img)
    if f is None: return None
    f = max(f, key=lambda r: r[2] * r[3]); return rec.feature(rec.alignCrop(img, f))
cap = cv2.VideoCapture(sys.argv[1]); frames = []
while True:
    ok, fr = cap.read()
    if not ok: break
    frames.append(fr)
ref = feat(cv2.imread(sys.argv[2])) if len(sys.argv) > 2 else feat(frames[0])
s = [rec.match(ref, f, cv2.FaceRecognizerSF_FR_COSINE) for f in (feat(x) for x in frames[::4]) if f is not None] if ref is not None else []
n = len(frames[::4]); cov = len(s) / max(1, n)
if ref is None or cov < 0.5: print(os.path.basename(sys.argv[1]), 'UNKNOWN: a face was measurable in', len(s), 'of', n, 'samples; check this take by eye'); sys.exit(2)
print(os.path.basename(sys.argv[1]), 'min', round(min(s), 2), 'mean', round(float(np.mean(s)), 2), 'last', round(s[-1], 2), 'faces', len(s), '/', n)
