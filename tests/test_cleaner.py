from datetime import datetime, timezone

from ai_watch_agent.nodes.cleaner import MIN_CONTENT_LENGTH, clean_source_items, cleaner_node


def _item(source_id: str, url: str | None, content: str) -> dict:
    return {
        "source_id": source_id,
        "product_name": "Claude",
        "platform": "reddit",
        "source_type": "community",
        "url": url,
        "title": "Title",
        "author": "user",
        "published_at": None,
        "collected_at": datetime.now(timezone.utc),
        "content": content,
        "raw_content": content,
        "engagement": {},
        "language": "en",
        "query_id": "q_1",
    }


def test_clean_source_items_deduplicates_by_url():
    items = [
        _item("s_1", "https://example.com/a", "Claude discussion with useful context."),
        _item("s_2", "https://example.com/a", "Claude discussion with duplicated context."),
    ]

    cleaned = clean_source_items(items)

    assert len(cleaned) == 1
    assert cleaned[0]["source_id"] == "s_1"


def test_clean_source_items_deduplicates_by_exact_normalized_content():
    items = [
        _item("s_1", None, "Claude   discussion\nwith useful context."),
        _item("s_2", None, "Claude discussion with useful context."),
    ]

    cleaned = clean_source_items(items)

    assert len(cleaned) == 1
    assert cleaned[0]["source_id"] == "s_1"
    assert cleaned[0]["content"] == "Claude discussion with useful context."


def test_clean_source_items_drops_short_noise():
    items = [
        _item("s_1", "https://example.com/a", "x" * (MIN_CONTENT_LENGTH - 1)),
        _item("s_2", "https://example.com/b", "Claude discussion with useful context."),
    ]

    cleaned = clean_source_items(items)

    assert [item["source_id"] for item in cleaned] == ["s_2"]


def test_cleaner_node_returns_cleaned_items_key():
    result = cleaner_node({"raw_items": [_item("s_1", None, "Claude discussion with useful context.")]})

    assert list(result.keys()) == ["cleaned_items"]
    assert result["cleaned_items"][0]["source_id"] == "s_1"
