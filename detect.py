#!/usr/bin/env python3
# Copyright (c) 2026 Giovanni Brees. Free to use, not for resale: see LICENSE.
"""Shared object detector for the checks: people, cups, cars (MediaPipe EfficientDet-Lite2, Apache 2.0, models/efficientdet_lite2.tflite).
objects(bgr) -> [(label, score, (x0, y0, x1, y1))]"""
import os, cv2, mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
_d = None
def objects(bgr, conf=0.35):
    global _d
    if _d is None:
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'models/efficientdet_lite2.tflite')
        if not os.path.exists(p): raise SystemExit('models missing: run ./get_models.sh first')
        _d = vision.ObjectDetector.create_from_options(vision.ObjectDetectorOptions(base_options=BaseOptions(model_asset_path=p), score_threshold=conf, max_results=40))
    r = _d.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)))
    return [(d.categories[0].category_name, d.categories[0].score, (d.bounding_box.origin_x, d.bounding_box.origin_y, d.bounding_box.origin_x + d.bounding_box.width, d.bounding_box.origin_y + d.bounding_box.height)) for d in r.detections]
def people(bgr, min_height=0.12):
    h = bgr.shape[0]; return [o for o in objects(bgr) if o[0] == 'person' and (o[2][3] - o[2][1]) > min_height * h]
