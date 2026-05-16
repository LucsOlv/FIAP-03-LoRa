#!/usr/bin/env bash
set -euo pipefail

PYTHON_BIN="${PYTHON_BIN:-.venv/bin/python}"
ROCM_INDEX_URL="${ROCM_INDEX_URL:-https://download.pytorch.org/whl/rocm6.4}"

if [[ ! -x "${PYTHON_BIN}" ]]; then
  echo "Python do virtualenv nao encontrado em ${PYTHON_BIN}."
  exit 1
fi

"${PYTHON_BIN}" -m pip uninstall -y torch torchvision torchaudio triton pytorch-triton-rocm || true
"${PYTHON_BIN}" -m pip install torch torchvision torchaudio --index-url "${ROCM_INDEX_URL}"

"${PYTHON_BIN}" - <<'PY'
import torch

print("torch:", torch.__version__)
print("torch.version.hip:", getattr(torch.version, "hip", None))
print("torch.cuda.is_available:", torch.cuda.is_available())
print("device_count:", torch.cuda.device_count())
if torch.cuda.is_available():
    print("device 0:", torch.cuda.get_device_name(0))
PY
