from __future__ import annotations

from ai_watch_agent.models import QueryPlan, stable_id, utc_now
from ai_watch_agent.nodes.target_manager import active_target_names


PURPOSES_BY_SCOPE = {
    "full": ["product_info", "community", "benchmark", "release", "risk"],
    "community": ["community", "risk"],
    "release": ["product_info", "release"],
}

QUERY_TEMPLATES = {
    "product_info": "{product} official product information features",
    "community": "{product} community discussion user feedback",
    "benchmark": "{product} benchmark performance comparison",
    "release": "{product} release notes latest update",
    "risk": "{product} risk issue controversy complaint",
}

SOURCE_BY_PURPOSE = {
    "product_info": "web",
    "community": "reddit",
    "benchmark": "web",
    "release": "official_blog",
    "risk": "web",
}


def create_query_plan(product_names: list[str], report_scope: str = "full") -> list[dict]:
    purposes = PURPOSES_BY_SCOPE.get(report_scope, PURPOSES_BY_SCOPE["full"])
    plans: list[dict] = []

    for product_name in product_names:
        clean_name = product_name.strip()
        if not clean_name:
            continue
        for purpose in purposes:
            query = QUERY_TEMPLATES[purpose].format(product=clean_name)
            query_id = stable_id("query", f"{clean_name}:{report_scope}:{purpose}")
            plan = QueryPlan(
                query_id=query_id,
                product_name=clean_name,
                source=SOURCE_BY_PURPOSE[purpose],
                query=query,
                purpose=purpose,
                created_at=utc_now(),
            )
            plans.append(plan.model_dump())

    return plans


def query_planner_node(state: dict) -> dict:
    intent = state.get("user_intent", {})
    return {
        "query_plan": create_query_plan(
            product_names=active_target_names(state.get("tracking_targets", [])),
            report_scope=intent.get("report_scope", "full"),
        )
    }
