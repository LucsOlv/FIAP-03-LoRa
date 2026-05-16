from __future__ import annotations

import json
from pathlib import Path

import typer
from rich import print

from medical_assistant.audit import list_audit_events
from medical_assistant.config import get_settings
from medical_assistant.dataset import prepare_dataset, prepare_training_dataset
from medical_assistant.graph import run_decision_flow
from medical_assistant.schemas import AssistantRequest, ValidationDecision
from medical_assistant.validation import save_validation

app = typer.Typer(help="Assistente medico inteligente FIAP Fase 3.")


@app.command()
def prepare_data(
    output: Path | None = typer.Option(None, help="Caminho do JSONL de fine-tuning."),
    extra_records: Path | None = typer.Option(None, help="JSONL adicional no formato instruction/input/output."),
    source: list[str] = typer.Option(
        ["synthetic"],
        "--source",
        help="Fonte para preparo: synthetic, medquad ou pubmedqa. Pode ser repetida.",
    ),
    max_medquad_records: int | None = typer.Option(None, help="Limite de registros MedQuAD."),
    max_pubmedqa_pqal_records: int | None = typer.Option(None, help="Limite de registros PQA-L."),
    max_pubmedqa_pqaa_records: int | None = typer.Option(None, help="Limite de registros PQA-A."),
    max_pubmedqa_pqau_records: int | None = typer.Option(0, help="Limite de registros PQA-U."),
    seed: int = typer.Option(42, help="Seed do split deterministico."),
    eval_ratio: float = typer.Option(0.1, help="Proporcao para validacao e teste."),
) -> None:
    settings = get_settings()
    selected_sources = {item.lower() for item in source}
    if selected_sources == {"synthetic"}:
        count = prepare_dataset(output or settings.train_jsonl_path, extra_records)
        print(f"[green]Dataset preparado com {count} registros.[/green]")
        return

    output_path = output or settings.train_jsonl_path
    manifest = prepare_training_dataset(
        output_path.parent,
        selected_sources,
        settings.medquad_raw_path,
        settings.pubmedqa_data_path,
        extra_records_path=extra_records,
        max_medquad_records=max_medquad_records,
        max_pubmedqa_pqal_records=max_pubmedqa_pqal_records,
        max_pubmedqa_pqaa_records=max_pubmedqa_pqaa_records,
        max_pubmedqa_pqau_records=max_pubmedqa_pqau_records,
        seed=seed,
        eval_ratio=eval_ratio,
    )
    train_count = manifest["splits"]["train"]
    manifest_path = output_path.parent / "dataset_manifest.json"
    print(f"[green]Dataset preparado com {train_count} registros de treino.[/green]")
    print(f"[green]Manifesto salvo em {manifest_path}.[/green]")


@app.command()
def ask(
    question: str = typer.Argument(..., help="Pergunta clinica do medico."),
    patient_id: str | None = typer.Option(None, help="ID do paciente simulado."),
    clinician_id: str = typer.Option("demo-medico", help="ID do medico solicitante."),
) -> None:
    settings = get_settings()
    response = run_decision_flow(
        AssistantRequest(question=question, patient_id=patient_id, clinician_id=clinician_id),
        settings,
    )
    print(json.dumps(response.model_dump(mode="json"), ensure_ascii=False, indent=2))


@app.command()
def validate(
    audit_id: str,
    decision: str = typer.Argument(..., help="validated ou rejected."),
    reviewer_id: str = typer.Option("auditoria-demo"),
    reason: str | None = None,
) -> None:
    settings = get_settings()
    save_validation(
        ValidationDecision(
            audit_id=audit_id,
            decision=decision,  # type: ignore[arg-type]
            reviewer_id=reviewer_id,
            reason=reason,
        ),
        settings,
    )
    print("[green]Validacao registrada.[/green]")


@app.command("list-audit")
def list_audit(
    event_type: str | None = typer.Option(None, "--type", help="Filtra por tipo: interaction ou validation."),
    audit_id: str | None = typer.Option(None, help="Filtra por audit_id."),
    limit: int = typer.Option(20, help="Quantidade maxima de eventos recentes."),
) -> None:
    settings = get_settings()
    events = list_audit_events(settings.audit_log_path, event_type=event_type, audit_id=audit_id, limit=limit)
    print(json.dumps(events, ensure_ascii=False, indent=2))


@app.command()
def check_training() -> None:
    settings = get_settings()
    if not settings.adapter_path.exists():
        raise typer.Exit(
            "Adapter LoRA nao encontrado. Execute scripts/train_lora.py antes do modo completo."
        )
    expected_files = ["adapter_config.json"]
    missing = [name for name in expected_files if not (settings.adapter_path / name).exists()]
    if missing:
        raise typer.Exit(
            f"Adapter LoRA incompleto em {settings.adapter_path}. "
            f"Arquivos ausentes: {', '.join(missing)}."
        )
    print(f"[green]Adapter encontrado em {settings.adapter_path}.[/green]")


if __name__ == "__main__":
    app()
