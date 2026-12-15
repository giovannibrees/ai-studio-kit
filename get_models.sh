#!/usr/bin/env bash
# Copyright (c) 2026 Giovanni Brees. Free to use, not for resale: see LICENSE.
# Downloads the models the checks use into models/ (about 280 MB, all permissively licensed: Apache 2.0 or MIT).
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p models; cd models
get() { [ -s "$1" ] || { echo "downloading $1"; curl -fsSL -o "$1" "$2"; }; }
get efficientdet_lite2.tflite https://storage.googleapis.com/mediapipe-models/object_detector/efficientdet_lite2/float16/latest/efficientdet_lite2.tflite
get face_landmarker.task https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/latest/face_landmarker.task
get face_detection_yunet_2023mar.onnx https://huggingface.co/opencv/face_detection_yunet/resolve/main/face_detection_yunet_2023mar.onnx
get face_recognition_sface_2021dec.onnx https://huggingface.co/opencv/face_recognition_sface/resolve/main/face_recognition_sface_2021dec.onnx
get birefnet.onnx https://huggingface.co/onnx-community/BiRefNet_lite-ONNX/resolve/main/onnx/model.onnx
echo "models ready"
