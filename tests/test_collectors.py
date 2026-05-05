import httpx

from ai_watch_agent.collectors.base import Collector
from ai_watch_agent.collectors.mock import MockCollector
from ai_watch_agent.collectors.tavily import TavilyCollector
from ai_watch_agent.models import SourceItem
from ai_watch_agent.nodes.query_planner import create_query_plan


def test_mock_collector_matches_collector_protocol():
    collector: Collector = MockCollector()

    assert collector.collect([]) == []


def test_mock_collector_returns_valid_source_item_for_each_plan():
    plans = create_query_plan(["Claude"], report_scope="community")
    collector = MockCollector()

    items = collector.collect(plans)

    assert len(items) == len(plans)
    assert {item["product_name"] for item in items} == {"Claude"}
    assert [item["query_id"] for item in items] == [plan["query_id"] for plan in plans]
    assert len({item["source_id"] for item in items}) == len(items)
    assert all(SourceItem(**item) for item in items)


def test_mock_collector_is_deterministic_except_collection_time():
    plans = create_query_plan(["Claude"], report_scope="release")
    first = MockCollector().collect(plans)
    second = MockCollector().collect(plans)

    comparable_first = [{k: v for k, v in item.items() if k != "collected_at"} for item in first]
    comparable_second = [{k: v for k, v in item.items() if k != "collected_at"} for item in second]
    assert comparable_first == comparable_second


def test_tavily_collector_maps_response_without_real_network(monkeypatch):
    plans = create_query_plan(["Claude"], report_scope="release")
    calls = []

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {
                "results": [
                    {
                        "url": "https://example.com/claude-release",
                        "title": "Claude release",
                        "content": "Claude release notes describe useful updates and improvements.",
                    }
                ]
            }

    def fake_post(url, json, timeout):
        calls.append({"url": url, "json": json, "timeout": timeout})
        return FakeResponse()

    monkeypatch.setattr("ai_watch_agent.collectors.tavily.httpx.post", fake_post)

    release_plan = [plan for plan in plans if plan["purpose"] == "release"][0]

    items = TavilyCollector(api_key="test-key").collect([release_plan])

    assert calls[0]["url"] == "https://api.tavily.com/search"
    assert calls[0]["json"]["api_key"] == "test-key"
    assert len(items) == 1
    assert items[0]["platform"] == "web"
    assert items[0]["source_type"] == "media"
    assert SourceItem(**items[0])


def test_tavily_collector_records_timeout_without_aborting_collect(monkeypatch):
    plans = create_query_plan(["Claude"], report_scope="release")
    release_plan = [plan for plan in plans if plan["purpose"] == "release"][0]

    def fake_post(url, json, timeout):
        raise httpx.TimeoutException("request timed out")

    monkeypatch.setattr("ai_watch_agent.collectors.tavily.httpx.post", fake_post)

    collector = TavilyCollector(api_key="test-key")
    items = collector.collect([release_plan])

    assert items == []
    assert collector.errors == [
        {
            "source": "tavily",
            "query_id": release_plan["query_id"],
            "product_name": "Claude",
            "error_type": "TimeoutException",
            "message": "request timed out",
        }
    ]


def test_tavily_collector_records_non_2xx_without_aborting_collect(monkeypatch):
    plans = create_query_plan(["Claude"], report_scope="release")
    release_plan = [plan for plan in plans if plan["purpose"] == "release"][0]

    class FakeResponse:
        def raise_for_status(self):
            request = httpx.Request("POST", "https://api.tavily.com/search")
            response = httpx.Response(503, request=request)
            raise httpx.HTTPStatusError("service unavailable", request=request, response=response)

    def fake_post(url, json, timeout):
        return FakeResponse()

    monkeypatch.setattr("ai_watch_agent.collectors.tavily.httpx.post", fake_post)

    collector = TavilyCollector(api_key="test-key")
    items = collector.collect([release_plan])

    assert items == []
    assert collector.errors == [
        {
            "source": "tavily",
            "query_id": release_plan["query_id"],
            "product_name": "Claude",
            "error_type": "HTTPStatusError",
            "message": "service unavailable",
        }
    ]
