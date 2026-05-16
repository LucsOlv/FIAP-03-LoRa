import pytest

from medical_assistant.config import Settings
from medical_assistant.model import (
    ModelGenerationError,
    build_generation_prompt,
    generate_model_draft,
    parse_model_output,
)


def test_model_generation_is_disabled_by_default(tmp_path):
    settings = Settings(
        enable_model_generation=False,
        adapter_path=tmp_path / "missing-adapter",
        vector_store_path=tmp_path / "vector",
        audit_log_path=tmp_path / "audit.jsonl",
        patient_db_path=tmp_path / "patients.json",
        protocols_path=tmp_path / "protocols",
        train_jsonl_path=tmp_path / "train.jsonl",
        processed_data_path=tmp_path / "processed",
        medquad_raw_path=tmp_path / "medquad",
        pubmedqa_data_path=tmp_path / "pubmedqa",
    )

    assert generate_model_draft(settings, "pergunta", "paciente", "fonte") is None


def test_generation_prompt_contains_safety_policy():
    prompt = build_generation_prompt("Qual protocolo?", "Paciente simulado", "Fonte")

    assert "Nao diagnostique" in prompt
    assert "validacao humana" in prompt
    assert "Paciente simulado" in prompt


def test_model_generation_enabled_requires_adapter(tmp_path):
    settings = Settings(
        enable_model_generation=True,
        adapter_path=tmp_path / "missing-adapter",
        vector_store_path=tmp_path / "vector",
        audit_log_path=tmp_path / "audit.jsonl",
        patient_db_path=tmp_path / "patients.json",
        protocols_path=tmp_path / "protocols",
        train_jsonl_path=tmp_path / "train.jsonl",
        processed_data_path=tmp_path / "processed",
        medquad_raw_path=tmp_path / "medquad",
        pubmedqa_data_path=tmp_path / "pubmedqa",
    )

    with pytest.raises(ModelGenerationError):
        generate_model_draft(settings, "pergunta", "paciente", "fonte")


def test_parse_model_output_removes_chat_suffix():
    output = parse_model_output("Resposta segura.<|im_end|>\n<|im_start|>user\nOutra coisa")

    assert output == "Resposta segura."
