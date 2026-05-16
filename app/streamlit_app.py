from __future__ import annotations

# ruff: noqa: E402

import sys
import time
import re
from collections import Counter
from dataclasses import replace
from datetime import datetime
from html import escape
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import streamlit as st

from medical_assistant.audit import list_audit_events
from medical_assistant.config import get_settings
from medical_assistant.graph import run_decision_flow
from medical_assistant import model as model_runtime
from medical_assistant.patients import load_patients
from medical_assistant.schemas import AssistantRequest, AssistantResponse, Patient, ValidationDecision
from medical_assistant.validation import save_validation


STATUS_LABELS = {
    "ok": "Apoio liberado",
    "blocked": "Bloqueado",
    "urgent_alert": "Alerta urgente",
}

STATUS_CLASSES = {
    "ok": "status-ok",
    "blocked": "status-blocked",
    "urgent_alert": "status-urgent",
}

STEP_LABELS = {
    "intake": "Entrada",
    "load_patient": "Paciente",
    "retrieve_protocols": "RAG",
    "generate_draft": "Rascunho",
    "model_generation": "Modelo",
    "model_generation_error": "Erro modelo",
    "safety_gate": "Guardrails",
    "blocked": "Bloqueio",
    "urgent_alert": "Urgencia",
    "ok": "OK",
    "error": "Erro",
    "audit_interaction": "Auditoria",
    "finish": "Final",
}


st.set_page_config(page_title="MedAssist Operations", layout="wide", page_icon="FM")


def inject_css() -> None:
    st.markdown(
        """
        <style>
        :root {
            --app-bg: #f3f6fb;
            --surface: #ffffff;
            --surface-soft: #f8fafc;
            --nav: #0f172a;
            --ink: #111827;
            --muted: #64748b;
            --line: #d9e2ef;
            --line-strong: #cbd5e1;
            --primary: #2563eb;
            --primary-strong: #1d4ed8;
            --teal: #0f766e;
            --success: #15803d;
            --warning: #b45309;
            --danger: #b91c1c;
            --shadow: 0 10px 28px rgba(15, 23, 42, .08);
            --accent: var(--primary);
            --panel: var(--surface);
        }

        .stApp {
            background:
                linear-gradient(180deg, #eef4ff 0, rgba(238, 244, 255, 0) 280px),
                var(--app-bg);
            color: var(--ink);
        }

        .block-container {
            padding-top: 2.25rem;
            padding-bottom: 2.2rem;
            max-width: 1480px;
        }

        [data-testid="stSidebar"] {
            background: var(--nav);
            border-right: 1px solid rgba(255,255,255,.08);
        }

        [data-testid="stSidebar"] p,
        [data-testid="stSidebar"] label,
        [data-testid="stSidebar"] small,
        [data-testid="stSidebar"] .stMarkdown,
        [data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
            color: #cbd5e1 !important;
        }

        [data-testid="stSidebar"] h3 {
            color: #ffffff;
            font-size: .9rem;
            text-transform: uppercase;
            letter-spacing: .08em;
        }

        [data-testid="stSidebar"] [data-baseweb="select"] *,
        [data-testid="stSidebar"] input,
        [data-testid="stSidebar"] div[role="button"] {
            color: #0f172a !important;
        }

        [data-testid="stSidebar"] hr {
            border-color: rgba(255,255,255,.12);
        }

        h1, h2, h3 {
            color: var(--ink);
            letter-spacing: 0;
            overflow: visible;
        }

        [data-testid="stMarkdownContainer"],
        [data-testid="stVerticalBlock"] {
            overflow: visible;
        }

        .shell-header {
            display: grid;
            grid-template-columns: minmax(0, 1fr) auto;
            gap: 1.25rem;
            align-items: stretch;
            background: rgba(255,255,255,.92);
            border: 1px solid rgba(203, 213, 225, .9);
            border-radius: 8px;
            box-shadow: var(--shadow);
            padding: 1.25rem;
            margin: .25rem 0 1.1rem;
            overflow: visible;
        }

        .brand-row {
            display: flex;
            align-items: center;
            gap: .8rem;
            margin-bottom: .65rem;
        }

        .brand-mark {
            width: 42px;
            height: 42px;
            border-radius: 8px;
            display: grid;
            place-items: center;
            color: #ffffff;
            font-weight: 700;
            background: linear-gradient(135deg, #1d4ed8, #0f766e);
            box-shadow: 0 8px 18px rgba(37, 99, 235, .22);
        }

        .brand-kicker {
            color: var(--primary);
            font-size: .78rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: .08em;
            margin-bottom: .08rem;
            line-height: 1.35;
        }

        .brand-name {
            color: var(--ink);
            font-size: .98rem;
            font-weight: 700;
            line-height: 1.35;
        }

        .header-title {
            color: #0f172a;
            font-size: 1.72rem;
            line-height: 1.28;
            font-weight: 700;
            margin: .1rem 0 0;
            padding: .08rem 0 .12rem;
            overflow: visible;
        }

        .header-subtitle {
            color: var(--muted);
            margin-top: .45rem;
            max-width: 940px;
            font-size: .96rem;
            line-height: 1.5;
        }

        .header-status {
            min-width: 260px;
            background: #0f172a;
            color: #e5edf7;
            border-radius: 8px;
            padding: .9rem;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            gap: .75rem;
        }

        .header-status-label {
            color: #93c5fd;
            font-size: .72rem;
            font-weight: 760;
            text-transform: uppercase;
            letter-spacing: .08em;
        }

        .header-status-value {
            color: #ffffff;
            font-weight: 700;
            font-size: 1.1rem;
            line-height: 1.35;
        }

        .header-status-meta {
            color: #cbd5e1;
            font-size: .82rem;
        }

        .eyebrow {
            color: var(--accent);
            font-size: .78rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: .08em;
            margin-bottom: .15rem;
        }

        .panel {
            background: var(--panel);
            border: 1px solid var(--line);
            border-radius: 8px;
            padding: 1rem;
        }

        .section-title {
            display: flex;
            align-items: center;
            gap: .5rem;
            font-size: .9rem;
            font-weight: 700;
            color: var(--ink);
            margin-bottom: .65rem;
            text-transform: uppercase;
            letter-spacing: .06em;
            line-height: 1.35;
        }

        .section-title::before {
            content: "";
            display: inline-block;
            width: 8px;
            height: 8px;
            border-radius: 999px;
            background: var(--teal);
        }

        .metric-card {
            position: relative;
            overflow: hidden;
            border: 1px solid rgba(203, 213, 225, .95);
            border-radius: 8px;
            padding: .95rem;
            background: rgba(255,255,255,.96);
            box-shadow: 0 8px 20px rgba(15, 23, 42, .05);
            min-height: 106px;
        }

        .metric-card::before {
            content: "";
            position: absolute;
            inset: 0 auto 0 0;
            width: 4px;
            background: var(--primary);
        }

        .metric-card.accent-teal::before {
            background: var(--teal);
        }

        .metric-card.accent-orange::before {
            background: #f59e0b;
        }

        .metric-card.accent-red::before {
            background: #ef4444;
        }

        .metric-card.accent-slate::before {
            background: #475569;
        }

        .metric-label {
            color: var(--muted);
            font-size: .72rem;
            font-weight: 760;
            text-transform: uppercase;
            letter-spacing: .07em;
        }

        .metric-value {
            color: var(--ink);
            font-size: 1.85rem;
            line-height: 1.25;
            font-weight: 700;
            margin-top: .25rem;
            padding-bottom: .05rem;
        }

        .metric-help {
            color: var(--muted);
            font-size: .8rem;
            margin-top: .25rem;
        }

        .status-pill {
            display: inline-flex;
            align-items: center;
            gap: .4rem;
            border-radius: 999px;
            padding: .25rem .65rem;
            font-size: .8rem;
            font-weight: 700;
            border: 1px solid;
        }

        .status-ok {
            color: var(--success);
            background: #ecfdf5;
            border-color: #bbf7d0;
        }

        .status-blocked {
            color: var(--danger);
            background: #fef2f2;
            border-color: #fecaca;
        }

        .status-urgent {
            color: var(--warning);
            background: #fffbeb;
            border-color: #fde68a;
        }

        .timeline {
            display: flex;
            flex-wrap: wrap;
            gap: .45rem;
            margin-top: .4rem;
        }

        .timeline-step {
            border: 1px solid #cbd5e1;
            background: #ffffff;
            border-radius: 999px;
            padding: .28rem .62rem;
            font-size: .78rem;
            color: #334155;
            font-weight: 720;
        }

        .source-card {
            border: 1px solid rgba(203, 213, 225, .95);
            border-radius: 8px;
            padding: .85rem;
            background: #ffffff;
            margin-bottom: .65rem;
            box-shadow: 0 6px 16px rgba(15, 23, 42, .04);
        }

        .source-title {
            color: var(--ink);
            font-weight: 800;
            margin-bottom: .1rem;
        }

        .source-meta {
            color: var(--muted);
            font-size: .78rem;
            margin-bottom: .45rem;
            overflow-wrap: anywhere;
        }

        .answer-box {
            border: 1px solid #bfdbfe;
            border-left: 4px solid var(--primary);
            background: #eff6ff;
            padding: 1rem;
            border-radius: 8px;
            color: var(--ink);
            line-height: 1.55;
        }

        .workspace-panel {
            background: rgba(255,255,255,.96);
            border: 1px solid rgba(203, 213, 225, .95);
            border-radius: 8px;
            padding: 1rem;
            box-shadow: 0 8px 20px rgba(15, 23, 42, .05);
            margin-bottom: 1rem;
        }

        .patient-card {
            background: #ffffff;
            border: 1px solid rgba(203, 213, 225, .95);
            border-radius: 8px;
            padding: 1rem;
            box-shadow: 0 8px 20px rgba(15, 23, 42, .05);
        }

        .patient-header {
            display: flex;
            justify-content: space-between;
            gap: .75rem;
            padding-bottom: .75rem;
            margin-bottom: .4rem;
            border-bottom: 1px solid #e2e8f0;
        }

        .patient-name {
            color: #0f172a;
            font-size: 1rem;
            font-weight: 700;
            line-height: 1.35;
        }

        .patient-id {
            color: var(--muted);
            font-size: .78rem;
            font-weight: 700;
        }

        .care-chip-row {
            display: flex;
            flex-wrap: wrap;
            gap: .35rem;
            margin: .5rem 0 .2rem;
        }

        .care-chip {
            display: inline-flex;
            align-items: center;
            border-radius: 999px;
            border: 1px solid #cbd5e1;
            background: #f8fafc;
            color: #334155;
            padding: .18rem .5rem;
            font-size: .75rem;
            font-weight: 680;
        }

        .patient-line {
            display: flex;
            justify-content: space-between;
            gap: .8rem;
            border-bottom: 1px solid #edf1f7;
            padding: .42rem 0;
            font-size: .9rem;
        }

        .patient-line span:first-child {
            color: var(--muted);
        }

        .patient-line span:last-child {
            color: var(--ink);
            font-weight: 700;
            text-align: right;
        }

        .audit-row {
            border: 1px solid #e2e8f0;
            border-radius: 8px;
            padding: .7rem .75rem;
            margin-bottom: .55rem;
            background: #ffffff;
        }

        .audit-row strong {
            color: var(--ink);
        }

        .audit-row small {
            color: var(--muted);
        }

        div[data-testid="stMetric"] {
            background: #ffffff;
            border: 1px solid var(--line);
            padding: .8rem;
            border-radius: 8px;
            box-shadow: 0 6px 16px rgba(15, 23, 42, .04);
        }

        .stTextArea textarea,
        .stTextInput input {
            background: #ffffff !important;
            border-color: #cbd5e1;
            border-radius: 8px;
            color: #0f172a !important;
            -webkit-text-fill-color: #0f172a !important;
        }

        .stButton button {
            border-radius: 8px;
            font-weight: 700;
            min-height: 2.45rem;
        }

        .stButton button,
        .stButton button p {
            color: #0f172a !important;
        }

        .stButton button[kind="primary"],
        .stButton button[kind="primary"] p {
            color: #ffffff !important;
        }

        .stButton button[kind="secondary"] {
            background: #ffffff !important;
            border: 1px solid #94a3b8 !important;
        }

        .stButton button[kind="secondary"]:hover {
            background: #f8fafc !important;
            border-color: #2563eb !important;
        }

        .chat-line {
            color: #111827;
            font-size: .95rem;
            line-height: 1.55;
            margin: .35rem 0 .75rem;
            overflow-wrap: anywhere;
            word-break: normal;
            white-space: normal;
        }

        .chat-line strong {
            color: #0f172a;
            font-weight: 700;
        }

        .verify-card {
            background: #ffffff;
            border: 1px solid #dbe4f0;
            border-radius: 8px;
            padding: 1rem;
            box-shadow: 0 8px 20px rgba(15, 23, 42, .05);
            color: #111827;
            margin-bottom: 1rem;
        }

        .verify-card,
        .verify-card div,
        .verify-card span,
        .verify-card p,
        .verify-card small {
            color: #111827;
        }

        .verify-card .muted,
        .history-meta {
            color: #64748b;
        }

        .history-list {
            display: grid;
            gap: .65rem;
        }

        .history-item {
            background: #f8fafc;
            border: 1px solid #e2e8f0;
            border-radius: 8px;
            padding: .72rem .8rem;
        }

        .history-question {
            color: #111827;
            font-size: .92rem;
            line-height: 1.45;
            margin-top: .2rem;
            overflow-wrap: anywhere;
        }

        .detail-grid {
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: .6rem;
            margin-top: .75rem;
        }

        .detail-card {
            background: #f8fafc;
            border: 1px solid #e2e8f0;
            border-radius: 8px;
            padding: .75rem;
        }

        .detail-label {
            color: #64748b;
            font-size: .72rem;
            font-weight: 700;
            letter-spacing: .06em;
            text-transform: uppercase;
        }

        .detail-value {
            color: #111827;
            font-size: 1rem;
            font-weight: 700;
            margin-top: .2rem;
        }

        [data-testid="stVerticalBlockBorderWrapper"] {
            background: #ffffff !important;
            border-color: #dbe4f0 !important;
            color: #111827 !important;
        }

        [data-testid="stVerticalBlockBorderWrapper"] * {
            color: inherit;
        }

        [data-testid="stSidebar"] label,
        [data-testid="stSidebar"] label p {
            color: #f8fafc !important;
            font-weight: 700 !important;
        }

        [data-testid="stSidebar"] [data-baseweb="select"],
        [data-testid="stSidebar"] [data-baseweb="input"] {
            background: #ffffff !important;
            border-radius: 8px;
        }

        [data-testid="stSidebar"] [data-baseweb="select"] > div,
        [data-testid="stSidebar"] [data-baseweb="input"] > div {
            background: #ffffff !important;
            border-color: #cbd5e1 !important;
        }

        [data-testid="stSidebar"] [data-baseweb="select"] *,
        [data-testid="stSidebar"] [data-baseweb="input"] *,
        [data-testid="stSidebar"] [data-baseweb="select"] p,
        [data-testid="stSidebar"] [data-baseweb="input"] p,
        [data-testid="stSidebar"] [data-baseweb="select"] span,
        [data-testid="stSidebar"] [data-baseweb="input"] span,
        [data-testid="stSidebar"] [data-baseweb="select"] input,
        [data-testid="stSidebar"] [data-baseweb="input"] input {
            color: #0f172a !important;
            -webkit-text-fill-color: #0f172a !important;
        }

        [data-testid="stSidebar"] [data-baseweb="select"] svg {
            color: #475569 !important;
            fill: #475569 !important;
        }

        @media (max-width: 900px) {
            .shell-header {
                grid-template-columns: 1fr;
            }

            .header-status {
                min-width: 0;
            }

            .header-title {
                font-size: 1.45rem;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


@st.cache_data(show_spinner=False)
def cached_patients(patient_db_path: str) -> dict[str, Patient]:
    return load_patients(Path(patient_db_path))


@st.cache_data(show_spinner=False)
def cached_protocol_count(protocols_path: str) -> int:
    return len(list(Path(protocols_path).glob("*.md")))


def parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def event_created_at(event: dict[str, Any]) -> datetime | None:
    payload = event.get("response") or event.get("decision") or {}
    if isinstance(payload, dict):
        return parse_dt(payload.get("created_at"))
    return None


def load_audit(settings_path: str, limit: int = 200) -> list[dict[str, Any]]:
    return list_audit_events(Path(settings_path), limit=limit)


def build_metrics(events: list[dict[str, Any]], protocol_count: int, patient_count: int) -> dict[str, Any]:
    interactions = [event for event in events if event.get("type") == "interaction"]
    validations = [event for event in events if event.get("type") == "validation"]
    statuses = Counter(
        str(event.get("response", {}).get("status", "unknown"))
        for event in interactions
        if isinstance(event.get("response"), dict)
    )
    validated = sum(
        1
        for event in validations
        if isinstance(event.get("decision"), dict) and event["decision"].get("decision") == "validated"
    )
    rejected = sum(
        1
        for event in validations
        if isinstance(event.get("decision"), dict) and event["decision"].get("decision") == "rejected"
    )
    validation_rate = round((len(validations) / len(interactions)) * 100) if interactions else 0
    return {
        "interactions": len(interactions),
        "validations": len(validations),
        "validated": validated,
        "rejected": rejected,
        "validation_rate": validation_rate,
        "urgent": statuses.get("urgent_alert", 0),
        "blocked": statuses.get("blocked", 0),
        "ok": statuses.get("ok", 0),
        "protocol_count": protocol_count,
        "patient_count": patient_count,
    }


def safe_text(value: Any) -> str:
    return escape(str(value), quote=True)


def format_chat_text(value: Any) -> str:
    text = str(value)
    text = re.sub(r"\s*##\s*", "\n\n## ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return safe_text(text).replace("\n", "<br>")


def render_metric(label: str, value: str | int, help_text: str, accent: str = "blue") -> None:
    st.markdown(
        f"""
        <div class="metric-card accent-{safe_text(accent)}">
            <div class="metric-label">{safe_text(label)}</div>
            <div class="metric-value">{safe_text(value)}</div>
            <div class="metric-help">{safe_text(help_text)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_patient(patient: Patient | None) -> None:
    st.markdown('<div class="section-title">Resumo do paciente</div>', unsafe_allow_html=True)
    if not patient:
        st.markdown(
            """
            <div class="patient-card">
                <div class="patient-header">
                    <div>
                        <div class="patient-name">Nenhum paciente selecionado</div>
                        <div class="patient-id">Contexto estruturado opcional</div>
                    </div>
                </div>
                <div class="patient-line"><span>Status</span><span>Aguardando selecao</span></div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    priority_items = patient.conditions[:3] + patient.allergies[:2]
    chips = "".join(f'<span class="care-chip">{safe_text(item)}</span>' for item in priority_items)
    if not chips:
        chips = '<span class="care-chip">sem alertas estruturados</span>'

    rows = {
        "Idade": f"{patient.age} anos",
        "Condicoes": ", ".join(patient.conditions) or "Sem registro",
        "Alergias": ", ".join(patient.allergies) or "Sem registro",
        "Exames pendentes": ", ".join(patient.pending_exams) or "Nenhum",
        "Notas recentes": " | ".join(patient.recent_notes) or "Sem notas",
    }
    rows_html = "".join(
        f'<div class="patient-line"><span>{safe_text(label)}</span><span>{safe_text(value)}</span></div>'
        for label, value in rows.items()
    )
    st.markdown(
        f"""
        <div class="patient-card">
            <div class="patient-header">
                <div>
                    <div class="patient-name">{safe_text(patient.name)}</div>
                    <div class="patient-id">{safe_text(patient.id)}</div>
                </div>
                <span class="status-pill status-ok">{safe_text(patient.age)} anos</span>
            </div>
            <div class="care-chip-row">{chips}</div>
            {rows_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_status(response: AssistantResponse) -> None:
    status = response.status
    label = STATUS_LABELS.get(status, status)
    css_class = STATUS_CLASSES.get(status, "status-blocked")
    st.markdown(
        f'<span class="status-pill {safe_text(css_class)}">{safe_text(label)}</span>',
        unsafe_allow_html=True,
    )


def render_timeline(steps: list[str]) -> None:
    if not steps:
        st.caption("Fluxo sem etapas registradas.")
        return
    items = "".join(
        f'<span class="timeline-step">{index}. {safe_text(STEP_LABELS.get(step, step))}</span>'
        for index, step in enumerate(steps, start=1)
    )
    st.markdown(f'<div class="timeline">{items}</div>', unsafe_allow_html=True)


def render_sources(response: AssistantResponse) -> None:
    st.markdown('<div class="section-title">Protocolos recuperados</div>', unsafe_allow_html=True)
    if not response.sources:
        st.warning("Nenhuma fonte foi recuperada para esta consulta.")
        return

    for source in response.sources:
        score = f"score {source.score:.2f}" if source.score else "score indisponivel"
        st.markdown(
            f"""
            <div class="source-card">
                <div class="source-title">#{safe_text(source.rank or '-')} {safe_text(source.title)}</div>
                <div class="source-meta">{safe_text(score)} · {safe_text(source.path)}</div>
                <div>{safe_text(source.excerpt)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_audit(events: list[dict[str, Any]]) -> None:
    st.markdown('<div class="section-title">Atividade recente</div>', unsafe_allow_html=True)
    if not events:
        st.caption("Nenhum evento de auditoria registrado ainda.")
        return

    for event in reversed(events[-6:]):
        created_at = event_created_at(event)
        timestamp = created_at.strftime("%d/%m/%Y %H:%M") if created_at else "sem data"
        if event.get("type") == "interaction":
            response = event.get("response", {})
            request = event.get("request", {})
            audit_id = response.get("audit_id", "-") if isinstance(response, dict) else "-"
            status = response.get("status", "-") if isinstance(response, dict) else "-"
            question = request.get("question", "Consulta sem pergunta") if isinstance(request, dict) else "-"
            st.markdown(
                f"""
                <div class="audit-row">
                    <strong>{safe_text(audit_id)}</strong> · <small>{safe_text(timestamp)} · {safe_text(STATUS_LABELS.get(status, status))}</small><br>
                    <small>{safe_text(question[:150])}</small>
                </div>
                """,
                unsafe_allow_html=True,
            )
        elif event.get("type") == "validation":
            decision = event.get("decision", {})
            audit_id = decision.get("audit_id", "-") if isinstance(decision, dict) else "-"
            value = decision.get("decision", "-") if isinstance(decision, dict) else "-"
            st.markdown(
                f"""
                <div class="audit-row">
                    <strong>{safe_text(audit_id)}</strong> · <small>{safe_text(timestamp)} · validacao {safe_text(value)}</small>
                </div>
                """,
                unsafe_allow_html=True,
            )


def build_question_history(
    events: list[dict[str, Any]],
    chat_messages: list[dict[str, Any]],
    limit: int = 12,
) -> list[dict[str, str]]:
    history: list[dict[str, str]] = []
    audited_questions: set[str] = set()

    for event in reversed(events):
        if event.get("type") != "interaction":
            continue
        request = event.get("request", {})
        response = event.get("response", {})
        if not isinstance(request, dict) or not isinstance(response, dict):
            continue
        question = str(request.get("question", "")).strip()
        if not question:
            continue
        audited_questions.add(question.casefold())
        created_at = event_created_at(event)
        timestamp = created_at.strftime("%d/%m/%Y %H:%M") if created_at else "sem data"
        status = str(response.get("status", "-"))
        audit_id = str(response.get("audit_id", "-"))
        history.append(
            {
                "question": question,
                "meta": f"{timestamp} · {STATUS_LABELS.get(status, status)} · {audit_id}",
            }
        )
        if len(history) >= limit:
            return history

    for message in reversed(chat_messages):
        if message.get("role") != "user":
            continue
        question = str(message.get("content", "")).strip()
        if not question:
            continue
        key = question.casefold()
        if key in audited_questions:
            continue
        history.append({"question": question, "meta": "Sessao atual · ainda sem auditoria"})
        if len(history) >= limit:
            break

    return history


def render_question_history(history: list[dict[str, str]]) -> None:
    if not history:
        st.markdown(
            """
            <div class="verify-card">
                <div class="section-title">Historico de perguntas</div>
                <div class="muted">Nenhuma pergunta registrada ainda.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    items = "".join(
        f"""
        <div class="history-item">
            <div class="history-meta">{safe_text(item["meta"])}</div>
            <div class="history-question">{format_chat_text(item["question"])}</div>
        </div>
        """
        for item in history
    )
    st.markdown(
        f"""
        <div class="verify-card">
            <div class="section-title">Historico de perguntas</div>
            <div class="history-list">{items}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_last_response_summary(response: AssistantResponse | None) -> None:
    if not response:
        st.markdown(
            """
            <div class="verify-card">
                <div class="section-title">Ultima consulta</div>
                <div class="muted">Execute uma consulta na tela de Atendimento para ver os detalhes.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    latency = st.session_state.get("last_latency")
    latency_text = f"{latency:.2f}s" if isinstance(latency, float) else "indisponivel"
    flags = ", ".join(response.safety_flags) if response.safety_flags else "nenhuma flag adicional"
    status_label = STATUS_LABELS.get(response.status, response.status)
    validation_label = "Obrigatoria" if response.requires_human_validation else "Opcional"
    st.markdown(
        f"""
        <div class="verify-card">
            <div class="section-title">Ultima consulta</div>
            <span class="status-pill {safe_text(STATUS_CLASSES.get(response.status, "status-blocked"))}">
                {safe_text(status_label)}
            </span>
            <div class="detail-grid">
                <div class="detail-card">
                    <div class="detail-label">Fontes</div>
                    <div class="detail-value">{safe_text(len(response.sources))}</div>
                </div>
                <div class="detail-card">
                    <div class="detail-label">Tempo</div>
                    <div class="detail-value">{safe_text(latency_text)}</div>
                </div>
                <div class="detail-card">
                    <div class="detail-label">Validacao</div>
                    <div class="detail-value">{safe_text(validation_label)}</div>
                </div>
            </div>
            <div class="history-meta" style="margin-top:.75rem;">
                Audit ID: {safe_text(response.audit_id)} · Flags: {safe_text(flags)}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_chat_messages(messages: list[dict[str, Any]]) -> None:
    if not messages:
        st.caption("Descreva o caso ou pergunte qual protocolo consultar.")
        return

    for message in messages:
        role = "user" if message.get("role") == "user" else "assistant"
        content = str(message.get("content", ""))
        if role == "user":
            st.markdown(
                f'<div class="chat-line"><strong>Medico:</strong> {format_chat_text(content)}</div>',
                unsafe_allow_html=True,
            )
        else:
            status = str(message.get("status", ""))
            label = STATUS_LABELS.get(status, status) if status else "Resposta"
            st.markdown(
                (
                    f'<div class="chat-line"><strong>Assistente ({safe_text(label)}):</strong> '
                    f"{format_chat_text(content)}</div>"
                ),
                unsafe_allow_html=True,
            )


def submit_validation(response: AssistantResponse, clinician_id: str, decision: str, reason: str | None = None) -> None:
    settings = get_settings()
    save_validation(
        ValidationDecision(
            audit_id=response.audit_id,
            decision=decision,  # type: ignore[arg-type]
            reviewer_id=clinician_id,
            reason=reason,
        ),
        settings,
    )
    st.session_state["validation_notice"] = decision


def is_model_loaded() -> bool:
    if hasattr(model_runtime, "is_generator_loaded"):
        return bool(model_runtime.is_generator_loaded())
    loader = getattr(model_runtime, "_load_generator", None)
    if loader and hasattr(loader, "cache_info"):
        return bool(loader.cache_info().currsize)
    return False


def preload_model(settings: Any) -> None:
    if hasattr(model_runtime, "preload_generator"):
        model_runtime.preload_generator(settings)
        return
    if not settings.adapter_path.exists():
        raise model_runtime.ModelGenerationError(f"Adapter LoRA nao encontrado em {settings.adapter_path}.")
    model_runtime._load_generator(settings.model_base, str(settings.adapter_path))


def unload_model() -> None:
    if hasattr(model_runtime, "unload_generator"):
        model_runtime.unload_generator()
        return
    loader = getattr(model_runtime, "_load_generator", None)
    if loader and hasattr(loader, "cache_clear"):
        loader.cache_clear()


inject_css()
settings = get_settings()
patients = cached_patients(str(settings.patient_db_path))
events = load_audit(str(settings.audit_log_path), limit=200)
model_mode = "LoRA habilitado" if settings.enable_model_generation else "Resposta deterministica"
st.session_state.setdefault("chat_messages", [])
st.session_state.setdefault("use_model_generation", settings.enable_model_generation and is_model_loaded())
metrics = build_metrics(
    events,
    protocol_count=cached_protocol_count(str(settings.protocols_path)),
    patient_count=len(patients),
)

with st.sidebar:
    st.markdown("### Console")
    st.caption("Ambiente de apoio clinico demonstrativo")
    page_mode = st.radio("Tela", ["Atendimento", "Verificacao"], label_visibility="collapsed")
    st.divider()
    st.markdown("### Contexto")
    patient_options = [""] + sorted(patients)
    patient_id = st.selectbox("Paciente simulado", patient_options, format_func=lambda value: value or "Sem paciente")
    clinician_id = st.text_input("Medico responsavel", "demo-medico")
    st.divider()
    st.markdown("### Motor IA")
    generator_loaded = is_model_loaded()
    if st.session_state["use_model_generation"] and generator_loaded:
        st.caption("Modelo carregado em memoria")
    elif st.session_state["use_model_generation"]:
        st.caption("Modelo habilitado; sera carregado na proxima consulta")
    else:
        st.caption("Resposta deterministica")
    st.caption(f"Base: {settings.model_base}")
    st.caption(f"Protocolos: {metrics['protocol_count']}")
    load_cols = st.columns(2)
    with load_cols[0]:
        load_label = "Modelo carregado" if generator_loaded and st.session_state["use_model_generation"] else "Carregar modelo"
        load_model = st.button(
            load_label,
            type="primary",
            use_container_width=True,
        )
    with load_cols[1]:
        unload_clicked = st.button(
            "Desligar",
            use_container_width=True,
            disabled=not generator_loaded and not st.session_state["use_model_generation"],
        )

    if load_model:
        if generator_loaded:
            st.session_state["use_model_generation"] = True
            st.success("Modelo ja esta carregado.")
            st.rerun()
        else:
            try:
                with st.spinner("Carregando modelo LoRA..."):
                    preload_model(settings)
                st.session_state["use_model_generation"] = True
                st.success("Modelo carregado.")
                st.rerun()
            except model_runtime.ModelGenerationError as exc:
                st.session_state["use_model_generation"] = False
                st.error(str(exc))
            except Exception as exc:
                st.session_state["use_model_generation"] = False
                st.error(f"Falha ao carregar o modelo: {exc}")

    if unload_clicked:
        unload_model()
        st.session_state["use_model_generation"] = False
        st.success("Modelo desligado.")
        st.rerun()
    st.divider()
    st.markdown("### Governanca")
    st.caption("Validacao humana obrigatoria")
    st.caption(f"Auditoria: {settings.audit_log_path.relative_to(ROOT)}")

runtime_settings = replace(
    settings,
    enable_model_generation=bool(st.session_state["use_model_generation"]),
)
if st.session_state["use_model_generation"] and is_model_loaded():
    model_mode = "Modelo LoRA carregado"
elif st.session_state["use_model_generation"]:
    model_mode = "Modelo LoRA habilitado"
else:
    model_mode = "Resposta deterministica"

if page_mode == "Atendimento":
    page_title = "Atendimento assistido"
    page_subtitle = (
        "Tela operacional para o medico consultar protocolos simulados, revisar a resposta "
        "e registrar a decisao humana sem excesso de informacao tecnica."
    )
else:
    page_title = "Verificacao e auditoria"
    page_subtitle = (
        "Area de revisao para conferir metricas, fluxo executado, fontes recuperadas, "
        "resposta bruta e eventos de auditoria."
    )

st.markdown(
    f"""
    <div class="shell-header">
        <div>
            <div class="brand-row">
                <div class="brand-mark">MA</div>
                <div>
                    <div class="brand-kicker">FIAP · Assistente medico inteligente</div>
                    <div class="brand-name">MedAssist Operations</div>
                </div>
            </div>
            <h1 class="header-title">{safe_text(page_title)}</h1>
            <div class="header-subtitle">{safe_text(page_subtitle)}</div>
        </div>
        <div class="header-status">
            <div>
                <div class="header-status-label">Modo de execucao</div>
                <div class="header-status-value">{safe_text(model_mode)}</div>
            </div>
            <div class="header-status-meta">
                {safe_text(metrics["patient_count"])} pacientes · {safe_text(metrics["protocol_count"])} protocolos
            </div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

response = st.session_state.get("last_response")

if page_mode == "Atendimento":
    left, right = st.columns([0.64, 0.36], gap="large")

    with left:
        with st.container(border=True):
            title_cols = st.columns([0.74, 0.26])
            with title_cols[0]:
                st.markdown('<div class="section-title">Chat clinico</div>', unsafe_allow_html=True)
            with title_cols[1]:
                if st.button("Limpar chat", use_container_width=True):
                    st.session_state["chat_messages"] = []
                    st.session_state.pop("last_response", None)
                    st.rerun()

            render_chat_messages(st.session_state["chat_messages"])

            with st.form("clinical_chat_form", clear_on_submit=True):
                user_prompt = st.text_area(
                    "Mensagem",
                    height=76,
                    placeholder="Digite a mensagem para o assistente clinico",
                    label_visibility="collapsed",
                )
                form_cols = st.columns([0.76, 0.24])
                with form_cols[0]:
                    st.caption("A resposta e apenas apoio. A decisao clinica permanece com o medico.")
                with form_cols[1]:
                    send_message = st.form_submit_button(
                        "Enviar",
                        type="primary",
                        use_container_width=True,
                    )

            if send_message:
                prompt = user_prompt.strip()
                if not prompt:
                    st.warning("Digite uma mensagem antes de enviar.")
                else:
                    st.session_state["chat_messages"].append({"role": "user", "content": prompt})
                    progress = st.progress(0, text="Preparando resposta...")
                    stages = [
                        (25, "Carregando contexto do paciente..."),
                        (50, "Buscando protocolos..."),
                        (75, "Gerando apoio clinico..."),
                        (92, "Aplicando guardrails..."),
                    ]
                    started = time.perf_counter()
                    with st.spinner("Executando fluxo de apoio..."):
                        for value, text in stages[:2]:
                            progress.progress(value, text=text)
                            time.sleep(0.12)
                        response = run_decision_flow(
                            AssistantRequest(
                                question=prompt,
                                patient_id=patient_id or None,
                                clinician_id=clinician_id,
                            ),
                            runtime_settings,
                        )
                        for value, text in stages[2:]:
                            progress.progress(value, text=text)
                            time.sleep(0.08)
                    progress.progress(100, text="Resposta pronta.")
                    st.session_state["last_response"] = response
                    st.session_state["last_latency"] = time.perf_counter() - started
                    st.session_state["chat_messages"].append(
                        {
                            "role": "assistant",
                            "content": response.response or response.answer,
                            "status": response.status,
                            "audit_id": response.audit_id,
                        }
                    )
                    time.sleep(0.2)
                    st.rerun()

    with right:
        render_patient(patients.get(patient_id) if patient_id else None)

    if response:
        st.write("")
        with st.container(border=True):
            st.markdown('<div class="section-title">Decisao humana</div>', unsafe_allow_html=True)
            validation_cols = st.columns([0.22, 0.22, 0.56])
            with validation_cols[0]:
                if st.button("Validar resposta", type="primary", use_container_width=True):
                    submit_validation(response, clinician_id, "validated")
                    st.rerun()
            with validation_cols[1]:
                if st.button("Rejeitar resposta", use_container_width=True):
                    submit_validation(response, clinician_id, "rejected", reason="Rejeitada na demo.")
                    st.rerun()
            with validation_cols[2]:
                notice = st.session_state.pop("validation_notice", None)
                if notice == "validated":
                    st.success("Validacao registrada.")
                elif notice == "rejected":
                    st.warning("Rejeicao registrada.")
                else:
                    st.caption("A validacao vale para a ultima resposta do chat.")

else:
    metric_cols = st.columns(6)
    with metric_cols[0]:
        render_metric("Consultas", metrics["interactions"], "interacoes auditadas", "blue")
    with metric_cols[1]:
        render_metric("Validacao", f'{metrics["validation_rate"]}%', "cobertura sobre consultas", "teal")
    with metric_cols[2]:
        render_metric("Alertas", metrics["urgent"], "casos com urgencia", "orange")
    with metric_cols[3]:
        render_metric("Bloqueios", metrics["blocked"], "guardrails acionados", "red")
    with metric_cols[4]:
        render_metric("Pacientes", metrics["patient_count"], "registros simulados", "slate")
    with metric_cols[5]:
        render_metric("Protocolos", metrics["protocol_count"], "documentos indexaveis", "blue")

    st.write("")
    question_history = build_question_history(events, st.session_state["chat_messages"])
    top_left, top_right = st.columns([0.56, 0.44], gap="large")
    with top_left:
        render_question_history(question_history)
    with top_right:
        render_last_response_summary(response)

    if response:
        detail_left, detail_right = st.columns([0.5, 0.5], gap="large")
        with detail_left:
            with st.container(border=True):
                st.markdown('<div class="section-title">Fluxo executado</div>', unsafe_allow_html=True)
                render_timeline(response.graph_steps)

            with st.container(border=True):
                st.markdown('<div class="section-title">Resposta bruta do modelo</div>', unsafe_allow_html=True)
                st.write(response.raw_response or "Sem resposta bruta registrada.")
        with detail_right:
            with st.container(border=True):
                render_sources(response)

    st.write("")
    bottom_left, bottom_right = st.columns([0.58, 0.42], gap="large")
    with bottom_left:
        with st.container(border=True):
            render_audit(events)
    with bottom_right:
        with st.container(border=True):
            st.markdown('<div class="section-title">Distribuicao operacional</div>', unsafe_allow_html=True)
            st.bar_chart(
                {
                    "consultas": {
                        "ok": metrics["ok"],
                        "alerta urgente": metrics["urgent"],
                        "bloqueado": metrics["blocked"],
                    }
                }
            )
            validation_cols = st.columns(2)
            validation_cols[0].metric("Validadas", metrics["validated"])
            validation_cols[1].metric("Rejeitadas", metrics["rejected"])
