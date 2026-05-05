from __future__ import annotations

from collections import defaultdict

from ai_watch_agent.models import ClassifiedItem, EvidenceGroup, stable_id


TOPIC_KEYWORDS = {
    "pricing": ["price", "pricing", "cost", "expensive", "cheap"],
    "performance": ["performance", "fast", "slow", "latency", "quality"],
    "release": ["release", "update", "updates", "announcement", "changelog"],
    "benchmark": ["benchmark", "score", "comparison", "compare", "vs"],
    "bug": ["bug", "issue", "issues", "error", "failure", "problem", "concern", "concerns"],
    "user_experience": ["experience", "usable", "usability", "workflow", "interface"],
}

POSITIVE_WORDS = {"good", "great", "useful", "powerful", "fast", "improved", "improvements", "positive"}
NEGATIVE_WORDS = {
    "bad",
    "expensive",
    "slow",
    "bug",
    "issue",
    "issues",
    "failure",
    "problem",
    "concern",
    "concerns",
    "negative",
}
SOURCE_AUTHORITY = {
    "official": 0.9,
    "benchmark": 0.75,
    "media": 0.65,
    "community": 0.6,
    "user_feedback": 0.45,
    "unknown": 0.3,
}


def classify_item(source_item: dict) -> dict:
    content = source_item.get("content", "")
    lower_content = content.lower()
    topics = [
        topic
        for topic, keywords in TOPIC_KEYWORDS.items()
        if any(keyword in lower_content for keyword in keywords)
    ] or ["general"]

    positive_hits = sum(1 for word in POSITIVE_WORDS if word in lower_content)
    negative_hits = sum(1 for word in NEGATIVE_WORDS if word in lower_content)
    if positive_hits and negative_hits:
        sentiment = "mixed"
        sentiment_score = 0.0
    elif positive_hits:
        sentiment = "positive"
        sentiment_score = 0.6
    elif negative_hits:
        sentiment = "negative"
        sentiment_score = -0.6
    else:
        sentiment = "neutral"
        sentiment_score = 0.0

    stripped_content = content.strip()
    is_noise = len(stripped_content) < 12
    source_type = source_item.get("source_type", "unknown")
    base_credibility = SOURCE_AUTHORITY.get(source_type, SOURCE_AUTHORITY["unknown"])
    classified = ClassifiedItem(
        **source_item,
        topics=topics,
        sentiment=sentiment,
        sentiment_score=sentiment_score,
        relevance_score=0.85 if topics != ["general"] else 0.55,
        credibility_score=round(min(1.0, base_credibility + min(len(content) / 500, 0.1)), 3),
        is_noise=is_noise,
        noise_reason="content_too_short" if is_noise else None,
    )
    return classified.model_dump()


def _confidence(score: float) -> str:
    if score >= 0.8:
        return "high"
    if score >= 0.6:
        return "medium_high"
    if score >= 0.4:
        return "medium"
    return "low"


def aggregate_evidence(classified_items: list[dict]) -> list[dict]:
    buckets: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for item in classified_items:
        if item.get("is_noise"):
            continue
        primary_topic = (item.get("topics") or ["general"])[0]
        buckets[(item["product_name"], primary_topic)].append(item)

    groups: list[dict] = []
    for (product_name, topic), items in buckets.items():
        source_ids = [item["source_id"] for item in items]
        source_types = sorted({item.get("source_type", "unknown") for item in items})
        avg_score = sum(item["credibility_score"] for item in items) / len(items)
        credibility_score = round(min(1.0, avg_score + (0.1 if len(items) >= 2 else 0.0)), 3)
        sentiments = {item["sentiment"] for item in items}
        sentiment = "mixed" if len(sentiments) > 1 else items[0]["sentiment"]
        group = EvidenceGroup(
            evidence_group_id=stable_id("evidence", f"{product_name}:{topic}:{','.join(source_ids)}"),
            product_name=product_name,
            topic=topic,
            claim=f"{product_name} has {topic.replace('_', ' ')} related discussion across {len(items)} source(s).",
            sentiment=sentiment,
            source_ids=source_ids,
            source_count=len(items),
            source_types=source_types,
            representative_sources=[
                {
                    "platform": item["platform"],
                    "source_type": item["source_type"],
                    "title": item.get("title"),
                    "url": item.get("url"),
                    "summary": item["content"][:180],
                }
                for item in items[:3]
            ],
            credibility_score=credibility_score,
            confidence_level=_confidence(credibility_score),
            first_seen_at=None,
            latest_seen_at=None,
            should_include_in_report=credibility_score >= 0.4,
        )
        groups.append(group.model_dump())

    return sorted(groups, key=lambda group: (group["product_name"], group["topic"]))


def classifier_node(state: dict) -> dict:
    return {"classified_items": [classify_item(item) for item in state.get("cleaned_items", [])]}


def evidence_aggregator_node(state: dict) -> dict:
    return {"evidence_groups": aggregate_evidence(state.get("classified_items", []))}
