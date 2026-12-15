#!/usr/bin/env python3
# Copyright (c) 2026 Giovanni Brees. Free to use, not for resale: see LICENSE.
"""Person cut-out for plate composites: cut the actor out of an approved frame and place them on one fixed background plate, so the set never changes between shots.
Usage: python3 cutout.py frame.png out.png
Person cut-out with BiRefNet-lite (MIT, models/birefnet.onnx). cutout(path) -> RGBA PIL image, alpha = person + held props."""
import numpy as np, onnxruntime as ort
from PIL import Image
_s = None
def cutout(path, size=1024):
    global _s
    if _s is None:
        _s = ort.InferenceSession(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), 'models/birefnet.onnx'), providers=['CPUExecutionProvider'])
    im = Image.open(path).convert('RGB'); W, H = im.size
    x = np.asarray(im.resize((size, size), Image.BILINEAR), np.float32) / 255
    x = (x - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]
    x = x.transpose(2, 0, 1)[None].astype(np.float32)
    o = _s.run(None, {_s.get_inputs()[0].name: x})[-1][0, 0]
    m = 1 / (1 + np.exp(-o))
    a = Image.fromarray((m * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
    out = im.convert('RGBA'); out.putalpha(a); return out
if __name__ == '__main__':
    import sys; cutout(sys.argv[1]).save(sys.argv[2])
