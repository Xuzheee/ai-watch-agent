from ai_watch_agent.config import Settings


def test_settings_defaults_to_mock_collector():
    settings = Settings()

    assert settings.use_mock_collector is True
    assert settings.reddit_user_agent == "AIWatchAgent/0.1"


def test_settings_reads_environment_values(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "llm-key")
    monkeypatch.setenv("TAVILY_API_KEY", "tavily-key")
    monkeypatch.setenv("TWITTER_BEARER_TOKEN", "twitter-token")
    monkeypatch.setenv("GITHUB_TOKEN", "github-token")
    monkeypatch.setenv("REDDIT_USER_AGENT", "custom-agent")
    monkeypatch.setenv("AI_WATCH_USE_MOCK_COLLECTOR", "false")

    settings = Settings.from_env()

    assert settings.llm_api_key == "llm-key"
    assert settings.tavily_api_key == "tavily-key"
    assert settings.twitter_bearer_token == "twitter-token"
    assert settings.github_token == "github-token"
    assert settings.reddit_user_agent == "custom-agent"
    assert settings.use_mock_collector is False


def test_settings_bool_parsing_accepts_common_true_values(monkeypatch):
    for value in ["1", "true", "yes", "on", "TRUE"]:
        monkeypatch.setenv("AI_WATCH_USE_MOCK_COLLECTOR", value)

        assert Settings.from_env().use_mock_collector is True


def test_settings_bool_parsing_accepts_common_false_values(monkeypatch):
    for value in ["0", "false", "no", "off", "FALSE"]:
        monkeypatch.setenv("AI_WATCH_USE_MOCK_COLLECTOR", value)

        assert Settings.from_env().use_mock_collector is False
