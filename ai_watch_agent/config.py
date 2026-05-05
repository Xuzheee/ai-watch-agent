from __future__ import annotations

import os
from dataclasses import dataclass


TRUE_VALUES = {"1", "true", "yes", "on"}
FALSE_VALUES = {"0", "false", "no", "off"}


def _parse_bool(value: str | None, default: bool) -> bool:
    if value is None:
        return default
    normalized = value.strip().lower()
    if normalized in TRUE_VALUES:
        return True
    if normalized in FALSE_VALUES:
        return False
    return default


@dataclass(frozen=True)
class Settings:
    llm_api_key: str | None = None
    tavily_api_key: str | None = None
    twitter_bearer_token: str | None = None
    github_token: str | None = None
    reddit_user_agent: str = "AIWatchAgent/0.1"
    use_mock_collector: bool = True

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            llm_api_key=os.getenv("LLM_API_KEY"),
            tavily_api_key=os.getenv("TAVILY_API_KEY"),
            twitter_bearer_token=os.getenv("TWITTER_BEARER_TOKEN"),
            github_token=os.getenv("GITHUB_TOKEN"),
            reddit_user_agent=os.getenv("REDDIT_USER_AGENT", "AIWatchAgent/0.1"),
            use_mock_collector=_parse_bool(os.getenv("AI_WATCH_USE_MOCK_COLLECTOR"), True),
        )
