from __future__ import annotations

from medical_assistant.audit import append_audit
from medical_assistant.config import Settings
from medical_assistant.schemas import ValidationDecision


def save_validation(decision: ValidationDecision, settings: Settings) -> None:
    if decision.decision not in {"validated", "rejected"}:
        raise ValueError("Decisao invalida. Use 'validated' ou 'rejected'.")
    append_audit(settings.audit_log_path, {"type": "validation", "decision": decision})
