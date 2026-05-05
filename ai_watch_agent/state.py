from __future__ import annotations

import operator
from typing import Annotated, TypedDict


class AgentState(TypedDict):
    messages: Annotated[list, operator.add]
    thread_id: str
    user_intent: dict
    tracking_targets: list[dict]
    query_plan: list[dict]
    raw_items: Annotated[list[dict], operator.add]
    cleaned_items: list[dict]
    classified_items: list[dict]
    evidence_groups: list[dict]
    report: str
    report_quality_score: float
    errors: Annotated[list[dict], operator.add]


def empty_state(thread_id: str) -> AgentState:
    return {
        "messages": [],
        "thread_id": thread_id,
        "user_intent": {},
        "tracking_targets": [],
        "query_plan": [],
        "raw_items": [],
        "cleaned_items": [],
        "classified_items": [],
        "evidence_groups": [],
        "report": "",
        "report_quality_score": 0.0,
        "errors": [],
    }
