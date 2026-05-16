from medical_assistant.assistant import run_assistant
from medical_assistant.config import Settings
from medical_assistant.schemas import AssistantRequest


def test_assistant_returns_sources_and_audit(tmp_path):
    protocols = tmp_path / "protocols"
    protocols.mkdir()
    (protocols / "teste.md").write_text("# Protocolo\nDor toracica e ECG", encoding="utf-8")
    patients = tmp_path / "patients.json"
    patients.write_text('{"patients": []}', encoding="utf-8")
    settings = Settings(
        protocols_path=protocols,
        patient_db_path=patients,
        audit_log_path=tmp_path / "audit.jsonl",
        adapter_path=tmp_path / "adapter",
        vector_store_path=tmp_path / "vector",
        train_jsonl_path=tmp_path / "train.jsonl",
    )
    response = run_assistant(
        AssistantRequest(question="dor toracica", clinician_id="teste"),
        settings,
    )
    assert response.audit_id
    assert response.sources
    assert response.requires_human_validation is True
    assert settings.audit_log_path.exists()
