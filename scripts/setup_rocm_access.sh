#!/usr/bin/env bash
set -euo pipefail

TARGET_USER="${1:-${USER}}"

if [[ "${EUID}" -ne 0 ]]; then
  echo "Este script precisa de sudo/root para alterar grupos e permissoes."
  echo "Execute: sudo bash scripts/setup_rocm_access.sh ${TARGET_USER}"
  exit 1
fi

if ! getent group render >/dev/null; then
  groupadd render
fi

if ! getent group video >/dev/null; then
  groupadd video
fi

usermod -aG render,video "${TARGET_USER}"

if [[ -e /dev/kfd ]]; then
  chgrp render /dev/kfd || true
  chmod 660 /dev/kfd || true
fi

if [[ -d /dev/dri ]]; then
  chgrp render /dev/dri/renderD* 2>/dev/null || true
  chmod 660 /dev/dri/renderD* 2>/dev/null || true
  chgrp video /dev/dri/card* 2>/dev/null || true
  chmod 660 /dev/dri/card* 2>/dev/null || true
fi

echo "Usuario ${TARGET_USER} adicionado aos grupos render e video."
echo "Para aplicar a nova sessao de grupos, faca logout/login ou reinicie."
echo "Depois valide com: .venv/bin/python scripts/capture_training_env.py"
