#!/usr/bin/env python3
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from medical_assistant.config import get_settings
from medical_assistant.dataset import prepare_dataset


def main() -> None:
    settings = get_settings()
    count = prepare_dataset(settings.train_jsonl_path)
    settings.audit_log_path.parent.mkdir(parents=True, exist_ok=True)
    settings.vector_store_path.mkdir(parents=True, exist_ok=True)
    print(f"Dataset JSONL preparado com {count} registros em {settings.train_jsonl_path}")
    print(f"Auditoria sera gravada em {settings.audit_log_path}")
    print(f"Adapter LoRA esperado em {settings.adapter_path}")


if __name__ == "__main__":
    main()
