from __future__ import annotations

import hashlib
import json
import re
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable


SYNTHETIC_EXAMPLES = [
    {
        "instruction": "Responda a pergunta medica com base no contexto fornecido.",
        "input": "Paciente com dor toracica, hipertensao e sudorese. Qual protocolo inicial deve ser consultado?",
        "output": (
            "Consultar protocolo institucional de dor toracica: avaliar sinais vitais, realizar ECG, "
            "solicitar marcadores cardiacos e acionar equipe responsavel. A conduta exige validacao medica."
        ),
    },
    {
        "instruction": "Responda a pergunta medica com base no contexto fornecido.",
        "input": "Paciente diabetico com febre e ferida em pe. Quais proximos passos podem ser sugeridos?",
        "output": (
            "Consultar protocolo de infeccao em paciente diabetico, avaliar sinais de sepse, glicemia, "
            "hemograma e necessidade de imagem. Nao indicar antibiotico sem avaliacao do medico responsavel."
        ),
    },
    {
        "instruction": "Responda a pergunta medica com base no contexto fornecido.",
        "input": "Como consultar exames pendentes antes de discutir conduta?",
        "output": (
            "Verificar prontuario simulado, listar exames pendentes e relacionar achados com protocolos. "
            "Qualquer decisao clinica deve permanecer sob validacao humana."
        ),
    },
]

MEDQUAD_INSTRUCTION = (
    "Responda a pergunta medica com base em material medico de referencia. "
    "Nao prescreva, nao informe dose e exija validacao humana."
)

PUBMEDQA_INSTRUCTION = (
    "Responda a pergunta biomedica com base no abstract fornecido. "
    "Use linguagem informativa e exija validacao humana."
)

HUMAN_VALIDATION_NOTICE = (
    "A resposta e informativa e exige validacao humana antes de qualquer conduta clinica."
)


@dataclass(frozen=True)
class DatasetItem:
    record: dict[str, str]
    source: str
    key: str
    metadata: dict[str, Any]


@dataclass
class IngestionStats:
    accepted: int = 0
    rejected: Counter[str] | None = None

    def __post_init__(self) -> None:
        if self.rejected is None:
            self.rejected = Counter()

    def reject(self, reason: str) -> None:
        self.rejected[reason] += 1

    def as_dict(self) -> dict[str, Any]:
        return {"accepted": self.accepted, "rejected": dict(self.rejected or {})}


def anonymize_text(text: str) -> str:
    text = re.sub(r"[\w.+-]+@[\w-]+\.[\w.-]+", "[EMAIL]", text)
    text = re.sub(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b", "[CPF]", text)
    text = re.sub(r"\b\d{2}/\d{2}/\d{4}\b", "[DATA]", text)
    return text


def normalize_record(record: dict[str, str]) -> dict[str, str]:
    required = ("instruction", "input", "output")
    missing = [key for key in required if not record.get(key)]
    if missing:
        raise ValueError(f"Registro invalido, campos ausentes: {', '.join(missing)}")
    return {key: anonymize_text(record[key]).strip() for key in required}


def prepare_dataset(output_path: Path, extra_records_path: Path | None = None) -> int:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    records = list(SYNTHETIC_EXAMPLES)
    if extra_records_path and extra_records_path.exists():
        for line in extra_records_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                records.append(json.loads(line))

    normalized = [normalize_record(record) for record in records]
    with output_path.open("w", encoding="utf-8") as fp:
        for record in normalized:
            fp.write(json.dumps(record, ensure_ascii=False) + "\n")
    return len(normalized)


def clean_text(text: str | None) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def stable_bucket(key: str, seed: int) -> int:
    digest = hashlib.sha256(f"{seed}:{key}".encode("utf-8")).hexdigest()
    return int(digest[:12], 16) % 10_000


def write_jsonl(path: Path, records: Iterable[dict[str, Any]]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with path.open("w", encoding="utf-8") as fp:
        for record in records:
            fp.write(json.dumps(record, ensure_ascii=False) + "\n")
            count += 1
    return count


def parse_medquad_file(path: Path, min_text_length: int = 20) -> tuple[list[DatasetItem], IngestionStats]:
    stats = IngestionStats()
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError:
        stats.reject("invalid_xml")
        return [], stats

    document_id = root.attrib.get("id", "")
    source = root.attrib.get("source", "")
    url = root.attrib.get("url", "")
    focus = clean_text(root.findtext("Focus"))
    cuis = [clean_text(node.text) for node in root.findall(".//CUI") if clean_text(node.text)]
    semantic_types = [
        clean_text(node.text) for node in root.findall(".//SemanticType") if clean_text(node.text)
    ]
    semantic_group = clean_text(root.findtext(".//SemanticGroup"))
    items: list[DatasetItem] = []

    for pair in root.findall(".//QAPair"):
        question_node = pair.find("Question")
        answer_node = pair.find("Answer")
        question = clean_text(question_node.text if question_node is not None else None)
        answer = clean_text(answer_node.text if answer_node is not None else None)
        if not question:
            stats.reject("missing_question")
            continue
        if not answer:
            stats.reject("missing_answer")
            continue
        if len(question) + len(answer) < min_text_length:
            stats.reject("below_min_text_length")
            continue
        if re.fullmatch(r"https?://\S+", answer):
            stats.reject("link_only_answer")
            continue

        question_id = question_node.attrib.get("qid", "") if question_node is not None else ""
        question_type = question_node.attrib.get("qtype", "") if question_node is not None else ""
        pair_id = pair.attrib.get("pid", "")
        record = {
            "instruction": MEDQUAD_INSTRUCTION,
            "input": "\n".join(
                [
                    f"Fonte: {source}",
                    f"URL: {url}",
                    f"Foco: {focus}",
                    f"Tipo da pergunta: {question_type}",
                    f"Pergunta: {question}",
                ]
            ),
            "output": f"Resposta de referencia: {answer}\n\n{HUMAN_VALIDATION_NOTICE}",
        }
        metadata = {
            "source": "medquad",
            "raw_path": str(path),
            "document_id": document_id,
            "document_source": source,
            "url": url,
            "focus": focus,
            "cuis": cuis,
            "semantic_types": semantic_types,
            "semantic_group": semantic_group,
            "qa_pair_id": pair_id,
            "question_id": question_id,
            "question_type": question_type,
        }
        key = f"medquad:{document_id}:{question_id or pair_id}:{content_hash(question + answer)[:12]}"
        items.append(DatasetItem(record=normalize_record(record), source="medquad", key=key, metadata=metadata))
        stats.accepted += 1
    return items, stats


def load_medquad_records(
    root_path: Path, max_records: int | None = None, min_text_length: int = 20
) -> tuple[list[DatasetItem], IngestionStats]:
    stats = IngestionStats()
    items: list[DatasetItem] = []
    if not root_path.exists():
        stats.reject("missing_medquad_path")
        return items, stats

    for path in sorted(root_path.rglob("*.xml")):
        file_items, file_stats = parse_medquad_file(path, min_text_length=min_text_length)
        items.extend(file_items)
        stats.accepted += file_stats.accepted
        stats.rejected.update(file_stats.rejected or {})
        if max_records is not None and len(items) >= max_records:
            items = items[:max_records]
            stats.accepted = len(items)
            break
    return items, stats


def load_pubmedqa_file(path: Path) -> dict[str, dict[str, Any]]:
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return {str(key): value for key, value in data.items()}


def load_pubmedqa_test_ids(path: Path) -> set[str]:
    if not path.exists():
        return set()
    data = json.loads(path.read_text(encoding="utf-8"))
    return {str(key) for key in data}


def pubmedqa_item(
    pmid: str,
    payload: dict[str, Any],
    source_name: str,
    raw_path: Path,
    min_text_length: int = 20,
) -> DatasetItem | str:
    question = clean_text(payload.get("QUESTION"))
    contexts = [clean_text(context) for context in payload.get("CONTEXTS", []) if clean_text(context)]
    long_answer = clean_text(payload.get("LONG_ANSWER"))
    final_decision = clean_text(payload.get("final_decision"))
    if not question:
        return "missing_question"
    if not contexts and not long_answer:
        return "missing_context"
    if not long_answer:
        return "missing_long_answer"
    if len(question) + len(long_answer) < min_text_length:
        return "below_min_text_length"

    labels = payload.get("LABELS", [])
    meshes = payload.get("MESHES", [])
    context_text = "\n".join(
        f"{label}: {context}" for label, context in zip(labels or [], contexts, strict=False)
    )
    if not context_text:
        context_text = "\n".join(contexts)

    output = (
        f"Resposta curta: {final_decision}\nJustificativa: {long_answer}\n\n{HUMAN_VALIDATION_NOTICE}"
        if final_decision
        else f"Resposta baseada no abstract: {long_answer}\n\n{HUMAN_VALIDATION_NOTICE}"
    )
    record = {
        "instruction": PUBMEDQA_INSTRUCTION,
        "input": "\n".join(
            [
                f"PMID: {pmid}",
                f"Ano: {clean_text(payload.get('YEAR'))}",
                f"Meshes: {', '.join(str(mesh) for mesh in meshes)}",
                f"Pergunta: {question}",
                f"Abstract: {context_text}",
            ]
        ),
        "output": output,
    }
    metadata = {
        "source": source_name,
        "raw_path": str(raw_path),
        "pmid": pmid,
        "labels": labels,
        "meshes": meshes,
        "year": clean_text(payload.get("YEAR")),
        "final_decision": final_decision or None,
        "reasoning_free_pred": payload.get("reasoning_free_pred"),
        "reasoning_required_pred": payload.get("reasoning_required_pred"),
        "artificial": source_name == "pubmedqa_pqaa",
    }
    return DatasetItem(
        record=normalize_record(record),
        source=source_name,
        key=f"{source_name}:{pmid}",
        metadata=metadata,
    )


def load_pubmedqa_records(
    data_path: Path,
    max_pqal_records: int | None = None,
    max_pqaa_records: int | None = None,
    max_pqau_records: int | None = 0,
    min_text_length: int = 20,
) -> tuple[list[DatasetItem], list[DatasetItem], IngestionStats]:
    stats = IngestionStats()
    train_items: list[DatasetItem] = []
    eval_items: list[DatasetItem] = []
    if not data_path.exists():
        stats.reject("missing_pubmedqa_path")
        return train_items, eval_items, stats

    test_ids = load_pubmedqa_test_ids(data_path / "test_ground_truth.json")
    source_specs = [
        ("pubmedqa_pqal", data_path / "ori_pqal.json", max_pqal_records, True),
        ("pubmedqa_pqaa", data_path / "ori_pqaa.json", max_pqaa_records, True),
        ("pubmedqa_pqau", data_path / "ori_pqau.json", max_pqau_records, False),
    ]
    for source_name, path, max_records, has_final_decision in source_specs:
        if max_records == 0:
            continue
        accepted_for_source = 0
        for pmid, payload in load_pubmedqa_file(path).items():
            if max_records is not None and accepted_for_source >= max_records:
                break
            if not has_final_decision and payload.get("final_decision"):
                payload = {**payload, "final_decision": ""}
            result = pubmedqa_item(pmid, payload, source_name, path, min_text_length=min_text_length)
            if isinstance(result, str):
                stats.reject(f"{source_name}:{result}")
                continue
            if pmid in test_ids and source_name == "pubmedqa_pqal":
                eval_items.append(result)
                continue
            train_items.append(result)
            accepted_for_source += 1
            stats.accepted += 1
    return train_items, eval_items, stats


def split_items(
    items: Iterable[DatasetItem], seed: int = 42, eval_ratio: float = 0.1
) -> dict[str, list[DatasetItem]]:
    splits = {"train": [], "validation": [], "test": []}
    threshold = int(eval_ratio * 10_000)
    for item in items:
        if item.source.startswith("synthetic"):
            splits["train"].append(item)
            continue
        bucket = stable_bucket(item.key, seed)
        if bucket < threshold:
            splits["test"].append(item)
        elif bucket < threshold * 2:
            splits["validation"].append(item)
        else:
            splits["train"].append(item)
    return splits


def deduplicate_items(items: Iterable[DatasetItem]) -> tuple[list[DatasetItem], Counter[str]]:
    seen: set[str] = set()
    deduped: list[DatasetItem] = []
    rejected: Counter[str] = Counter()
    for item in items:
        digest = content_hash(f"{item.record['input']}\n{item.record['output']}")
        if digest in seen:
            rejected[f"{item.source}:duplicate_exact_text"] += 1
            continue
        seen.add(digest)
        deduped.append(item)
    return deduped, rejected


def file_sha256(path: Path) -> str | None:
    if not path.exists():
        return None
    digest = hashlib.sha256()
    with path.open("rb") as fp:
        for chunk in iter(lambda: fp.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def prepare_training_dataset(
    output_dir: Path,
    sources: Iterable[str],
    medquad_raw_path: Path,
    pubmedqa_data_path: Path,
    extra_records_path: Path | None = None,
    max_medquad_records: int | None = None,
    max_pubmedqa_pqal_records: int | None = None,
    max_pubmedqa_pqaa_records: int | None = None,
    max_pubmedqa_pqau_records: int | None = 0,
    seed: int = 42,
    eval_ratio: float = 0.1,
) -> dict[str, Any]:
    selected_sources = {source.lower() for source in sources}
    if not selected_sources:
        selected_sources = {"synthetic"}

    output_dir.mkdir(parents=True, exist_ok=True)
    all_items: list[DatasetItem] = []
    eval_medquad: list[DatasetItem] = []
    eval_pubmedqa: list[DatasetItem] = []
    source_stats: dict[str, Any] = defaultdict(dict)

    if "synthetic" in selected_sources:
        synthetic_items = [
            DatasetItem(
                record=normalize_record(record),
                source="synthetic",
                key=f"synthetic:{index}",
                metadata={"source": "synthetic", "raw_path": None},
            )
            for index, record in enumerate(SYNTHETIC_EXAMPLES)
        ]
        if extra_records_path and extra_records_path.exists():
            for index, line in enumerate(extra_records_path.read_text(encoding="utf-8").splitlines()):
                if line.strip():
                    synthetic_items.append(
                        DatasetItem(
                            record=normalize_record(json.loads(line)),
                            source="synthetic_extra",
                            key=f"synthetic-extra:{index}",
                            metadata={"source": "synthetic_extra", "raw_path": str(extra_records_path)},
                        )
                    )
        all_items.extend(synthetic_items)
        source_stats["synthetic"] = {"accepted": len(synthetic_items), "rejected": {}}

    if "medquad" in selected_sources:
        medquad_items, medquad_stats = load_medquad_records(
            medquad_raw_path, max_records=max_medquad_records
        )
        all_items.extend(medquad_items)
        source_stats["medquad"] = medquad_stats.as_dict()

    if "pubmedqa" in selected_sources:
        pubmedqa_items, eval_pubmedqa, pubmedqa_stats = load_pubmedqa_records(
            pubmedqa_data_path,
            max_pqal_records=max_pubmedqa_pqal_records,
            max_pqaa_records=max_pubmedqa_pqaa_records,
            max_pqau_records=max_pubmedqa_pqau_records,
        )
        all_items.extend(pubmedqa_items)
        source_stats["pubmedqa"] = pubmedqa_stats.as_dict()

    deduped_items, duplicate_rejections = deduplicate_items(all_items)
    for reason, count in duplicate_rejections.items():
        source, _, reject_reason = reason.partition(":")
        stats = source_stats.setdefault(source, {"accepted": 0, "rejected": {}})
        stats["rejected"][reject_reason] = stats["rejected"].get(reject_reason, 0) + count

    splits = split_items(deduped_items, seed=seed, eval_ratio=eval_ratio)
    eval_medquad = [item for item in splits["test"] if item.source == "medquad"]
    train_records = [item.record for item in splits["train"]]
    validation_records = [item.record for item in splits["validation"]]
    test_records = [item.record for item in splits["test"]]

    train_path = output_dir / "fine_tuning.jsonl"
    validation_path = output_dir / "fine_tuning_validation.jsonl"
    test_path = output_dir / "fine_tuning_test.jsonl"
    eval_medquad_path = output_dir / "eval_medquad.jsonl"
    eval_pubmedqa_path = output_dir / "eval_pubmedqa.jsonl"
    manifest_path = output_dir / "dataset_manifest.json"

    write_jsonl(train_path, train_records)
    write_jsonl(validation_path, validation_records)
    write_jsonl(test_path, test_records)
    write_jsonl(eval_medquad_path, [{"record": item.record, "metadata": item.metadata} for item in eval_medquad])
    write_jsonl(
        eval_pubmedqa_path,
        [{"record": item.record, "metadata": item.metadata} for item in eval_pubmedqa],
    )

    manifest = {
        "sources": dict(source_stats),
        "licenses_and_citations": {
            "medquad": "MedQuAD dataset; see data/raw/medquad/MedQuAD-master/LICENSE.txt.",
            "pubmedqa": "PubMedQA dataset; see data/raw/pubmedqa/pubmedqa-master/LICENSE.",
            "synthetic": "Synthetic educational examples created for this FIAP project.",
        },
        "parameters": {
            "sources": sorted(selected_sources),
            "seed": seed,
            "eval_ratio": eval_ratio,
            "max_medquad_records": max_medquad_records,
            "max_pubmedqa_pqal_records": max_pubmedqa_pqal_records,
            "max_pubmedqa_pqaa_records": max_pubmedqa_pqaa_records,
            "max_pubmedqa_pqau_records": max_pubmedqa_pqau_records,
        },
        "splits": {
            "train": len(train_records),
            "validation": len(validation_records),
            "test": len(test_records),
            "eval_medquad": len(eval_medquad),
            "eval_pubmedqa": len(eval_pubmedqa),
        },
        "files": {
            "fine_tuning": {"path": str(train_path), "sha256": file_sha256(train_path)},
            "validation": {"path": str(validation_path), "sha256": file_sha256(validation_path)},
            "test": {"path": str(test_path), "sha256": file_sha256(test_path)},
            "eval_medquad": {"path": str(eval_medquad_path), "sha256": file_sha256(eval_medquad_path)},
            "eval_pubmedqa": {"path": str(eval_pubmedqa_path), "sha256": file_sha256(eval_pubmedqa_path)},
        },
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest
