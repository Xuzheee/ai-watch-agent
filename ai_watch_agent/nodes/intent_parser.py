from __future__ import annotations

import re


DEFAULT_INTENT = {
    "intent_type": "unknown",
    "targets_to_add": [],
    "targets_to_remove": [],
    "report_scope": "full",
}

COMMAND_WORDS = (
    "帮我",
    "请",
    "把",
    "也",
    "进去",
    "追踪",
    "跟踪",
    "关注",
    "添加",
    "加入",
    "加上",
    "去掉",
    "删除",
    "移除",
    "现在",
    "哪些",
    "产品",
)


def _base_intent(intent_type: str) -> dict:
    intent = dict(DEFAULT_INTENT)
    intent["intent_type"] = intent_type
    intent["targets_to_add"] = []
    intent["targets_to_remove"] = []
    return intent


def _clean_target(value: str) -> str:
    cleaned = value.strip(" \t\r\n，,。.!！?？；;：:")
    for word in COMMAND_WORDS:
        cleaned = cleaned.replace(word, " ")
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def _split_targets(value: str) -> list[str]:
    normalized = re.sub(r"\s*(?:和|与|、|,|，|/)\s*", "|", value)
    targets = []
    for part in normalized.split("|"):
        target = _clean_target(part)
        if target:
            targets.append(target)
    return targets


def _extract_between(text: str, start_words: tuple[str, ...], stop_words: tuple[str, ...]) -> str:
    start_matches = [
        match
        for word in start_words
        if (match := re.search(re.escape(word), text))
    ]
    if not start_matches:
        return ""

    start = min(start_matches, key=lambda match: match.start())
    segment = text[start.end():]
    stop_positions = [
        match.start()
        for word in stop_words
        if (match := re.search(re.escape(word), segment))
    ]
    if stop_positions:
        segment = segment[: min(stop_positions)]
    return segment


def _report_scope(text: str) -> str:
    if "社区" in text:
        return "community"
    if "发布" in text or "更新" in text:
        return "release"
    return "full"


def parse_intent(message: str) -> dict:
    text = message.strip()

    if "哪些" in text and ("追踪" in text or "跟踪" in text or "关注" in text):
        return _base_intent("list_targets")

    if "报告" in text:
        intent = _base_intent("full_report")
        intent["report_scope"] = _report_scope(text)
        return intent

    add_text = _extract_between(
        text,
        ("追踪", "跟踪", "关注", "添加", "加入", "加上"),
        ("去掉", "删除", "移除"),
    )
    remove_text = _extract_between(
        text,
        ("去掉", "删除", "移除"),
        ("追踪", "跟踪", "关注", "添加", "加入", "加上"),
    )

    targets_to_add = _split_targets(add_text)
    targets_to_remove = _split_targets(remove_text)

    if not targets_to_add and ("加进去" in text or "也加" in text):
        prefix = text.split("加", 1)[0]
        targets_to_add = _split_targets(prefix)

    if targets_to_add and targets_to_remove:
        intent_type = "update_target"
    elif targets_to_add:
        intent_type = "add_target"
    elif targets_to_remove:
        intent_type = "remove_target"
    else:
        intent_type = "unknown"

    intent = _base_intent(intent_type)
    intent["targets_to_add"] = targets_to_add
    intent["targets_to_remove"] = targets_to_remove
    return intent


def intent_parser_node(state: dict) -> dict:
    messages = state.get("messages", [])
    latest = messages[-1] if messages else ""
    content = latest.get("content", latest) if isinstance(latest, dict) else str(latest)
    return {"user_intent": parse_intent(content)}
