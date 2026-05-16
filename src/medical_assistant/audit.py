from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, is_dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    from pydantic import BaseModel
except Exception:
    BaseModel = ()  # type: ignore[assignment]


def make_audit_id(question: str, clinician_id: str) -> str:
    now = datetime.now(timezone.utc).isoformat()
    payload = f"{now}:{clinician_id}:{question}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()[:16]


def _json_default(value: Any) -> Any:
    if BaseModel and isinstance(value, BaseModel):
        return value.model_dump(mode="json")
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")
    if is_dataclass(value):
        return asdict(value)
    if isinstance(value, datetime):
        return value.isoformat()
    return str(value)


def append_audit(path: Path, event: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fp:
        fp.write(json.dumps(event, ensure_ascii=False, default=_json_default) + "\n")


def _event_audit_id(event: dict[str, Any]) -> str | None:
    response = event.get("response")
    if isinstance(response, dict) and response.get("audit_id"):
        return str(response["audit_id"])
    decision = event.get("decision")
    if isinstance(decision, dict) and decision.get("audit_id"):
        return str(decision["audit_id"])
    return None


def list_audit_events(
    path: Path,
    event_type: str | None = None,
    audit_id: str | None = None,
    limit: int | None = None,
) -> list[dict[str, Any]]:
    if not path.exists():
        return []

    events: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        event = json.loads(line)
        if event_type and event.get("type") != event_type:
            continue
        if audit_id and _event_audit_id(event) != audit_id:
            continue
        events.append(event)

    if limit is not None and limit >= 0:
        return events[-limit:]
    return events
