from ai_watch_agent.nodes.query_planner import create_query_plan, query_planner_node
from ai_watch_agent.nodes.target_manager import apply_target_changes


def test_create_full_query_plan_for_each_product():
    plans = create_query_plan(["Claude"], report_scope="full")

    assert [plan["purpose"] for plan in plans] == [
        "product_info",
        "community",
        "benchmark",
        "release",
        "risk",
    ]
    assert {plan["product_name"] for plan in plans} == {"Claude"}


def test_community_scope_creates_community_and_risk_queries():
    plans = create_query_plan(["Claude"], report_scope="community")

    assert [plan["purpose"] for plan in plans] == ["community", "risk"]


def test_release_scope_creates_product_info_and_release_queries():
    plans = create_query_plan(["Claude"], report_scope="release")

    assert [plan["purpose"] for plan in plans] == ["product_info", "release"]


def test_query_ids_are_unique_and_stable():
    first = create_query_plan(["Claude", "GPT-4o"], report_scope="full")
    second = create_query_plan(["Claude", "GPT-4o"], report_scope="full")

    first_ids = [plan["query_id"] for plan in first]
    second_ids = [plan["query_id"] for plan in second]
    assert len(first_ids) == len(set(first_ids))
    assert first_ids == second_ids


def test_query_planner_node_uses_active_targets_and_report_scope():
    targets = apply_target_changes([], add=["Claude", "Gemini"], remove=[])
    targets = apply_target_changes(targets, add=[], remove=["Claude"])
    state = {
        "tracking_targets": targets,
        "user_intent": {"report_scope": "community"},
    }

    result = query_planner_node(state)

    assert list(result.keys()) == ["query_plan"]
    assert {plan["product_name"] for plan in result["query_plan"]} == {"Gemini"}
    assert [plan["purpose"] for plan in result["query_plan"]] == ["community", "risk"]
