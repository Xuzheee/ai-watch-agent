from __future__ import annotations

from typing import Protocol


class Collector(Protocol):
    def collect(self, query_plan: list[dict]) -> list[dict]:
        """Collect source items for query plans."""
