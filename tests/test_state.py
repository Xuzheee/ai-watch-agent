from ai_watch_agent.state import empty_state


def test_empty_state_has_expected_defaults():
    state = empty_state(thread_id="demo")

    assert state["thread_id"] == "demo"
    assert state["messages"] == []
    assert state["tracking_targets"] == []
    assert state["query_plan"] == []
    assert state["raw_items"] == []
    assert state["cleaned_items"] == []
    assert state["classified_items"] == []
    assert state["evidence_groups"] == []
    assert state["report"] == ""
    assert state["report_quality_score"] == 0.0
    assert state["errors"] == []
