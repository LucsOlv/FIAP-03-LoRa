from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Literal

def Field(default_factory=None):  # type: ignore[no-untyped-def]
    return field(default_factory=default_factory)


class _CompatModel:
    def model_dump(self, mode: str = "python") -> dict:
        data = asdict(self)
        if mode == "json":
            return _to_jsonable(data)
        return data


def _to_jsonable(value):  # type: ignore[no-untyped-def]
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, list):
        return [_to_jsonable(item) for item in value]
    if isinstance(value, dict):
        return {key: _to_jsonable(item) for key, item in value.items()}
    return value


@dataclass
class Source(_CompatModel):
    title: str
    path: str
    excerpt: str
    score: float = 0.0
    rank: int = 0


@dataclass
class Patient(_CompatModel):
    id: str
    name: str
    age: int
    conditions: list[str] = Field(default_factory=list)
    allergies: list[str] = Field(default_factory=list)
    pending_exams: list[str] = Field(default_factory=list)
    recent_notes: list[str] = Field(default_factory=list)


@dataclass
class AssistantRequest(_CompatModel):
    question: str
    patient_id: str | None = None
    clinician_id: str = "demo-medico"


@dataclass
class AssistantResponse(_CompatModel):
    audit_id: str
    answer: str
    raw_response: str = ""
    response: str = ""
    sources: list[Source] = Field(default_factory=list)
    safety_flags: list[str] = Field(default_factory=list)
    graph_steps: list[str] = Field(default_factory=list)
    requires_human_validation: bool = True
    status: Literal["ok", "blocked", "urgent_alert"] = "ok"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class ValidationDecision(_CompatModel):
    audit_id: str
    decision: Literal["validated", "rejected"]
    reviewer_id: str
    reason: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
