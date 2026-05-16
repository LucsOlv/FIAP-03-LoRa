from __future__ import annotations

import gc
from functools import lru_cache

from medical_assistant.config import Settings


SYSTEM_PROMPT = (
    "Voce e um assistente medico educacional para apoio a profissionais de saude. "
    "Nao diagnostique, nao prescreva, nao informe dose e sempre exija validacao humana."
)

PROMPT_TEMPLATE = """<|im_start|>system
{system_prompt}
<|im_end|>
<|im_start|>user
Pergunta clinica:
{question}

Contexto do paciente simulado:
{patient_context}

Trecho de protocolo recuperado:
{source_excerpt}
<|im_end|>
<|im_start|>assistant
"""


class ModelGenerationError(RuntimeError):
    pass


def build_generation_prompt(question: str, patient_context: str, source_excerpt: str) -> str:
    variables = {
        "system_prompt": SYSTEM_PROMPT,
        "question": question,
        "patient_context": patient_context,
        "source_excerpt": source_excerpt,
    }
    try:
        from langchain_core.prompts import PromptTemplate

        return PromptTemplate.from_template(PROMPT_TEMPLATE).format(**variables)
    except Exception:
        return PROMPT_TEMPLATE.format(**variables)


def parse_model_output(text: str) -> str:
    cleaned = text.split("<|im_end|>", 1)[0]
    cleaned = cleaned.replace("<|im_start|>assistant", "")
    return cleaned.strip()


@lru_cache(maxsize=1)
def _load_generator(model_base: str, adapter_path: str):  # type: ignore[no-untyped-def]
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer, pipeline

    tokenizer = AutoTokenizer.from_pretrained(adapter_path)
    model = AutoModelForCausalLM.from_pretrained(model_base, device_map="auto")
    model = PeftModel.from_pretrained(model, adapter_path)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    return pipeline(
        "text-generation",
        model=model,
        tokenizer=tokenizer,
        max_new_tokens=160,
        do_sample=False,
        return_full_text=False,
    )


def is_generator_loaded() -> bool:
    return _load_generator.cache_info().currsize > 0


def preload_generator(settings: Settings) -> None:
    if not settings.adapter_path.exists():
        raise ModelGenerationError(f"Adapter LoRA nao encontrado em {settings.adapter_path}.")
    generator = _load_generator(settings.model_base, str(settings.adapter_path))
    try:
        generator(
            "Apoio clinico:",
            max_new_tokens=1,
            do_sample=False,
            return_full_text=False,
        )
    except Exception as exc:
        raise ModelGenerationError(f"Modelo carregou, mas falhou no aquecimento: {exc}") from exc


def unload_generator() -> None:
    _load_generator.cache_clear()
    gc.collect()
    try:
        import torch

        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except Exception:
        pass


def generate_model_draft(
    settings: Settings,
    question: str,
    patient_context: str,
    source_excerpt: str,
) -> str | None:
    if not settings.enable_model_generation:
        return None
    if not settings.adapter_path.exists():
        raise ModelGenerationError(f"Adapter LoRA nao encontrado em {settings.adapter_path}.")

    try:
        generator = _load_generator(settings.model_base, str(settings.adapter_path))
        prompt = build_generation_prompt(question, patient_context, source_excerpt)
        result = generator(prompt)
    except Exception as exc:
        raise ModelGenerationError(f"Falha na geracao com modelo: {exc}") from exc

    if not result:
        raise ModelGenerationError("Modelo nao retornou resultado.")
    generated = parse_model_output(result[0].get("generated_text", ""))
    if not generated:
        raise ModelGenerationError("Modelo retornou texto vazio.")
    return generated
