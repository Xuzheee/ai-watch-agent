from datetime import datetime, timezone

from ai_watch_agent.models import ClassifiedItem, EvidenceGroup
from ai_watch_agent.nodes.evidence_aggregator import (
    aggregate_evidence,
    classify_item,
    classifier_node,
    evidence_aggregator_node,
)


def _source(
    content: str,
    *,
    source_id: str = "s_1",
    product_name: str = "Claude",
    source_type: str = "community",
    platform: str = "reddit",
    url: str = "https://example.com/source",
) -> dict:
    return {
        "source_id": source_id,
        "product_name": product_name,
        "platform": platform,
        "source_type": source_type,
        "url": url,
        "title": "Claude source",
        "author": "user",
        "published_at": None,
        "collected_at": datetime.now(timezone.utc),
        "content": content,
        "raw_content": content,
        "engagement": {"upvotes": 20, "comments": 5},
        "language": "en",
        "query_id": "q_1",
    }


def test_classify_item_detects_pricing_topic_and_mixed_sentiment():
    classified = classify_item(_source("Claude is powerful but expensive for teams."))

    assert "pricing" in classified["topics"]
    assert classified["sentiment"] == "mixed"
    assert classified["is_noise"] is False
    assert ClassifiedItem(**classified)


def test_classify_item_marks_short_content_as_noise():
    classified = classify_item(_source("too short"))

    assert classified["is_noise"] is True
    assert classified["noise_reason"] == "content_too_short"


def test_aggregate_evidence_groups_by_product_and_primary_topic():
    classified = [
        classify_item(_source("Claude pricing is expensive but useful.", source_id="s_1")),
        classify_item(_source("Claude cost discussion mentions pricing concerns.", source_id="s_2")),
    ]

    groups = aggregate_evidence(classified)

    assert len(groups) == 1
    assert groups[0]["product_name"] == "Claude"
    assert groups[0]["topic"] == "pricing"
    assert groups[0]["source_count"] == 2
    assert groups[0]["should_include_in_report"] is True
    assert EvidenceGroup(**groups[0])


def test_aggregate_evidence_skips_noise_items():
    groups = aggregate_evidence([classify_item(_source("short", source_id="s_1"))])

    assert groups == []


def test_classifier_and_aggregator_nodes_return_expected_keys():
    state = {
        "cleaned_items": [
            _source("Claude release update is useful.", source_id="s_1", source_type="official", platform="web")
        ]
    }

    classified_result = classifier_node(state)
    grouped_result = evidence_aggregator_node(classified_result)

    assert list(classified_result.keys()) == ["classified_items"]
    assert list(grouped_result.keys()) == ["evidence_groups"]
    assert grouped_result["evidence_groups"][0]["topic"] == "release"
