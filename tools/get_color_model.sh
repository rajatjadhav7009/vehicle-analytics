#!/usr/bin/env bash
# Copies the car colour model (and a sample video) out of DeepStream 6.3,
# the last release that included it, then converts the model to ONNX.
set -euo pipefail
cd "$(dirname "$0")/.."
OLD=nvcr.io/nvidia/deepstream:6.3-gc-triton-devel
DS=/opt/nvidia/deepstream/deepstream-6.3/samples

mkdir -p models/color videos
docker run --rm --user root --entrypoint bash -v "$PWD/models/color:/out" -v "$PWD/videos:/video" "$OLD" -c \
  "cp $DS/models/Secondary_CarColor/{resnet18.caffemodel,resnet18.prototxt,labels.txt} /out/ &&
   cp $DS/streams/sample_1080p_h264.mp4 /video/traffic.mp4"

# these exact versions are needed: the converter is old
docker run --rm -e PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION=python \
  -v "$PWD/models/color:/m" python:3.12-slim bash -c \
  "pip install -q onnx==1.17.0 'protobuf<6' numpy &&
   pip install -q --no-deps caffe2onnx==2.0.1 &&
   python -m caffe2onnx.convert --prototxt /m/resnet18.prototxt \
     --caffemodel /m/resnet18.caffemodel --onnx /m/carcolor.onnx"

ls -lh models/color/carcolor.onnx videos/traffic.mp4
echo "DONE"
