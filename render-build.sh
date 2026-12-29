#!/usr/bin/env bash
set -euo pipefail
python -m pip install -r requirements.txt
python setup_models.py
python engine.py
