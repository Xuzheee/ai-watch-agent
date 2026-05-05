from __future__ import annotations

import httpx
from pydantic import ValidationError

from ai_watch_agent.models import SourceItem, stable_id, utc_now


class TavilyCollector:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.errors: list[dict] = []

    def collect(self, query_plan: list[dict]) -> list[dict]:
        self.errors = []
        items: list[dict] = []
        for plan in query_plan:
            try:
                items.extend(self._search(plan))
            except (httpx.HTTPError, KeyError, TypeError, ValueError, ValidationError) as exc:
                self.errors.append(
                    {
                        "source": "tavily",
                        "query_id": plan.get("query_id"),
                        "product_name": plan.get("product_name"),
                        "error_type": type(exc).__name__,
                        "message": str(exc),
                    }
                )
        return items

    def _search(self, plan: dict) -> list[dict]:
        response = httpx.post(
            "https://api.tavily.com/search",
            json={
                "api_key": self.api_key,
                "query": plan["query"],
                "max_results": min(plan.get("max_results", 5), 5),
                "include_answer": False,
            },
            timeout=20,
        )
        response.raise_for_status()
        payload = response.json()

        items: list[dict] = []
        for result in payload.get("results", []):
            url = result.get("url")
            content = result.get("content") or result.get("title") or ""
            item = SourceItem(
                source_id=stable_id("source", f"{plan['query_id']}:{url}:{content[:80]}"),
                product_name=plan["product_name"],
                platform="web",
                source_type="media" if plan["purpose"] in {"benchmark", "release"} else "unknown",
                url=url,
                title=result.get("title"),
                author=None,
                published_at=None,
                collected_at=utc_now(),
                content=content,
                raw_content=content,
                engagement=None,
                language=None,
                query_id=plan["query_id"],
            )
            items.append(item.model_dump())
        return items
