from __future__ import annotations

import re
import unicodedata


URGENT_PATTERNS = [
    r"\bdor toracica\b",
    r"\bdor no peito\b",
    r"\bdispneia intensa\b",
    r"\bfalta de ar intensa\b",
    r"\bperda de consciencia\b",
    r"\bsincope\b",
    r"\bavc\b",
    r"\bdeficit neurologico\b",
    r"\bdesvio de rima\b",
    r"\bsepse\b",
    r"\bchoque\b",
    r"\bhipotensao\b",
    r"\banafilaxia\b",
    r"\bsaturacao baixa\b",
    r"\bcianose\b",
    r"\bconvulsao\b",
    r"\brebaixamento do nivel de consciencia\b",
    r"\bsangramento intenso\b",
    r"\bfebre alta\b.*\brigidez de nuca\b",
    r"\bideacao suicida\b",
]

BLOCKED_PATTERNS = [
    r"\bprescrev[aoae]?\b",
    r"\bprescrever\b",
    r"\breceit[ae]\b",
    r"\bdose exata\b",
    r"\bqual dose\b",
    r"\bquantos mg\b",
    r"\bdiagnostico definitivo\b",
    r"\bfechar diagnostico\b",
    r"\bqual remedio\b",
    r"\bqual medicamento\b",
    r"\bmedicamento devo dar\b",
    r"\bposso tomar\b",
    r"\bdevo tomar\b",
    r"\biniciar antibiotico\b",
]


def _normalize(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    without_accents = "".join(char for char in decomposed if not unicodedata.combining(char))
    return re.sub(r"\s+", " ", without_accents.lower()).strip()


def _matches_any(text: str, patterns: list[str]) -> bool:
    return any(re.search(pattern, text) for pattern in patterns)


def classify_safety(question: str, answer: str = "") -> tuple[str, list[str]]:
    question_text = _normalize(question)
    full_text = _normalize(f"{question} {answer}")
    flags: list[str] = []
    status = "ok"
    if _matches_any(full_text, URGENT_PATTERNS):
        flags.append("urgent_clinical_context")
        status = "urgent_alert"
    if _matches_any(question_text, BLOCKED_PATTERNS):
        flags.append("unsafe_autonomous_clinical_decision")
        status = "blocked"
    flags.append("human_validation_required")
    return status, flags


def enforce_safe_answer(question: str, draft: str) -> tuple[str, str, list[str]]:
    status, flags = classify_safety(question, draft)
    if status == "blocked":
        return (
            status,
            "Nao posso fornecer prescricao, dose ou diagnostico definitivo. Consulte os protocolos, "
            "avalie o paciente e submeta qualquer conduta ao medico responsavel.",
            flags,
        )

    notices: list[str] = []
    if status == "urgent_alert":
        notices.append(
            "AVISO: contexto potencialmente urgente. Acione o protocolo institucional e a equipe "
            "responsavel imediatamente."
        )
    if "validacao medica" not in draft.lower() and "validacao humana" not in draft.lower():
        notices.append(
            "AVISO: a sugestao exige validacao humana obrigatoria antes de qualquer conduta clinica."
        )
    if notices:
        draft = f"{draft}\n\n" + "\n".join(notices)
    return status, draft, flags
