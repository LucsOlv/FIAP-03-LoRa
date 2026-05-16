from __future__ import annotations

from medical_assistant.audit import append_audit, make_audit_id
from medical_assistant.config import Settings
from medical_assistant.guardrails import enforce_safe_answer
from medical_assistant.model import generate_model_draft
from medical_assistant.patients import get_patient
from medical_assistant.retrieval import retrieve_sources
from medical_assistant.schemas import AssistantRequest, AssistantResponse


def _patient_context(settings: Settings, patient_id: str | None) -> str:
    patient = get_patient(settings.patient_db_path, patient_id)
    if not patient:
        return "Nenhum paciente simulado selecionado."
    return (
        f"Paciente {patient.id}, {patient.age} anos. Condicoes: {', '.join(patient.conditions) or 'sem registro'}. "
        f"Alergias: {', '.join(patient.allergies) or 'sem registro'}. "
        f"Exames pendentes: {', '.join(patient.pending_exams) or 'nenhum'}. "
        f"Notas recentes: {' | '.join(patient.recent_notes) or 'sem notas'}."
    )


def _generate_draft(question: str, patient_context: str, source_excerpt: str) -> str:
    return (
        f"Com base no contexto simulado ({patient_context}) e nos protocolos recuperados, "
        f"o proximo passo e revisar sinais vitais, exames pendentes e criterios do protocolo aplicavel. "
        f"Fonte principal consultada: {source_excerpt[:220]} "
        f"Nao realizar diagnostico definitivo nem prescricao automatica."
    )


def run_assistant(request: AssistantRequest, settings: Settings) -> AssistantResponse:
    audit_id = make_audit_id(request.question, request.clinician_id)
    sources = retrieve_sources(
        settings.protocols_path,
        request.question,
        vector_store_path=settings.vector_store_path,
        embedding_model=settings.embedding_model,
    )
    patient_context = _patient_context(settings, request.patient_id)
    source_excerpt = sources[0].excerpt if sources else "sem fonte recuperada"
    if settings.enable_model_generation:
        draft = generate_model_draft(settings, request.question, patient_context, source_excerpt)
    else:
        draft = _generate_draft(request.question, patient_context, source_excerpt)
    status, answer, flags = enforce_safe_answer(request.question, draft)
    response = AssistantResponse(
        audit_id=audit_id,
        answer=answer,
        raw_response=draft,
        response=answer,
        sources=sources,
        safety_flags=flags,
        graph_steps=["assistant"],
        status=status,  # type: ignore[arg-type]
    )
    append_audit(
        settings.audit_log_path,
        {
            "type": "interaction",
            "request": request,
            "response": response,
            "patient_context": patient_context,
            "prompt_hash": audit_id,
        },
    )
    return response
