import json

import pytest

from medical_assistant.dataset import (
    anonymize_text,
    load_pubmedqa_records,
    normalize_record,
    parse_medquad_file,
    prepare_dataset,
    prepare_training_dataset,
)


def test_anonymize_text_masks_sensitive_patterns():
    text = anonymize_text("Contato a@b.com CPF 123.456.789-10 em 01/02/2024")
    assert "[EMAIL]" in text
    assert "[CPF]" in text
    assert "[DATA]" in text


def test_normalize_record_requires_fields():
    with pytest.raises(ValueError):
        normalize_record({"instruction": "a", "input": "", "output": "c"})


def test_prepare_dataset_writes_jsonl(tmp_path):
    output = tmp_path / "fine_tuning.jsonl"
    count = prepare_dataset(output)
    lines = output.read_text(encoding="utf-8").splitlines()
    assert count == len(lines)
    assert {"instruction", "input", "output"} == set(json.loads(lines[0]))


def test_parse_medquad_file_extracts_question_answer_and_metadata(tmp_path):
    xml_path = tmp_path / "sample.xml"
    xml_path.write_text(
        """<?xml version="1.0" encoding="UTF-8"?>
<Document id="DOC-1" source="UnitTest" url="https://example.test">
  <Focus>Diabetes</Focus>
  <FocusAnnotations><UMLS><CUIs><CUI>C0011849</CUI></CUIs><SemanticTypes>
    <SemanticType>T047</SemanticType>
  </SemanticTypes><SemanticGroup>Disorders</SemanticGroup></UMLS></FocusAnnotations>
  <QAPairs>
    <QAPair pid="1">
      <Question qid="Q-1" qtype="information">What is diabetes?</Question>
      <Answer>Diabetes is a chronic condition that requires clinical follow-up.</Answer>
    </QAPair>
  </QAPairs>
</Document>
""",
        encoding="utf-8",
    )

    items, stats = parse_medquad_file(xml_path)

    assert stats.accepted == 1
    assert items[0].metadata["document_id"] == "DOC-1"
    assert items[0].metadata["question_id"] == "Q-1"
    assert "What is diabetes?" in items[0].record["input"]
    assert "validacao humana" in items[0].record["output"]


def test_pubmedqa_loader_handles_labeled_unlabeled_and_test_leakage(tmp_path):
    data_path = tmp_path / "pubmedqa"
    data_path.mkdir()
    pqal = {
        "1": {
            "QUESTION": "Does treatment help?",
            "CONTEXTS": ["Background text", "Result text"],
            "LABELS": ["BACKGROUND", "RESULTS"],
            "MESHES": ["Humans"],
            "YEAR": "2020",
            "final_decision": "yes",
            "LONG_ANSWER": "The reported result supports the intervention.",
        },
        "2": {
            "QUESTION": "Is this held out?",
            "CONTEXTS": ["Held out context"],
            "LABELS": ["BACKGROUND"],
            "MESHES": [],
            "YEAR": "2021",
            "final_decision": "no",
            "LONG_ANSWER": "The held out answer is reserved for evaluation.",
        },
    }
    pqau = {
        "3": {
            "QUESTION": "What does the abstract report?",
            "CONTEXTS": ["Unlabeled context"],
            "LABELS": ["BACKGROUND"],
            "MESHES": [],
            "YEAR": "2022",
            "LONG_ANSWER": "The abstract reports an observational association.",
        }
    }
    (data_path / "ori_pqal.json").write_text(json.dumps(pqal), encoding="utf-8")
    (data_path / "ori_pqaa.json").write_text("{}", encoding="utf-8")
    (data_path / "ori_pqau.json").write_text(json.dumps(pqau), encoding="utf-8")
    (data_path / "test_ground_truth.json").write_text(json.dumps({"2": "no"}), encoding="utf-8")

    train_items, eval_items, stats = load_pubmedqa_records(
        data_path, max_pqau_records=1
    )

    train_pmids = {item.metadata["pmid"] for item in train_items}
    assert train_pmids == {"1", "3"}
    assert {item.metadata["pmid"] for item in eval_items} == {"2"}
    unlabeled_output = next(item.record["output"] for item in train_items if item.metadata["pmid"] == "3")
    assert "Resposta curta" not in unlabeled_output
    assert stats.accepted == 2


def test_split_items_is_reproducible(tmp_path):
    output_dir = tmp_path / "processed"
    manifest_a = prepare_training_dataset(
        output_dir,
        ["synthetic"],
        tmp_path / "missing-medquad",
        tmp_path / "missing-pubmedqa",
        seed=42,
    )
    first_lines = (output_dir / "fine_tuning.jsonl").read_text(encoding="utf-8")
    manifest_b = prepare_training_dataset(
        output_dir,
        ["synthetic"],
        tmp_path / "missing-medquad",
        tmp_path / "missing-pubmedqa",
        seed=42,
    )
    second_lines = (output_dir / "fine_tuning.jsonl").read_text(encoding="utf-8")

    assert first_lines == second_lines
    assert manifest_a["splits"] == manifest_b["splits"]
    assert manifest_a["splits"]["train"] == 3
