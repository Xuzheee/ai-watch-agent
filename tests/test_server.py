from uuid import uuid4

from ai_watch_agent.server import turn_response


def test_turn_response_adds_targets_and_generates_report():
    thread_id = f"api-test-{uuid4().hex}"

    first = turn_response(thread_id, "帮我追踪 Claude 和 Gemini")

    assert first["active_targets"] == ["Claude", "Gemini"]
    assert first["report"] == ""

    second = turn_response(thread_id, "生成完整报告")

    assert second["active_targets"] == ["Claude", "Gemini"]
    assert "## Claude 舆情报告" in second["report"]
    assert "## Gemini 舆情报告" in second["report"]
    assert second["evidence_groups"]
