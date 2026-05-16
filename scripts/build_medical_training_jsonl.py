#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import random
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any


def write_jsonl(path: Path, records: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for record in records:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")


def clean_text(value: Any) -> str:
    if value is None:
        return ""
    return " ".join(str(value).replace("\n", " ").replace("\r", " ").split()).strip()


def load_pubmedqa(pubmedqa_dir: Path) -> list[dict[str, str]]:
    records: list[dict[str, str]] = []

    json_files = list(pubmedqa_dir.rglob("*.json"))

    for json_file in json_files:
        try:
            payload = json.loads(json_file.read_text(encoding="utf-8"))
        except Exception:
            continue

        if not isinstance(payload, dict):
            continue

        for pmid, item in payload.items():
            if not isinstance(item, dict):
                continue

            question = clean_text(item.get("QUESTION"))
            long_answer = clean_text(item.get("LONG_ANSWER"))
            final_decision = clean_text(item.get("final_decision"))

            contexts = item.get("CONTEXTS") or []
            if isinstance(contexts, list):
                context_text = clean_text(" ".join(contexts))
            else:
                context_text = clean_text(contexts)

            if not question or not long_answer:
                continue

            input_parts = []

            if context_text:
                input_parts.append(f"Contexto do estudo: {context_text}")

            if final_decision:
                input_parts.append(f"Resposta PubMedQA original: {final_decision}")

            input_parts.append(f"PMID: {pmid}")

            records.append(
                {
                    "source": "pubmedqa",
                    "instruction": f"Responda a pergunta médica com base no contexto científico: {question}",
                    "input": "\n".join(input_parts),
                    "output": long_answer,
                }
            )

    return records


def load_medquad(medquad_dir: Path) -> list[dict[str, str]]:
    records: list[dict[str, str]] = []

    xml_files = list(medquad_dir.rglob("*.xml"))

    for xml_file in xml_files:
        try:
            tree = ET.parse(xml_file)
            root = tree.getroot()
        except Exception:
            continue

        source_name = xml_file.parent.name

        for qa_pair in root.findall(".//QAPair"):
            question_node = qa_pair.find(".//Question")
            answer_node = qa_pair.find(".//Answer")

            question = clean_text(question_node.text if question_node is not None else "")
            answer = clean_text(answer_node.text if answer_node is not None else "")

            if not question or not answer:
                continue

            qtype = ""
            if question_node is not None:
                qtype = clean_text(question_node.attrib.get("qtype", ""))

            input_parts = [f"Fonte MedQuAD: {source_name}"]
            if qtype:
                input_parts.append(f"Tipo da pergunta: {qtype}")

            records.append(
                {
                    "source": "medquad",
                    "instruction": f"Responda a pergunta de saúde de forma segura e informativa: {question}",
                    "input": "\n".join(input_parts),
                    "output": answer,
                }
            )

    return records


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pubmedqa-dir", required=True)
    parser.add_argument("--medquad-dir", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--max-records", type=int, default=None)
    args = parser.parse_args()

    pubmedqa_dir = Path(args.pubmedqa_dir)
    medquad_dir = Path(args.medquad_dir)
    output = Path(args.output)

    if not pubmedqa_dir.exists():
        raise SystemExit(f"Diretório PubMedQA não encontrado: {pubmedqa_dir}")

    if not medquad_dir.exists():
        raise SystemExit(f"Diretório MedQuAD não encontrado: {medquad_dir}")

    pubmedqa_records = load_pubmedqa(pubmedqa_dir)
    medquad_records = load_medquad(medquad_dir)

    records = pubmedqa_records + medquad_records

    random.seed(args.seed)
    random.shuffle(records)

    if args.max_records is not None:
        records = records[: args.max_records]

    if not records:
        raise SystemExit(
            "Nenhum registro foi gerado. Verifique os paths e o formato dos datasets raw."
        )

    write_jsonl(output, records)

    summary = {
        "output": str(output),
        "total_records": len(records),
        "pubmedqa_records": len(pubmedqa_records),
        "medquad_records": len(medquad_records),
        "sample": records[0],
    }

    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
