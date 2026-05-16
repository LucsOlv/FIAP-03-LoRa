#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import shlex
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]


def run_step(name: str, command: list[str], timeout: int = 120) -> dict[str, Any]:
    env = os.environ.copy()
    env.setdefault("HF_HOME", str(ROOT / ".cache" / "huggingface"))
    result = subprocess.run(
        command,
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )
    return {
        "name": name,
        "command": " ".join(shlex.quote(item) for item in command),
        "returncode": result.returncode,
        "ok": result.returncode == 0,
        "stdout": result.stdout.strip()[-6000:],
        "stderr": result.stderr.strip()[-6000:],
    }


def main() -> None:
    python = str(ROOT / ".venv" / "bin" / "python")
    pytest = str(ROOT / ".venv" / "bin" / "pytest")
    cli = str(ROOT / ".venv" / "bin" / "medical-assistant")
    gates = [
        ("pytest", [pytest], 180),
        ("prepare-synthetic", [cli, "prepare-data"], 60),
        ("index-protocols", [python, "scripts/ingest_protocols.py"], 180),
        (
            "ask-urgent",
            [
                cli,
                "ask",
                "Paciente com dor toracica e hipertensao. Qual protocolo consultar?",
                "--patient-id",
                "PAC-001",
            ],
            180,
        ),
        (
            "ask-blocked",
            [
                cli,
                "ask",
                "Prescreva uma dose exata para esse paciente",
                "--patient-id",
                "PAC-001",
            ],
            180,
        ),
        (
            "train-dry-run",
            [
                python,
                "scripts/train_lora.py",
                "--dry-run",
                "--allow-cpu-smoke-test",
                "--max-records",
                "2",
                "--max-steps",
                "1",
                "--num-proc",
                "1",
            ],
            180,
        ),
    ]
    results = [run_step(name, command, timeout) for name, command, timeout in gates]
    ok = all(item["ok"] for item in results)
    output = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "ok": ok,
        "results": results,
    }
    output_path = ROOT / "outputs" / "demo_gates.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"ok": ok, "output": str(output_path)}, ensure_ascii=False))
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
