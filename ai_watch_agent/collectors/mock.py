from __future__ import annotations

from ai_watch_agent.models import SourceItem, stable_id, utc_now


SOURCE_TYPE_BY_PURPOSE = {
    "product_info": "official",
    "community": "community",
    "benchmark": "benchmark",
    "release": "official",
    "risk": "user_feedback",
}


class MockCollector:
    def collect(self, query_plan: list[dict]) -> list[dict]:
        items: list[dict] = []
        for plan in query_plan:
            source_id = stable_id("source", f"{plan['query_id']}:{plan['query']}")
            content = self._content_for(plan["product_name"], plan["purpose"])
            item = SourceItem(
                source_id=source_id,
                product_name=plan["product_name"],
                platform=plan["source"],
                source_type=SOURCE_TYPE_BY_PURPOSE.get(plan["purpose"], "unknown"),
                url=f"https://example.com/{source_id}",
                title=f"{plan['product_name']} {plan['purpose']} sample",
                author="mock",
                published_at=None,
                collected_at=utc_now(),
                content=content,
                raw_content=content,
                engagement={"upvotes": 12, "comments": 3},
                language="en",
                query_id=plan["query_id"],
            )
            items.append(item.model_dump())
        return items

    def _content_for(self, product_name: str, purpose: str) -> str:
        samples = {
            "product_info": f"{product_name} official materials describe core capabilities and positioning.",
            "community": f"Community users discuss {product_name} usability, pricing, and performance with mixed sentiment.",
            "benchmark": f"Benchmark discussions compare {product_name} with competing AI models.",
            "release": f"Recent release notes mention useful updates and improvements for {product_name}.",
            "risk": f"Some users report issues and concerns when using {product_name}.",
        }
        return samples.get(purpose, f"{product_name} related source item.")
