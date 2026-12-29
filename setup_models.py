"""Fetch both public weights, verifying each download before use."""

import hashlib
import os
import shutil
import tarfile
import urllib.request
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"
DATA.mkdir(exist_ok=True)


def fetch(name, url, digest):
    path = DATA / name
    if not path.exists():
        print("Downloading", name, flush=True)
        partial = DATA / (name + ".part")
        with (
            urllib.request.urlopen(url, timeout=120) as response,
            partial.open("wb") as out,
        ):
            shutil.copyfileobj(response, out)
    else:
        partial = path
    with partial.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != digest:
            raise ValueError(f"Checksum mismatch. Remove {partial} and retry.")
    partial.replace(path)
    return path


encoder = fetch(
    "encoder.tar.gz",
    "https://chroma-onnx-models.s3.amazonaws.com/all-MiniLM-L6-v2/onnx.tar.gz",
    "913d7300ceae3b2dbc2c50d1de4baacab4be7b9380491c27fab7418616a16ec3",
)
with tarfile.open(encoder) as archive:
    archive.extractall(DATA, filter="data")
if os.getenv("LOCAL_QWEN") == "1":
    fetch(
        "model.gguf",
        "https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_k_m.gguf",
        "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db",
    )
