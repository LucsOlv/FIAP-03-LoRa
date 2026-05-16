from medical_assistant.config import Settings
from medical_assistant.graph import run_decision_flow
from medical_assistant.schemas import AssistantRequest


def _settings(tmp_path):
    protocols = tmp_path / "protocols"
    protocols.mkdir()
    (protocols / "dor_toracica.md").write_text(
        "# Dor toracica\nAvaliar ECG e sinais de gravidade.", encoding="utf-8"
    )
    patients = tmp_path / "patients.json"
    patients.write_text(
        '{"patients": [{"id": "PAC-1", "name": "Paciente", "age": 50, '
        '"conditions": ["hipertensao"], "allergies": [], '
        '"pending_exams": ["ECG"], "recent_notes": ["dor toracica"]}]}',
        encoding="utf-8",
    )
    return Settings(
        protocols_path=protocols,
        patient_db_path=patients,
        audit_log_path=tmp_path / "audit.jsonl",
        adapter_path=tmp_path / "adapter",
        enable_model_generation=False,
        vector_store_path=tmp_path / "vector",
        train_jsonl_path=tmp_path / "train.jsonl",
        processed_data_path=tmp_path / "processed",
        medquad_raw_path=tmp_path / "medquad",
        pubmedqa_data_path=tmp_path / "pubmedqa",
    )


def test_graph_records_expanded_steps_and_urgent_branch(tmp_path):
    settings = _settings(tmp_path)
    response = run_decision_flow(
        AssistantRequest(
            question="Paciente com dor toracica. Qual protocolo consultar?",
            patient_id="PAC-1",
            clinician_id="teste",
        ),
        settings,
    )

    assert response.status == "urgent_alert"
    assert response.graph_steps == [
        "intake",
        "load_patient",
        "retrieve_protocols",
        "generate_draft",
        "safety_gate",
        "urgent_alert",
        "audit_interaction",
        "finish",
    ]
    assert response.raw_response
    assert response.response == response.answer
    assert settings.audit_log_path.exists()


def test_graph_empty_question_fails_conservatively(tmp_path):
    settings = _settings(tmp_path)
    response = run_decision_flow(AssistantRequest(question=" ", clinician_id="teste"), settings)

    assert response.status == "blocked"
    assert "recoverable_flow_error" in response.safety_flags
    assert response.graph_steps == ["intake", "error", "audit_interaction", "finish"]


def test_graph_does_not_fallback_when_model_generation_is_enabled(tmp_path):
    settings = _settings(tmp_path)
    settings = Settings(
        protocols_path=settings.protocols_path,
        patient_db_path=settings.patient_db_path,
        audit_log_path=settings.audit_log_path,
        adapter_path=tmp_path / "missing-adapter",
        enable_model_generation=True,
        vector_store_path=settings.vector_store_path,
        train_jsonl_path=settings.train_jsonl_path,
        processed_data_path=settings.processed_data_path,
        medquad_raw_path=settings.medquad_raw_path,
        pubmedqa_data_path=settings.pubmedqa_data_path,
    )

    response = run_decision_flow(
        AssistantRequest(
            question="Paciente com dor toracica. Qual protocolo consultar?",
            patient_id="PAC-1",
            clinician_id="teste",
        ),
        settings,
    )

    assert response.status == "blocked"
    assert response.graph_steps == [
        "intake",
        "load_patient",
        "retrieve_protocols",
        "generate_draft",
        "model_generation",
        "model_generation_error",
        "error",
        "audit_interaction",
        "finish",
    ]
