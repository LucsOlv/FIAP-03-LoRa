#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
from typing import Any

# -----------------------------------------------------------------------------
# Defaults para ROCm/AMD
# -----------------------------------------------------------------------------
# Mantem o treino usando apenas o primeiro device visivel, evitando que o ROCm/PyTorch
# tente usar iGPU/agents estranhos como o Ryzen 7600X exposto no torch.
# Pode sobrescrever com --device-index ou export HIP_VISIBLE_DEVICES antes de rodar.
os.environ.setdefault("HIP_VISIBLE_DEVICES", "0")

# Nao deixe AMD_SERIALIZE_KERNEL=3 ligado por padrao: isso e para debug e deixa lento.
# Se precisar debugar HIP, rode com --debug-hip.

from medical_assistant.config import get_settings

SYSTEM_MESSAGE = (
    "Voce e um assistente medico para apoio a profissionais de saude. "
    "Sempre exija validacao humana. Nao diagnostique, nao prescreva e nao informe dose."
)


def load_project_dotenv() -> dict[str, str]:
    """Carrega variáveis simples de um arquivo .env sem depender de python-dotenv.

    Prioridade:
    - variáveis já existentes no ambiente NÃO são sobrescritas
    - procura .env no diretório atual e nos pais
    - suporta linhas KEY=VALUE, aspas simples/duplas e comentários
    """
    loaded: dict[str, str] = {}

    candidates = [Path.cwd(), *Path.cwd().parents]
    env_path = next((base / ".env" for base in candidates if (base / ".env").exists()), None)

    if env_path is None:
        return loaded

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

        loaded[key] = value
        os.environ.setdefault(key, value)

    return loaded


def resolve_project_path(value: str | None, fallback: Path) -> Path:
    """Resolve paths relativos ao diretório atual do projeto."""
    if not value:
        return fallback

    path = Path(value).expanduser()
    if path.is_absolute():
        return path

    return (Path.cwd() / path).resolve()


def format_record(example: dict[str, Any]) -> str:
    required = ("instruction", "input", "output")
    missing = [key for key in required if not example.get(key)]
    if missing:
        raise ValueError(f"Registro de treino invalido, campos ausentes: {', '.join(missing)}")

    instruction = str(example["instruction"]).strip()
    input_text = str(example["input"]).strip()
    output = str(example["output"]).strip()

    return (
        "<|im_start|>system\n"
        f"{SYSTEM_MESSAGE}\n"
        "<|im_end|>\n"
        f"<|im_start|>user\n{instruction}\n{input_text}\n<|im_end|>\n"
        f"<|im_start|>assistant\n{output}\n<|im_end|>"
    )


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def configure_runtime(args: argparse.Namespace) -> None:
    if args.device_index is not None:
        os.environ["HIP_VISIBLE_DEVICES"] = str(args.device_index)

    if args.debug_hip:
        os.environ["AMD_SERIALIZE_KERNEL"] = "3"
    else:
        # Evita carregar debug por acidente se o usuario rodou no terminal antes.
        os.environ.pop("AMD_SERIALIZE_KERNEL", None)

    if args.hsa_override_gfx_version:
        os.environ["HSA_OVERRIDE_GFX_VERSION"] = args.hsa_override_gfx_version


def validate_training_environment(allow_cpu_smoke_test: bool = False) -> dict[str, Any]:
    try:
        import torch
    except Exception as exc:
        raise SystemExit(f"PyTorch nao esta disponivel no ambiente de treino: {exc}") from exc

    cuda_available = torch.cuda.is_available()
    cuda_device_count = torch.cuda.device_count()

    evidence = {
        "torch_version": torch.__version__,
        "cuda_available": cuda_available,
        "cuda_device_count": cuda_device_count,
        "hip_version": getattr(torch.version, "hip", None),
        "cuda_version": getattr(torch.version, "cuda", None),
        "env": {
            "HIP_VISIBLE_DEVICES": os.environ.get("HIP_VISIBLE_DEVICES"),
            "HSA_OVERRIDE_GFX_VERSION": os.environ.get("HSA_OVERRIDE_GFX_VERSION"),
            "AMD_SERIALIZE_KERNEL": os.environ.get("AMD_SERIALIZE_KERNEL"),
        },
        "devices": [
            {
                "index": index,
                "name": torch.cuda.get_device_name(index),
                "memory_total": torch.cuda.get_device_properties(index).total_memory,
            }
            for index in range(cuda_device_count)
        ],
        "allow_cpu_smoke_test": allow_cpu_smoke_test,
    }

    if not cuda_available and not allow_cpu_smoke_test:
        raise SystemExit(
            "GPU ROCm/CUDA nao disponivel para treino final. "
            "Execute scripts/capture_training_env.py para evidencias e corrija o acesso a GPU. "
            "Para validar apenas um smoke test em CPU, use --allow-cpu-smoke-test."
        )

    return evidence


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Treina adapter LoRA para o assistente medico.")

    parser.add_argument(
        "--train-jsonl",
        default=None,
        help=(
            "Arquivo JSONL de treino. Prioridade: --train-jsonl > "
            "MEDICAL_TRAIN_JSONL > TRAIN_JSONL_PATH > settings.train_jsonl_path."
        ),
    )
    parser.add_argument(
        "--max-records",
        type=int,
        default=None,
        help="Limita registros para smoke test ou treino parcial.",
    )
    parser.add_argument("--max-steps", type=int, default=-1, help="Limita passos de treino.")
    parser.add_argument(
        "--allow-cpu-smoke-test",
        action="store_true",
        help="Permite execucao sem GPU apenas para smoke test.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Valida dataset/ambiente e imprime configuracao sem carregar modelo.",
    )
    parser.add_argument(
        "--output-dir", default="outputs/training", help="Diretorio de checkpoints."
    )
    parser.add_argument(
        "--metrics-output",
        default="outputs/training_metrics.json",
        help="Arquivo JSON com logs/metricas do treino.",
    )

    # ROCm/device
    parser.add_argument(
        "--device-index",
        default="0",
        help="Device ROCm/CUDA a usar. Default: 0. O script seta HIP_VISIBLE_DEVICES automaticamente.",
    )
    parser.add_argument(
        "--debug-hip",
        action="store_true",
        help="Liga AMD_SERIALIZE_KERNEL=3 para debug. Nao use no treino real porque fica mais lento.",
    )
    parser.add_argument(
        "--hsa-override-gfx-version",
        default=None,
        help="Opcional: seta HSA_OVERRIDE_GFX_VERSION, ex: 10.3.0.",
    )

    # Performance
    parser.add_argument(
        "--max-seq-length", type=int, default=512, help="Tamanho maximo de sequencia."
    )
    parser.add_argument("--batch-size", type=int, default=2, help="per_device_train_batch_size.")
    parser.add_argument(
        "--grad-accum-steps", type=int, default=2, help="gradient_accumulation_steps."
    )
    parser.add_argument("--num-proc", type=int, default=4, help="Processos para formatar dataset.")
    parser.add_argument("--dataloader-workers", type=int, default=2, help="Workers do DataLoader.")
    parser.add_argument("--logging-steps", type=int, default=10, help="Intervalo de logs.")
    parser.add_argument(
        "--save-strategy",
        default="epoch",
        choices=["no", "steps", "epoch"],
        help="Estrategia de save.",
    )
    parser.add_argument(
        "--save-steps", type=int, default=500, help="Save a cada N steps se save_strategy=steps."
    )
    parser.add_argument("--learning-rate", type=float, default=2e-4, help="Learning rate.")
    parser.add_argument("--num-train-epochs", type=float, default=1.0, help="Numero de epocas.")

    # dtype
    dtype_group = parser.add_mutually_exclusive_group()
    dtype_group.add_argument(
        "--fp16", dest="fp16", action="store_true", default=True, help="Usa float16. Default."
    )
    dtype_group.add_argument("--bf16", action="store_true", help="Usa bfloat16.")
    dtype_group.add_argument("--fp32", action="store_true", help="Nao usa fp16/bf16.")

    parser.add_argument(
        "--no-gradient-checkpointing",
        action="store_true",
        help="Desliga gradient checkpointing. Pode ser mais rapido, mas usa mais VRAM.",
    )

    return parser.parse_args()


def build_training_args(
    *,
    args: argparse.Namespace,
    sft_config_cls: Any | None,
    training_arguments_cls: Any,
) -> Any:
    common = {
        "output_dir": args.output_dir,
        "per_device_train_batch_size": args.batch_size,
        "gradient_accumulation_steps": args.grad_accum_steps,
        "num_train_epochs": args.num_train_epochs,
        "learning_rate": args.learning_rate,
        "logging_steps": args.logging_steps,
        "save_strategy": args.save_strategy,
        "max_steps": args.max_steps,
        "report_to": [],
        "fp16": bool(args.fp16 and not args.fp32 and not args.bf16),
        "bf16": bool(args.bf16 and not args.fp32),
        "gradient_checkpointing": not args.no_gradient_checkpointing,
        "dataloader_num_workers": args.dataloader_workers,
    }

    if args.save_strategy == "steps":
        common["save_steps"] = args.save_steps

    if sft_config_cls is not None:
        sft_common = {
            **common,
            "packing": False,
            "dataset_text_field": "text",
        }
        # TRL mudou o nome entre max_seq_length e max_length em algumas versoes.
        try:
            return sft_config_cls(**sft_common, max_length=args.max_seq_length)
        except TypeError:
            return sft_config_cls(**sft_common, max_seq_length=args.max_seq_length)

    return training_arguments_cls(**common)


def main() -> None:
    args = parse_args()
    configure_runtime(args)

    settings = get_settings()
    loaded_env = load_project_dotenv()
    train_jsonl_source = (
        args.train_jsonl
        or os.environ.get("TRAIN_JSONL_PATH")
        or os.environ.get("MEDICAL_TRAIN_JSONL")
    )
    train_jsonl_path = resolve_project_path(train_jsonl_source, settings.train_jsonl_path)

    if not train_jsonl_path.exists():
        raise SystemExit(
            f"Dataset nao encontrado: {train_jsonl_path}. "
            "Gere o dataset combinado antes de treinar."
        )

    environment = validate_training_environment(args.allow_cpu_smoke_test)

    try:
        import torch
        from datasets import load_dataset
        from peft import LoraConfig
        from transformers import AutoModelForCausalLM, AutoTokenizer, TrainingArguments

        try:
            from trl import SFTConfig, SFTTrainer
        except ImportError:
            from trl import SFTTrainer

            SFTConfig = None
    except Exception as exc:
        raise SystemExit(
            "Dependencias de treino ausentes. Instale requirements.txt em um ambiente com pip/GPU. "
            f"Erro original: {exc}"
        ) from exc

    dataset = load_dataset("json", data_files=str(train_jsonl_path), split="train")
    if args.max_records is not None:
        dataset = dataset.select(range(min(args.max_records, len(dataset))))

    sample = format_record(dataset[0])
    dataset_sha256 = sha256_file(train_jsonl_path)

    # Pre-formatacao: evita o SFTTrainer chamar formatting_func repetidamente.
    map_num_proc = args.num_proc if args.num_proc and args.num_proc > 1 else None
    dataset = dataset.map(
        lambda example: {"text": format_record(example)},
        remove_columns=dataset.column_names,
        num_proc=map_num_proc,
        desc="Formatando registros para SFT",
    )

    effective_batch_size = args.batch_size * args.grad_accum_steps
    estimated_steps_per_epoch = (len(dataset) + effective_batch_size - 1) // effective_batch_size

    config = {
        "model_base": settings.model_base,
        "adapter_path": str(settings.adapter_path),
        "train_jsonl_path": str(train_jsonl_path),
        "dotenv_loaded": bool(loaded_env),
        "train_jsonl_source": train_jsonl_source or "settings.train_jsonl_path",
        "dataset_sha256": dataset_sha256,
        "dataset_records": len(dataset),
        "output_dir": args.output_dir,
        "metrics_output": args.metrics_output,
        "max_steps": args.max_steps,
        "estimated_steps_per_epoch": estimated_steps_per_epoch,
        "environment": environment,
        "sample_preview": sample[:1000],
        "lora": {
            "r": 8,
            "lora_alpha": 16,
            "lora_dropout": 0.05,
            "target_modules": ["q_proj", "v_proj"],
        },
        "training": {
            "per_device_train_batch_size": args.batch_size,
            "gradient_accumulation_steps": args.grad_accum_steps,
            "effective_batch_size": effective_batch_size,
            "num_train_epochs": args.num_train_epochs,
            "learning_rate": args.learning_rate,
            "max_seq_length": args.max_seq_length,
            "fp16": bool(args.fp16 and not args.fp32 and not args.bf16),
            "bf16": bool(args.bf16 and not args.fp32),
            "gradient_checkpointing": not args.no_gradient_checkpointing,
        },
    }

    Path(args.output_dir).mkdir(parents=True, exist_ok=True)
    Path(args.output_dir, "training_config.json").write_text(
        json.dumps(config, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    if args.dry_run:
        print(json.dumps(config, ensure_ascii=False, indent=2))
        return

    tokenizer = AutoTokenizer.from_pretrained(settings.model_base, use_fast=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "right"

    if args.fp32:
        torch_dtype = torch.float32
    elif args.bf16:
        torch_dtype = torch.bfloat16
    else:
        torch_dtype = torch.float16

    model_kwargs: dict[str, Any] = {
        "torch_dtype": torch_dtype,
    }

    if environment["cuda_available"]:
        # Como HIP_VISIBLE_DEVICES ja deixa so o device escolhido visivel,
        # cuda:0 passa a ser a GPU selecionada.
        model_kwargs["device_map"] = {"": 0}
    else:
        model_kwargs["device_map"] = None

    model = AutoModelForCausalLM.from_pretrained(settings.model_base, **model_kwargs)
    model.config.use_cache = False

    lora = LoraConfig(
        r=8,
        lora_alpha=16,
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM",
        target_modules=["q_proj", "v_proj"],
    )

    training_args = build_training_args(
        args=args,
        sft_config_cls=SFTConfig,
        training_arguments_cls=TrainingArguments,
    )

    trainer_kwargs = {
        "model": model,
        "processing_class": tokenizer,
        "train_dataset": dataset,
        "peft_config": lora,
        "args": training_args,
    }

    try:
        trainer = SFTTrainer(**trainer_kwargs)
    except TypeError as exc:
        # Compatibilidade com TRL antigo, que ainda esperava tokenizer=.
        if "processing_class" not in str(exc):
            raise
        trainer_kwargs["tokenizer"] = trainer_kwargs.pop("processing_class")
        trainer = SFTTrainer(**trainer_kwargs)

    trainer.train()

    settings.adapter_path.mkdir(parents=True, exist_ok=True)
    trainer.model.save_pretrained(settings.adapter_path)
    tokenizer.save_pretrained(settings.adapter_path)

    metrics_path = Path(args.metrics_output)
    metrics_path.parent.mkdir(parents=True, exist_ok=True)
    metrics_payload = {
        "config": config,
        "log_history": trainer.state.log_history,
    }
    metrics_path.write_text(
        json.dumps(metrics_payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print(f"Adapter LoRA salvo em {settings.adapter_path}")
    print(f"Metricas salvas em {metrics_path}")


if __name__ == "__main__":
    main()
