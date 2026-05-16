import importlib.util
from pathlib import Path

import pytest


def _load_train_lora():
    path = Path(__file__).resolve().parents[1] / "scripts" / "train_lora.py"
    spec = importlib.util.spec_from_file_location("train_lora", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_format_record_uses_chat_template_and_policy():
    train_lora = _load_train_lora()
    formatted = train_lora.format_record(
        {"instruction": "Instrucao", "input": "Entrada", "output": "Saida"}
    )

    assert "<|im_start|>system" in formatted
    assert "Nao diagnostique" in formatted
    assert "Instrucao" in formatted
    assert "Saida" in formatted


def test_format_record_rejects_missing_fields():
    train_lora = _load_train_lora()

    with pytest.raises(ValueError):
        train_lora.format_record({"instruction": "Instrucao", "input": "", "output": "Saida"})


def test_validate_training_environment_allows_cpu_smoke_test():
    train_lora = _load_train_lora()
    evidence = train_lora.validate_training_environment(allow_cpu_smoke_test=True)

    assert "torch_version" in evidence
    assert evidence["allow_cpu_smoke_test"] is True
