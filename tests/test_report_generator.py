from ai_watch_agent.nodes.report_generator import generate_report, report_generator_node
from ai_watch_agent.nodes.target_manager import apply_target_changes


def _pricing_group() -> dict:
    return {
        "evidence_group_id": "eg_1",
        "product_name": "Claude",
        "topic": "pricing",
        "claim": "Claude has pricing related discussion across 2 source(s).",
        "sentiment": "mixed",
        "source_ids": ["s_1", "s_2"],
        "source_count": 2,
        "source_types": ["community"],
        "representative_sources": [
            {
                "platform": "reddit",
                "source_type": "community",
                "title": "Claude pricing",
                "url": "https://example.com/claude-pricing",
                "summary": "Users discuss Claude pricing.",
            }
        ],
        "credibility_score": 0.7,
        "confidence_level": "medium_high",
        "first_seen_at": None,
        "latest_seen_at": None,
        "should_include_in_report": True,
    }


def test_generate_report_contains_product_sections_and_evidence():
    report = generate_report(targets=["Claude"], evidence_groups=[_pricing_group()], errors=[])

    assert "## Claude 舆情报告" in report
    assert "### 产品概览" in report
    assert "### 发布动态" in report
    assert "### 社区讨论热点" in report
    assert "### 评测 & 横向比较" in report
    assert "### 值得关注" in report
    assert "Claude has pricing related discussion" in report
    assert "可信度：medium_high" in report
    assert "https://example.com/claude-pricing" in report


def test_generate_report_includes_errors():
    report = generate_report(
        targets=["Claude"],
        evidence_groups=[],
        errors=[{"node": "collector", "message": "timeout"}],
    )

    assert "## 数据源异常说明" in report
    assert "- collector: timeout" in report


def test_report_generator_node_uses_active_target_names_and_sets_quality_score():
    targets = apply_target_changes([], add=["Claude", "Gemini"], remove=[])
    targets = apply_target_changes(targets, add=[], remove=["Gemini"])
    result = report_generator_node(
        {
            "tracking_targets": targets,
            "evidence_groups": [_pricing_group()],
            "errors": [],
        }
    )

    assert "## Claude 舆情报告" in result["report"]
    assert "## Gemini 舆情报告" not in result["report"]
    assert result["report_quality_score"] > 0
