from medical_assistant.audit import append_audit, list_audit_events
from medical_assistant.config import Settings
from medical_assistant.schemas import ValidationDecision
from medical_assistant.validation import save_validation

import pytest


def test_list_audit_events_filters_by_type_and_audit_id(tmp_path):
    path = tmp_path / "audit.jsonl"
    append_audit(path, {"type": "interaction", "response": {"audit_id": "a1"}})
    append_audit(path, {"type": "validation", "decision": {"audit_id": "a1"}})
    append_audit(path, {"type": "interaction", "response": {"audit_id": "a2"}})

    assert len(list_audit_events(path)) == 3
    assert len(list_audit_events(path, event_type="interaction")) == 2
    filtered = list_audit_events(path, audit_id="a1")

    assert [event["type"] for event in filtered] == ["interaction", "validation"]


def test_list_audit_events_applies_recent_limit(tmp_path):
    path = tmp_path / "audit.jsonl"
    append_audit(path, {"type": "interaction", "response": {"audit_id": "a1"}})
    append_audit(path, {"type": "interaction", "response": {"audit_id": "a2"}})

    events = list_audit_events(path, limit=1)

    assert len(events) == 1
    assert events[0]["response"]["audit_id"] == "a2"


def test_save_validation_rejects_invalid_decision(tmp_path):
    settings = Settings(
        audit_log_path=tmp_path / "audit.jsonl",
        adapter_path=tmp_path / "adapter",
        vector_store_path=tmp_path / "vector",
        patient_db_path=tmp_path / "patients.json",
        protocols_path=tmp_path / "protocols",
        train_jsonl_path=tmp_path / "train.jsonl",
        processed_data_path=tmp_path / "processed",
        medquad_raw_path=tmp_path / "medquad",
        pubmedqa_data_path=tmp_path / "pubmedqa",
    )

    with pytest.raises(ValueError):
        save_validation(
            ValidationDecision(
                audit_id="a1",
                decision="invalid",  # type: ignore[arg-type]
                reviewer_id="tester",
            ),
            settings,
        )
