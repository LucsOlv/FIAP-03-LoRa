from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[2]


def load_project_env() -> None:
    env_path = ROOT_DIR / ".env"
    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if not key:
            continue
        if value.startswith(("'", '"')) and value.endswith(("'", '"')) and len(value) >= 2:
            value = value[1:-1]
        os.environ.setdefault(key, value)


@dataclass(frozen=True)
class Settings:
    model_base: str = field(
        default_factory=lambda: os.getenv("MODEL_BASE", "Qwen/Qwen2.5-0.5B-Instruct")
    )
    embedding_model: str = field(
        default_factory=lambda: os.getenv(
            "EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
        )
    )
    enable_model_generation: bool = field(
        default_factory=lambda: os.getenv("ENABLE_MODEL_GENERATION", "0").lower()
        in {"1", "true", "yes"}
    )
    adapter_path: Path = field(
        default_factory=lambda: ROOT_DIR / os.getenv("ADAPTER_PATH", "models/adapters/medical-lora")
    )
    vector_store_path: Path = field(
        default_factory=lambda: ROOT_DIR / os.getenv("VECTOR_STORE_PATH", "outputs/vector_store")
    )
    audit_log_path: Path = field(
        default_factory=lambda: ROOT_DIR
        / os.getenv("AUDIT_LOG_PATH", "outputs/audit/interactions.jsonl")
    )
    patient_db_path: Path = field(
        default_factory=lambda: ROOT_DIR / os.getenv("PATIENT_DB_PATH", "data/structured/patients.json")
    )
    protocols_path: Path = field(
        default_factory=lambda: ROOT_DIR / os.getenv("PROTOCOLS_PATH", "data/protocols")
    )
    train_jsonl_path: Path = field(
        default_factory=lambda: ROOT_DIR
        / os.getenv("TRAIN_JSONL_PATH", "data/processed/fine_tuning.jsonl")
    )
    processed_data_path: Path = field(
        default_factory=lambda: ROOT_DIR / os.getenv("PROCESSED_DATA_PATH", "data/processed")
    )
    medquad_raw_path: Path = field(
        default_factory=lambda: ROOT_DIR
        / os.getenv("MEDQUAD_RAW_PATH", "data/raw/medquad/MedQuAD-master")
    )
    pubmedqa_data_path: Path = field(
        default_factory=lambda: ROOT_DIR
        / os.getenv("PUBMEDQA_DATA_PATH", "data/raw/pubmedqa/pubmedqa-master/data")
    )


def get_settings() -> Settings:
    load_project_env()
    return Settings()
