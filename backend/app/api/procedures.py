import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api", tags=["procedures"])

ROOT = Path(__file__).resolve().parents[3]
PROCEDURES_PATH = ROOT / "data" / "procedures" / "procedures.json"


class GuideRequest(BaseModel):
    query: str = Field(min_length=1)


@router.get("/procedures")
def list_procedures() -> list[dict[str, Any]]:
    return _load_procedures()


@router.get("/procedures/{procedure_id}")
def get_procedure(procedure_id: str) -> dict[str, Any]:
    for procedure in _load_procedures():
        if procedure["id"] == procedure_id:
            return procedure
    raise HTTPException(status_code=404, detail="procedure not found")


@router.post("/guide")
def guide(request: GuideRequest) -> dict[str, Any]:
    procedures = _load_procedures()
    matches = sorted(
        ((_match_score(request.query, procedure), procedure) for procedure in procedures),
        key=lambda item: item[0],
        reverse=True,
    )
    score, procedure = matches[0]
    if score <= 0:
        return {
            "matched": False,
            "answer": "当前导办库没有匹配到明确事项，可以尝试询问报到、缴费、宿舍、校园卡或校园网。",
            "procedure": None,
        }
    return {
        "matched": True,
        "answer": _format_procedure_answer(procedure),
        "procedure": procedure,
    }


def _load_procedures() -> list[dict[str, Any]]:
    if not PROCEDURES_PATH.exists():
        return []
    return json.loads(PROCEDURES_PATH.read_text(encoding="utf-8"))


def _match_score(query: str, procedure: dict[str, Any]) -> int:
    score = 0
    query_lower = query.lower()
    for field in ("name", "category", "target_user"):
        value = str(procedure.get(field, "")).lower()
        if value and value in query_lower:
            score += 3
    for keyword in procedure.get("keywords", []):
        if keyword.lower() in query_lower:
            score += 2
    return score


def _format_procedure_answer(procedure: dict[str, Any]) -> str:
    lines = [
        f"事项：{procedure['name']}",
        f"适用对象：{procedure['target_user']}",
        f"说明：{procedure['description']}",
        "",
        "办理步骤：",
    ]
    for step in procedure.get("steps", []):
        materials = "、".join(step.get("materials") or ["无特殊材料"])
        lines.append(f"{step['order']}. {step['title']}")
        lines.append(f"   地点：{step.get('location', '以官方通知为准')}")
        lines.append(f"   材料：{materials}")
        lines.append(f"   注意：{step.get('note', '以官方通知为准')}")
    lines.extend(["", f"参考依据：{procedure.get('source_hint', '学校官方通知')}"])
    return "\n".join(lines)
