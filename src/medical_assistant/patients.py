from __future__ import annotations

import json
from pathlib import Path

from medical_assistant.schemas import Patient


def load_patients(path: Path) -> dict[str, Patient]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return {item["id"]: Patient(**item) for item in data["patients"]}


def get_patient(path: Path, patient_id: str | None) -> Patient | None:
    if not patient_id:
        return None
    return load_patients(path).get(patient_id)
