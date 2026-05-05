from __future__ import annotations

from ai_watch_agent.nodes.target_manager import active_target_names


SECTION_BY_TOPIC = {
    "general": "产品概览",
    "release": "发布动态",
    "pricing": "社区讨论热点",
    "user_experience": "社区讨论热点",
    "performance": "评测 & 横向比较",
    "benchmark": "评测 & 横向比较",
    "bug": "值得关注",
    "risk": "值得关注",
}

ORDERED_SECTIONS = [
    "产品概览",
    "发布动态",
    "社区讨论热点",
    "评测 & 横向比较",
    "值得关注",
]


def _group_section(topic: str) -> str:
    return SECTION_BY_TOPIC.get(topic, "值得关注")


def _render_group(group: dict) -> str:
    lines = [
        f"- 结论：{group['claim']}",
        f"  - 情绪倾向：{group['sentiment']}",
        f"  - 来源数量：{group['source_count']}",
        f"  - 来源类型：{', '.join(group['source_types'])}",
        f"  - 可信度：{group['confidence_level']} ({group['credibility_score']})",
    ]
    sources = group.get("representative_sources", [])
    if sources:
        lines.append("  - 代表来源：")
        for source in sources:
            platform = source.get("platform") or "unknown"
            title = source.get("title") or "Untitled"
            url = source.get("url") or ""
            lines.append(f"    - [{platform}] {title}: {url}")
    return "\n".join(lines)


def generate_report(targets: list[str], evidence_groups: list[dict], errors: list[dict]) -> str:
    lines: list[str] = ["# AI Watch Agent 舆情报告", ""]

    for target in targets:
        target_groups = [
            group
            for group in evidence_groups
            if group["product_name"] == target and group.get("should_include_in_report")
        ]
        lines.extend([f"## {target} 舆情报告", ""])

        for section in ORDERED_SECTIONS:
            lines.extend([f"### {section}", ""])
            section_groups = [group for group in target_groups if _group_section(group["topic"]) == section]
            if not section_groups:
                lines.extend(["当前数据不足，未形成可追溯结论。", ""])
                continue
            for group in section_groups:
                lines.extend([_render_group(group), ""])

    if errors:
        lines.extend(["## 数据源异常说明", ""])
        for error in errors:
            lines.append(f"- {error.get('node', 'unknown')}: {error.get('message', 'unknown error')}")
        lines.append("")

    return "\n".join(lines).strip() + "\n"


def report_generator_node(state: dict) -> dict:
    report = generate_report(
        targets=active_target_names(state.get("tracking_targets", [])),
        evidence_groups=state.get("evidence_groups", []),
        errors=state.get("errors", []),
    )
    quality_score = 1.0 if "可信度：" in report else 0.5
    return {"report": report, "report_quality_score": quality_score}
