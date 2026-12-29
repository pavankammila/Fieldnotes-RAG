#!/usr/bin/env bash
set -euo pipefail
export CMAKE_BUILD_PARALLEL_LEVEL=2
export CMAKE_ARGS="-DGGML_NATIVE=OFF"
python -m pip install -r requirements.txt
python setup_models.py
python engine.py
