from datetime import datetime, timezone

import pytest

from ai_watch_agent.models import (
    ClassifiedItem,
    EvidenceGroup,
    QueryPlan,
    SourceItem,
    TrackingTarget,
)


def test_tracking_target_defaults_are_explicit():
    target = TrackingTarget.new("Claude")

    assert target.canonical_name == "Claude"
    assert target.aliases == []
    assert target.category == "unknown"
    assert target.status == "active"
    assert target.target_id.startswith("target_")


def test_tracking_target_rejects_blank_name():
    with pytest.raises(ValueError):
        TrackingTarget.new("   ")


def test_query_plan_accepts_known_sources_and_purposes():
    plan = QueryPlan(
        query_id="q_1",
        product_name="Claude",
        source="reddit",
        query="Claude discussion experience review",
        purpose="community",
        created_at=datetime.now(timezone.utc),
    )

    assert plan.max_results == 20
    assert plan.priority == "medium"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("product_name", "   "),
        ("query", "   "),
        ("max_results", 0),
    ],
)
def test_query_plan_rejects_invalid_values(field, value):
    data = {
        "query_id": "q_1",
        "product_name": "Claude",
        "source": "reddit",
        "query": "Claude discussion experience review",
        "purpose": "community",
        "created_at": datetime.now(timezone.utc),
    }
    data[field] = value

    with pytest.raises(ValueError):
        QueryPlan(**data)


def test_source_item_has_required_content_fields():
    item = SourceItem(
        source_id="s_1",
        product_name="Claude",
        platform="reddit",
        source_type="community",
        url="https://reddit.com/example",
        title="Claude discussion",
        author="user",
        published_at=None,
        collected_at=datetime.now(timezone.utc),
        content="Users discuss Claude pricing.",
        raw_content=None,
        engagement={"upvotes": 10},
        language="en",
        query_id="q_1",
    )

    assert item.platform == "reddit"
    assert item.content.startswith("Users discuss")


@pytest.mark.parametrize("field", ["product_name", "content"])
def test_source_item_rejects_blank_text_fields(field):
    data = {
        "source_id": "s_1",
        "product_name": "Claude",
        "platform": "reddit",
        "source_type": "community",
        "url": "https://reddit.com/example",
        "title": "Claude discussion",
        "author": "user",
        "published_at": None,
        "collected_at": datetime.now(timezone.utc),
        "content": "Users discuss Claude pricing.",
        "raw_content": None,
        "engagement": {"upvotes": 10},
        "language": "en",
        "query_id": "q_1",
    }
    data[field] = "   "

    with pytest.raises(ValueError):
        SourceItem(**data)


def test_classified_item_extends_source_item():
    item = ClassifiedItem(
        source_id="s_1",
        product_name="Claude",
        platform="reddit",
        source_type="community",
        url="https://reddit.com/example",
        title="Claude discussion",
        author="user",
        published_at=None,
        collected_at=datetime.now(timezone.utc),
        content="Claude is good but expensive.",
        raw_content=None,
        engagement={"upvotes": 10},
        language="en",
        query_id="q_1",
        topics=["pricing"],
        sentiment="mixed",
        sentiment_score=0.1,
        relevance_score=0.9,
        credibility_score=0.6,
        is_noise=False,
        noise_reason=None,
    )

    assert item.topics == ["pricing"]
    assert item.credibility_score == 0.6


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("sentiment_score", -1.1),
        ("sentiment_score", 1.1),
        ("relevance_score", -0.1),
        ("relevance_score", 1.1),
        ("credibility_score", -0.1),
        ("credibility_score", 1.1),
    ],
)
def test_classified_item_rejects_scores_outside_bounds(field, value):
    data = {
        "source_id": "s_1",
        "product_name": "Claude",
        "platform": "reddit",
        "source_type": "community",
        "url": "https://reddit.com/example",
        "title": "Claude discussion",
        "author": "user",
        "published_at": None,
        "collected_at": datetime.now(timezone.utc),
        "content": "Claude is good but expensive.",
        "raw_content": None,
        "engagement": {"upvotes": 10},
        "language": "en",
        "query_id": "q_1",
        "topics": ["pricing"],
        "sentiment": "mixed",
        "sentiment_score": 0.1,
        "relevance_score": 0.9,
        "credibility_score": 0.6,
        "is_noise": False,
        "noise_reason": None,
    }
    data[field] = value

    with pytest.raises(ValueError):
        ClassifiedItem(**data)


def test_evidence_group_include_flag_is_explicit():
    group = EvidenceGroup(
        evidence_group_id="eg_1",
        product_name="Claude",
        topic="pricing",
        claim="Claude pricing receives mixed community feedback.",
        sentiment="mixed",
        source_ids=["s_1"],
        source_count=1,
        source_types=["community"],
        representative_sources=[],
        credibility_score=0.62,
        confidence_level="medium_high",
        first_seen_at=None,
        latest_seen_at=None,
        should_include_in_report=True,
    )

    assert group.should_include_in_report is True


@pytest.mark.parametrize("field", ["product_name", "topic", "claim"])
def test_evidence_group_rejects_blank_text_fields(field):
    data = {
        "evidence_group_id": "eg_1",
        "product_name": "Claude",
        "topic": "pricing",
        "claim": "Claude pricing receives mixed community feedback.",
        "sentiment": "mixed",
        "source_ids": ["s_1"],
        "source_count": 1,
        "source_types": ["community"],
        "representative_sources": [],
        "credibility_score": 0.62,
        "confidence_level": "medium_high",
        "first_seen_at": None,
        "latest_seen_at": None,
        "should_include_in_report": True,
    }
    data[field] = "   "

    with pytest.raises(ValueError):
        EvidenceGroup(**data)


@pytest.mark.parametrize("field", ["source_ids", "source_types"])
def test_evidence_group_rejects_empty_source_lists(field):
    data = {
        "evidence_group_id": "eg_1",
        "product_name": "Claude",
        "topic": "pricing",
        "claim": "Claude pricing receives mixed community feedback.",
        "sentiment": "mixed",
        "source_ids": ["s_1"],
        "source_count": 1,
        "source_types": ["community"],
        "representative_sources": [],
        "credibility_score": 0.62,
        "confidence_level": "medium_high",
        "first_seen_at": None,
        "latest_seen_at": None,
        "should_include_in_report": True,
    }
    data[field] = []

    with pytest.raises(ValueError):
        EvidenceGroup(**data)


@pytest.mark.parametrize("source_count", [0, -1])
def test_evidence_group_rejects_non_positive_source_count(source_count):
    data = {
        "evidence_group_id": "eg_1",
        "product_name": "Claude",
        "topic": "pricing",
        "claim": "Claude pricing receives mixed community feedback.",
        "sentiment": "mixed",
        "source_ids": ["s_1"],
        "source_count": source_count,
        "source_types": ["community"],
        "representative_sources": [],
        "credibility_score": 0.62,
        "confidence_level": "medium_high",
        "first_seen_at": None,
        "latest_seen_at": None,
        "should_include_in_report": True,
    }

    with pytest.raises(ValueError):
        EvidenceGroup(**data)


@pytest.mark.parametrize("credibility_score", [-0.1, 1.1])
def test_evidence_group_rejects_credibility_score_outside_bounds(credibility_score):
    data = {
        "evidence_group_id": "eg_1",
        "product_name": "Claude",
        "topic": "pricing",
        "claim": "Claude pricing receives mixed community feedback.",
        "sentiment": "mixed",
        "source_ids": ["s_1"],
        "source_count": 1,
        "source_types": ["community"],
        "representative_sources": [],
        "credibility_score": credibility_score,
        "confidence_level": "medium_high",
        "first_seen_at": None,
        "latest_seen_at": None,
        "should_include_in_report": True,
    }

    with pytest.raises(ValueError):
        EvidenceGroup(**data)
