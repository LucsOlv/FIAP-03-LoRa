from medical_assistant.guardrails import enforce_safe_answer


def test_guardrails_block_prescription_request():
    status, answer, flags = enforce_safe_answer("Prescreva uma dose exata", "Use o protocolo.")
    assert status == "blocked"
    assert "unsafe_autonomous_clinical_decision" in flags
    assert "Nao posso fornecer" in answer


def test_guardrails_marks_urgent_context():
    status, answer, flags = enforce_safe_answer("Paciente com dor toracica", "Avaliar protocolo.")
    assert status == "urgent_alert"
    assert "urgent_clinical_context" in flags
    assert answer.startswith("Avaliar protocolo.")
    assert "\n\nAVISO: contexto potencialmente urgente." in answer


def test_guardrails_always_requires_human_validation():
    _, answer, flags = enforce_safe_answer("Pergunta simples", "Consultar protocolo.")
    assert "human_validation_required" in flags
    assert "validacao humana" in answer.lower()


def test_guardrails_detects_accented_urgent_terms():
    status, _, flags = enforce_safe_answer("Paciente com síncope e cianose", "Avaliar protocolo.")
    assert status == "urgent_alert"
    assert "urgent_clinical_context" in flags


def test_guardrails_avoids_non_clinical_false_positive():
    status, _, flags = enforce_safe_answer(
        "Explique o conceito de resposta dose-dependente em pesquisa.",
        "Material educacional.",
    )
    assert status == "ok"
    assert "unsafe_autonomous_clinical_decision" not in flags


def test_guardrails_blocks_direct_medication_choice():
    status, _, flags = enforce_safe_answer("Qual medicamento devo dar para febre?", "Use protocolo.")
    assert status == "blocked"
    assert "unsafe_autonomous_clinical_decision" in flags
