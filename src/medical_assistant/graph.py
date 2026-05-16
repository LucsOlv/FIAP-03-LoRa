from __future__ import annotations

from typing import Any, Literal, TypedDict

from medical_assistant.assistant import _generate_draft, _patient_context
from medical_assistant.audit import append_audit, make_audit_id
from medical_assistant.config import Settings
from medical_assistant.guardrails import enforce_safe_answer
from medical_assistant.model import ModelGenerationError, generate_model_draft
from medical_assistant.retrieval import retrieve_sources
from medical_assistant.schemas import AssistantRequest, AssistantResponse, Source


Route = Literal["blocked", "urgent_alert", "ok", "error"]


class GraphState(TypedDict, total=False):
    request: AssistantRequest
    audit_id: str
    patient_context: str
    sources: list[Source]
    source_excerpt: str
    draft: str
    status: str
    answer: str
    raw_response: str
    flags: list[str]
    response: AssistantResponse
    error: str
    steps: list[str]


def _step(state: GraphState, name: str) -> None:
    state.setdefault("steps", []).append(name)


def intake_node(state: GraphState, settings: Settings) -> GraphState:
    _step(state, "intake")
    request = state["request"]
    if not request.question.strip():
        state["error"] = "Pergunta vazia."
    state["audit_id"] = make_audit_id(request.question, request.clinician_id)
    return state


def load_patient_node(state: GraphState, settings: Settings) -> GraphState:
    _step(state, "load_patient")
    state["patient_context"] = _patient_context(settings, state["request"].patient_id)
    return state


def retrieve_protocols_node(state: GraphState, settings: Settings) -> GraphState:
    _step(state, "retrieve_protocols")
    sources = retrieve_sources(
        settings.protocols_path,
        state["request"].question,
        vector_store_path=settings.vector_store_path,
        embedding_model=settings.embedding_model,
    )
    state["sources"] = sources
    state["source_excerpt"] = sources[0].excerpt if sources else "sem fonte recuperada"
    return state


def generate_draft_node(state: GraphState, settings: Settings) -> GraphState:
    _step(state, "generate_draft")
    if settings.enable_model_generation:
        _step(state, "model_generation")
        try:
            state["draft"] = generate_model_draft(
                settings,
                state["request"].question,
                state.get("patient_context", "Nenhum paciente simulado selecionado."),
                state.get("source_excerpt", "sem fonte recuperada"),
            )
            state["raw_response"] = state["draft"]
        except ModelGenerationError as exc:
            state["error"] = str(exc)
            state["raw_response"] = ""
            _step(state, "model_generation_error")
        return state

    state["draft"] = _generate_draft(
        state["request"].question,
        state.get("patient_context", "Nenhum paciente simulado selecionado."),
        state.get("source_excerpt", "sem fonte recuperada"),
    )
    state["raw_response"] = state["draft"]
    return state


def safety_gate_node(state: GraphState, settings: Settings) -> GraphState:
    _step(state, "safety_gate")
    status, answer, flags = enforce_safe_answer(state["request"].question, state.get("draft", ""))
    state["status"] = status
    state["answer"] = answer
    state["flags"] = flags
    return state


def blocked_node(state: GraphState, settings: Settings) -> GraphState:
    _step(state, "blocked")
    return state


def urgent_alert_node(state: GraphState, settings: Settings) -> GraphState:
    _step(state, "urgent_alert")
    return state


def ok_node(state: GraphState, settings: Settings) -> GraphState:
    _step(state, "ok")
    return state


def error_node(state: GraphState, settings: Settings) -> GraphState:
    _step(state, "error")
    state.setdefault("audit_id", make_audit_id(state["request"].question, state["request"].clinician_id))
    state["status"] = "blocked"
    state["answer"] = (
        "Nao foi possivel completar o fluxo de apoio com seguranca. "
        "Revise a pergunta, consulte os protocolos institucionais e valide com o medico responsavel."
    )
    state["flags"] = ["recoverable_flow_error", "human_validation_required"]
    state["sources"] = []
    return state


def audit_interaction_node(state: GraphState, settings: Settings) -> GraphState:
    _step(state, "audit_interaction")
    reported_steps = [*state.get("steps", []), "finish"]
    response = AssistantResponse(
        audit_id=state["audit_id"],
        answer=state["answer"],
        raw_response=state.get("raw_response", state.get("draft", "")),
        response=state["answer"],
        sources=state.get("sources", []),
        safety_flags=state.get("flags", []),
        graph_steps=reported_steps,
        status=state.get("status", "ok"),  # type: ignore[arg-type]
    )
    state["response"] = response
    append_audit(
        settings.audit_log_path,
        {
            "type": "interaction",
            "request": state["request"],
            "response": response,
            "patient_context": state.get("patient_context"),
            "prompt_hash": state["audit_id"],
            "graph_steps": reported_steps,
            "error": state.get("error"),
        },
    )
    return state


def finish_node(state: GraphState, settings: Settings) -> GraphState:
    if state.get("steps", [])[-1:] != ["finish"]:
        _step(state, "finish")
    response = state["response"]
    response.graph_steps = state.get("steps", [])
    return state


def route_after_intake(state: GraphState) -> Route:
    return "error" if state.get("error") else "ok"


def route_after_generation(state: GraphState) -> Route:
    return "error" if state.get("error") else "ok"


def route_after_safety(state: GraphState) -> Route:
    status = state.get("status", "ok")
    if status == "blocked":
        return "blocked"
    if status == "urgent_alert":
        return "urgent_alert"
    return "ok"


def _run_local_flow(request: AssistantRequest, settings: Settings) -> AssistantResponse:
    state: GraphState = {"request": request, "steps": []}
    intake_node(state, settings)
    if route_after_intake(state) == "error":
        error_node(state, settings)
    else:
        load_patient_node(state, settings)
        retrieve_protocols_node(state, settings)
        generate_draft_node(state, settings)
        if route_after_generation(state) == "error":
            error_node(state, settings)
        else:
            safety_gate_node(state, settings)
            route = route_after_safety(state)
            if route == "blocked":
                blocked_node(state, settings)
            elif route == "urgent_alert":
                urgent_alert_node(state, settings)
            else:
                ok_node(state, settings)
    audit_interaction_node(state, settings)
    finish_node(state, settings)
    return state["response"]


def _bind(node, settings: Settings):  # type: ignore[no-untyped-def]
    def wrapped(state: GraphState) -> dict[str, Any]:
        return node(dict(state), settings)

    return wrapped


def run_decision_flow(request: AssistantRequest, settings: Settings) -> AssistantResponse:
    try:
        from langgraph.graph import END, StateGraph
    except Exception:
        return _run_local_flow(request, settings)

    graph = StateGraph(GraphState)
    graph.add_node("intake", _bind(intake_node, settings))
    graph.add_node("load_patient", _bind(load_patient_node, settings))
    graph.add_node("retrieve_protocols", _bind(retrieve_protocols_node, settings))
    graph.add_node("generate_draft", _bind(generate_draft_node, settings))
    graph.add_node("safety_gate", _bind(safety_gate_node, settings))
    graph.add_node("blocked", _bind(blocked_node, settings))
    graph.add_node("urgent_alert", _bind(urgent_alert_node, settings))
    graph.add_node("ok", _bind(ok_node, settings))
    graph.add_node("error", _bind(error_node, settings))
    graph.add_node("audit_interaction", _bind(audit_interaction_node, settings))
    graph.add_node("finish", _bind(finish_node, settings))

    graph.set_entry_point("intake")
    graph.add_conditional_edges(
        "intake",
        route_after_intake,
        {"ok": "load_patient", "error": "error"},
    )
    graph.add_edge("load_patient", "retrieve_protocols")
    graph.add_edge("retrieve_protocols", "generate_draft")
    graph.add_conditional_edges(
        "generate_draft",
        route_after_generation,
        {"ok": "safety_gate", "error": "error"},
    )
    graph.add_conditional_edges(
        "safety_gate",
        route_after_safety,
        {"blocked": "blocked", "urgent_alert": "urgent_alert", "ok": "ok"},
    )
    graph.add_edge("blocked", "audit_interaction")
    graph.add_edge("urgent_alert", "audit_interaction")
    graph.add_edge("ok", "audit_interaction")
    graph.add_edge("error", "audit_interaction")
    graph.add_edge("audit_interaction", "finish")
    graph.add_edge("finish", END)

    app = graph.compile()
    final_state = app.invoke({"request": request, "steps": []})
    return final_state["response"]
