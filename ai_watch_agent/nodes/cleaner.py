from __future__ import annotations


MIN_CONTENT_LENGTH = 12


def _normalize_whitespace(value: object) -> str:
    return " ".join(str(value or "").split())


def clean_source_items(raw_items: list[dict]) -> list[dict]:
    seen_urls: set[str] = set()
    seen_content: set[str] = set()
    cleaned: list[dict] = []

    for item in raw_items:
        content = _normalize_whitespace(item.get("content"))
        if len(content) < MIN_CONTENT_LENGTH:
            continue

        url = item.get("url")
        if url and url in seen_urls:
            continue
        if content in seen_content:
            continue

        normalized = dict(item)
        normalized["content"] = content
        if url:
            seen_urls.add(url)
        seen_content.add(content)
        cleaned.append(normalized)

    return cleaned


def cleaner_node(state: dict) -> dict:
    return {"cleaned_items": clean_source_items(state.get("raw_items", []))}
