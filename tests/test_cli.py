from typer.testing import CliRunner

from medical_assistant.cli import app


def test_check_training_fails_when_adapter_is_missing(monkeypatch, tmp_path):
    monkeypatch.setenv("ADAPTER_PATH", str(tmp_path / "missing-adapter"))
    runner = CliRunner()

    result = runner.invoke(app, ["check-training"])

    assert result.exit_code != 0
    assert "Adapter LoRA nao encontrado" in result.output
