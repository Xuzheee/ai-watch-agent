from ai_watch_agent.graph import build_graph, run_turn
from ai_watch_agent.state import empty_state


def test_run_turn_add_target_then_generate_report():
    state = empty_state(thread_id="test")

    state = run_turn(state, "帮我追踪 Claude 和 Gemini")

    assert [target["canonical_name"] for target in state["tracking_targets"]] == ["Claude", "Gemini"]
    assert state["report"] == ""

    state = run_turn(state, "生成完整报告")

    assert "## Claude 舆情报告" in state["report"]
    assert state["evidence_groups"]
    assert state["report_quality_score"] > 0


def test_build_graph_compiles_and_runs_target_only_route():
    graph = build_graph()
    state = empty_state(thread_id="graph-test")
    state["messages"].append({"role": "user", "content": "帮我追踪 Claude"})

    result = graph.invoke(state)

    assert [target["canonical_name"] for target in result["tracking_targets"]] == ["Claude"]
    assert result["query_plan"] == []
    assert result["report"] == ""
