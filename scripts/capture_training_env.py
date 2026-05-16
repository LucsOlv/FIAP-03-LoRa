#!/usr/bin/env python3
from __future__ import annotations

import json
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


def _run(command: list[str]) -> dict[str, Any]:
    executable = shutil.which(command[0])
    if not executable:
        return {"available": False, "command": command}
    result = subprocess.run(
        [executable, *command[1:]],
        check=False,
        capture_output=True,
        text=True,
        timeout=20,
    )
    return {
        "available": True,
        "command": [executable, *command[1:]],
        "returncode": result.returncode,
        "stdout": result.stdout.strip()[:4000],
        "stderr": result.stderr.strip()[:4000],
    }


def collect_environment() -> dict[str, Any]:
    evidence: dict[str, Any] = {
        "python": sys.version,
        "platform": platform.platform(),
        "commands": {
            "rocminfo": _run(["rocminfo"]),
            "rocm-smi": _run(["rocm-smi"]),
            "nvidia-smi": _run(["nvidia-smi"]),
        },
    }
    try:
        import torch

        evidence["torch"] = {
            "version": torch.__version__,
            "cuda_available": torch.cuda.is_available(),
            "cuda_device_count": torch.cuda.device_count(),
            "hip_version": getattr(torch.version, "hip", None),
            "cuda_version": getattr(torch.version, "cuda", None),
            "devices": [
                {
                    "index": index,
                    "name": torch.cuda.get_device_name(index),
                    "memory_total": torch.cuda.get_device_properties(index).total_memory,
                }
                for index in range(torch.cuda.device_count())
            ],
        }
    except Exception as exc:
        evidence["torch"] = {"available": False, "error": str(exc)}
    return evidence


def main() -> None:
    output_path = Path("outputs/training_env.json")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    evidence = collect_environment()
    output_path.write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Evidencia de ambiente salva em {output_path}")


if __name__ == "__main__":
    main()
