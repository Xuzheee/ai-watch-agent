# AI Watch Agent Python Backend Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the Python backend MVP for AI Watch Agent: session-aware target management, query planning, source collection, evidence aggregation, and Markdown report generation.

**Architecture:** Implement a Python package with focused modules for domain models, state, nodes, collectors, and report generation. Use deterministic Python logic for the first working loop, keep LLM-powered nodes behind small interfaces, and wire the workflow through LangGraph once the individual units are tested.

**Tech Stack:** Python 3.11+, Pydantic, LangGraph, pytest, httpx, python-dotenv.

---

## 0. Assumptions And Constraints

- OS is Windows 11.
- Use PowerShell commands only.
- Project files use UTF-8.
- Do not install new environment dependencies until the project owner confirms.
- Backend is Python only for this plan.
- No frontend is included in this implementation plan.
- MVP should run without Twitter API credentials. Twitter/X data can be represented by Tavily or mock collector data until credentials are available.
- The first implementation should optimize for a verifiable backend loop, not production completeness.

## 1. Target File Structure

Create this structure:

```text
ai_watch_agent/
  __init__.py
  app.py
  config.py
  graph.py
  state.py
  models.py
  nodes/
    __init__.py
    target_manager.py
    intent_parser.py
    query_planner.py
    cleaner.py
    evidence_aggregator.py
    report_generator.py
  collectors/
    __init__.py
    base.py
    mock.py
    tavily.py
  prompts/
    report_generator.md
tests/
  test_target_manager.py
  test_intent_parser.py
  test_query_planner.py
  test_cleaner.py
  test_evidence_aggregator.py
  test_report_generator.py
  test_graph_flow.py
pyproject.toml
.env.example
README.md
```

Responsibility map:

| File | Responsibility |
|---|---|
| `ai_watch_agent/models.py` | Pydantic domain objects shared by all nodes |
| `ai_watch_agent/state.py` | LangGraph state type and state helpers |
| `ai_watch_agent/config.py` | Environment-backed settings |
| `ai_watch_agent/nodes/intent_parser.py` | Parse user message into structured intent |
| `ai_watch_agent/nodes/target_manager.py` | Add, remove, and list tracking targets |
| `ai_watch_agent/nodes/query_planner.py` | Create deterministic query plans |
| `ai_watch_agent/collectors/base.py` | Collector protocol and result helpers |
| `ai_watch_agent/collectors/mock.py` | Testable local collector with deterministic sample data |
| `ai_watch_agent/collectors/tavily.py` | Optional Tavily collector using `TAVILY_API_KEY` |
| `ai_watch_agent/nodes/cleaner.py` | Deduplicate and normalize source items |
| `ai_watch_agent/nodes/evidence_aggregator.py` | Group evidence and compute credibility |
| `ai_watch_agent/nodes/report_generator.py` | Generate Markdown report from evidence groups |
| `ai_watch_agent/graph.py` | Wire nodes into a LangGraph workflow |
| `ai_watch_agent/app.py` | CLI-friendly entrypoint |

## 2. Dependency Plan

Do not install these until approved.

Proposed runtime dependencies:

```text
langgraph
langchain-core
pydantic
httpx
python-dotenv
```

Proposed dev dependencies:

```text
pytest
```

Installation command after approval:

```powershell
python -m pip install -e ".[dev]"
```

Expected output:

```text
Successfully installed ai-watch-agent
```

## 3. Implementation Tasks

### Task 1: Project Skeleton And Package Metadata

**Files:**

- Create: `pyproject.toml`
- Create: `.env.example`
- Create: `README.md`
- Create: `ai_watch_agent/__init__.py`
- Create: `ai_watch_agent/nodes/__init__.py`
- Create: `ai_watch_agent/collectors/__init__.py`

- [ ] **Step 1: Create package metadata**

Create `pyproject.toml`:

```toml
[build-system]
requires = ["setuptools>=69", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "ai-watch-agent"
version = "0.1.0"
description = "AI product sentiment monitoring and evidence-based report agent"
requires-python = ">=3.11"
dependencies = [
  "langgraph",
  "langchain-core",
  "pydantic",
  "httpx",
  "python-dotenv",
]

[project.optional-dependencies]
dev = [
  "pytest",
]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["."]
```

- [ ] **Step 2: Create environment example**

Create `.env.example`:

```text
LLM_API_KEY=
TAVILY_API_KEY=
TWITTER_BEARER_TOKEN=
GITHUB_TOKEN=
REDDIT_USER_AGENT=AIWatchAgent/0.1
AI_WATCH_USE_MOCK_COLLECTOR=true
```

- [ ] **Step 3: Create README**

Create `README.md`:

```markdown
# AI Watch Agent

Python backend for an AI product sentiment monitoring agent.

## MVP Scope

- Session-level tracking targets
- Deterministic intent parsing for common commands
- Query planning for product info, community discussion, benchmark, release, and risk
- Mock collector for local verification
- Evidence aggregation and credibility scoring
- Markdown report generation
- LangGraph workflow wiring

## Local Setup

Before installing dependencies, confirm with the project owner.

```powershell
python -m pip install -e ".[dev]"
```

Copy `.env.example` to `.env` and fill keys as needed.

## Run Tests

```powershell
pytest
```

## Run CLI

```powershell
python -m ai_watch_agent.app "帮我追踪 Claude 和 Gemini" --thread-id demo
python -m ai_watch_agent.app "生成完整报告" --thread-id demo
```
```

- [ ] **Step 4: Create package init files**

Create `ai_watch_agent/__init__.py`:

```python
"""AI Watch Agent backend package."""
```

Create `ai_watch_agent/nodes/__init__.py`:

```python
"""Workflow nodes for AI Watch Agent."""
```

Create `ai_watch_agent/collectors/__init__.py`:

```python
"""External data collectors for AI Watch Agent."""
```

- [ ] **Step 5: Verify files exist**

Run:

```powershell
Get-ChildItem -Force
Get-ChildItem -Force ai_watch_agent
```

Expected:

```text
pyproject.toml
.env.example
README.md
ai_watch_agent
```

- [ ] **Step 6: Commit**

```powershell
git add pyproject.toml .env.example README.md ai_watch_agent
git commit -m "chore: scaffold python backend"
```

### Task 2: Domain Models

**Files:**

- Create: `ai_watch_agent/models.py`
- Test: `tests/test_models.py`

- [ ] **Step 1: Write model tests**

Create `tests/test_models.py`:

```python
from datetime import datetime, timezone

from ai_watch_agent.models import (
    ClassifiedItem,
    EvidenceGroup,
    QueryPlan,
    SourceItem,
    TrackingTarget,
)


def test_tracking_target_defaults_are_explicit():
    target = TrackingTarget.new("Claude")

    assert target.canonical_name == "Claude"
    assert target.aliases == []
    assert target.category == "unknown"
    assert target.status == "active"
    assert target.target_id.startswith("target_")


def test_query_plan_accepts_known_sources_and_purposes():
    plan = QueryPlan(
        query_id="q_1",
        product_name="Claude",
        source="reddit",
        query="Claude discussion experience review",
        purpose="community",
        created_at=datetime.now(timezone.utc),
    )

    assert plan.max_results == 20
    assert plan.priority == "medium"


def test_source_item_has_required_content_fields():
    item = SourceItem(
        source_id="s_1",
        product_name="Claude",
        platform="reddit",
        source_type="community",
        url="https://reddit.com/example",
        title="Claude discussion",
        author="user",
        published_at=None,
        collected_at=datetime.now(timezone.utc),
        content="Users discuss Claude pricing.",
        raw_content=None,
        engagement={"upvotes": 10},
        language="en",
        query_id="q_1",
    )

    assert item.platform == "reddit"
    assert item.content.startswith("Users discuss")


def test_classified_item_extends_source_item():
    item = ClassifiedItem(
        source_id="s_1",
        product_name="Claude",
        platform="reddit",
        source_type="community",
        url="https://reddit.com/example",
        title="Claude discussion",
        author="user",
        published_at=None,
        collected_at=datetime.now(timezone.utc),
        content="Claude is good but expensive.",
        raw_content=None,
        engagement={"upvotes": 10},
        language="en",
        query_id="q_1",
        topics=["pricing"],
        sentiment="mixed",
        sentiment_score=0.1,
        relevance_score=0.9,
        credibility_score=0.6,
        is_noise=False,
        noise_reason=None,
    )

    assert item.topics == ["pricing"]
    assert item.credibility_score == 0.6


def test_evidence_group_include_flag_is_explicit():
    group = EvidenceGroup(
        evidence_group_id="eg_1",
        product_name="Claude",
        topic="pricing",
        claim="Claude pricing receives mixed community feedback.",
        sentiment="mixed",
        source_ids=["s_1"],
        source_count=1,
        source_types=["community"],
        representative_sources=[],
        credibility_score=0.62,
        confidence_level="medium_high",
        first_seen_at=None,
        latest_seen_at=None,
        should_include_in_report=True,
    )

    assert group.should_include_in_report is True
```

- [ ] **Step 2: Run tests to verify failure**

Run:

```powershell
pytest tests/test_models.py -v
```

Expected:

```text
ModuleNotFoundError: No module named 'ai_watch_agent.models'
```

- [ ] **Step 3: Implement models**

Create `ai_watch_agent/models.py`:

```python
from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha1
from typing import Literal

from pydantic import BaseModel, Field


TargetCategory = Literal["model", "agent", "app", "framework", "company", "unknown"]
TargetStatus = Literal["active", "removed"]
SourcePlatform = Literal["x", "reddit", "github", "huggingface", "official_blog", "web"]
SourceType = Literal["official", "community", "media", "benchmark", "user_feedback", "unknown"]
QueryPurpose = Literal["product_info", "community", "benchmark", "release", "risk"]
Priority = Literal["high", "medium", "low"]
Sentiment = Literal["positive", "neutral", "negative", "mixed", "unknown"]
ConfidenceLevel = Literal["high", "medium_high", "medium", "low"]


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def stable_id(prefix: str, value: str) -> str:
    digest = sha1(value.strip().lower().encode("utf-8")).hexdigest()[:12]
    return f"{prefix}_{digest}"


class TrackingTarget(BaseModel):
    target_id: str
    canonical_name: str
    aliases: list[str] = Field(default_factory=list)
    category: TargetCategory = "unknown"
    added_at: datetime
    status: TargetStatus = "active"

    @classmethod
    def new(cls, canonical_name: str, aliases: list[str] | None = None) -> "TrackingTarget":
        clean_name = canonical_name.strip()
        return cls(
            target_id=stable_id("target", clean_name),
            canonical_name=clean_name,
            aliases=aliases or [],
            added_at=utc_now(),
        )


class QueryPlan(BaseModel):
    query_id: str
    product_name: str
    source: SourcePlatform
    query: str
    purpose: QueryPurpose
    max_results: int = 20
    priority: Priority = "medium"
    created_at: datetime


class SourceItem(BaseModel):
    source_id: str
    product_name: str
    platform: SourcePlatform
    source_type: SourceType
    url: str | None
    title: str | None
    author: str | None
    published_at: datetime | None
    collected_at: datetime
    content: str
    raw_content: str | None
    engagement: dict | None
    language: str | None
    query_id: str


class ClassifiedItem(SourceItem):
    topics: list[str]
    sentiment: Sentiment
    sentiment_score: float
    relevance_score: float
    credibility_score: float
    is_noise: bool
    noise_reason: str | None


class EvidenceGroup(BaseModel):
    evidence_group_id: str
    product_name: str
    topic: str
    claim: str
    sentiment: Sentiment
    source_ids: list[str]
    source_count: int
    source_types: list[str]
    representative_sources: list[dict]
    credibility_score: float
    confidence_level: ConfidenceLevel
    first_seen_at: datetime | None
    latest_seen_at: datetime | None
    should_include_in_report: bool
```

- [ ] **Step 4: Run tests**

Run:

```powershell
pytest tests/test_models.py -v
```

Expected:

```text
5 passed
```

- [ ] **Step 5: Commit**

```powershell
git add ai_watch_agent/models.py tests/test_models.py
git commit -m "feat: add domain models"
```

### Task 3: State Definition

**Files:**

- Create: `ai_watch_agent/state.py`
- Test: `tests/test_state.py`

- [ ] **Step 1: Write state tests**

Create `tests/test_state.py`:

```python
from ai_watch_agent.state import empty_state


def test_empty_state_has_expected_defaults():
    state = empty_state(thread_id="demo")

    assert state["thread_id"] == "demo"
    assert state["messages"] == []
    assert state["tracking_targets"] == []
    assert state["query_plan"] == []
    assert state["raw_items"] == []
    assert state["cleaned_items"] == []
    assert state["classified_items"] == []
    assert state["evidence_groups"] == []
    assert state["report"] == ""
    assert state["report_quality_score"] == 0.0
    assert state["errors"] == []
```

- [ ] **Step 2: Run test to verify failure**

Run:

```powershell
pytest tests/test_state.py -v
```

Expected:

```text
ModuleNotFoundError: No module named 'ai_watch_agent.state'
```

- [ ] **Step 3: Implement state**

Create `ai_watch_agent/state.py`:

```python
from __future__ import annotations

import operator
from typing import Annotated, TypedDict


class AgentState(TypedDict):
    messages: Annotated[list, operator.add]
    thread_id: str
    user_intent: dict
    tracking_targets: list[dict]
    query_plan: list[dict]
    raw_items: Annotated[list[dict], operator.add]
    cleaned_items: list[dict]
    classified_items: list[dict]
    evidence_groups: list[dict]
    report: str
    report_quality_score: float
    errors: Annotated[list[dict], operator.add]


def empty_state(thread_id: str) -> AgentState:
    return {
        "messages": [],
        "thread_id": thread_id,
        "user_intent": {},
        "tracking_targets": [],
        "query_plan": [],
        "raw_items": [],
        "cleaned_items": [],
        "classified_items": [],
        "evidence_groups": [],
        "report": "",
        "report_quality_score": 0.0,
        "errors": [],
    }
```

- [ ] **Step 4: Run tests**

Run:

```powershell
pytest tests/test_state.py tests/test_models.py -v
```

Expected:

```text
6 passed
```

- [ ] **Step 5: Commit**

```powershell
git add ai_watch_agent/state.py tests/test_state.py
git commit -m "feat: define agent state"
```

### Task 4: Target Manager

**Files:**

- Create: `ai_watch_agent/nodes/target_manager.py`
- Test: `tests/test_target_manager.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_target_manager.py`:

```python
from ai_watch_agent.nodes.target_manager import apply_target_changes, active_target_names


def test_add_targets_to_empty_list():
    targets = apply_target_changes([], add=["Claude", "GPT-4o"], remove=[])

    assert active_target_names(targets) == ["Claude", "GPT-4o"]


def test_add_target_is_idempotent_case_insensitive():
    targets = apply_target_changes([], add=["Claude"], remove=[])
    targets = apply_target_changes(targets, add=["claude"], remove=[])

    assert active_target_names(targets) == ["Claude"]


def test_remove_target_marks_inactive():
    targets = apply_target_changes([], add=["Claude", "Gemini"], remove=[])
    targets = apply_target_changes(targets, add=[], remove=["Claude"])

    assert active_target_names(targets) == ["Gemini"]
    removed = [target for target in targets if target["canonical_name"] == "Claude"][0]
    assert removed["status"] == "removed"


def test_remove_then_add_reactivates_existing_target():
    targets = apply_target_changes([], add=["Claude"], remove=[])
    targets = apply_target_changes(targets, add=[], remove=["Claude"])
    targets = apply_target_changes(targets, add=["Claude"], remove=[])

    assert active_target_names(targets) == ["Claude"]
```

- [ ] **Step 2: Run tests to verify failure**

Run:

```powershell
pytest tests/test_target_manager.py -v
```

Expected:

```text
ModuleNotFoundError: No module named 'ai_watch_agent.nodes.target_manager'
```

- [ ] **Step 3: Implement target manager**

Create `ai_watch_agent/nodes/target_manager.py`:

```python
from __future__ import annotations

from ai_watch_agent.models import TrackingTarget


def _key(name: str) -> str:
    return name.strip().lower()


def apply_target_changes(
    current_targets: list[dict],
    add: list[str],
    remove: list[str],
) -> list[dict]:
    targets_by_key = {
        _key(target["canonical_name"]): dict(target)
        for target in current_targets
    }

    for name in remove:
        clean_name = name.strip()
        if not clean_name:
            continue
        target = targets_by_key.get(_key(clean_name))
        if target:
            target["status"] = "removed"
            targets_by_key[_key(clean_name)] = target

    for name in add:
        clean_name = name.strip()
        if not clean_name:
            continue
        key = _key(clean_name)
        existing = targets_by_key.get(key)
        if existing:
            existing["status"] = "active"
            targets_by_key[key] = existing
        else:
            targets_by_key[key] = TrackingTarget.new(clean_name).model_dump()

    return sorted(targets_by_key.values(), key=lambda target: target["added_at"])


def active_target_names(targets: list[dict]) -> list[str]:
    return [
        target["canonical_name"]
        for target in targets
        if target.get("status") == "active"
    ]


def target_manager_node(state: dict) -> dict:
    intent = state.get("user_intent", {})
    updated_targets = apply_target_changes(
        current_targets=state.get("tracking_targets", []),
        add=intent.get("targets_to_add", []),
        remove=intent.get("targets_to_remove", []),
    )
    return {"tracking_targets": updated_targets}
```

- [ ] **Step 4: Run tests**

Run:

```powershell
pytest tests/test_target_manager.py tests/test_models.py -v
```

Expected:

```text
9 passed
```

- [ ] **Step 5: Commit**

```powershell
git add ai_watch_agent/nodes/target_manager.py tests/test_target_manager.py
git commit -m "feat: add target manager"
```

### Task 5: Deterministic Intent Parser MVP

**Files:**

- Create: `ai_watch_agent/nodes/intent_parser.py`
- Test: `tests/test_intent_parser.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_intent_parser.py`:

```python
from ai_watch_agent.nodes.intent_parser import parse_intent


def test_parse_add_targets_chinese():
    intent = parse_intent("帮我追踪 GPT-4o 和 Claude")

    assert intent["intent_type"] == "add_target"
    assert intent["targets_to_add"] == ["GPT-4o", "Claude"]
    assert intent["targets_to_remove"] == []


def test_parse_additional_target():
    intent = parse_intent("把 Gemini 也加进去")

    assert intent["intent_type"] == "add_target"
    assert intent["targets_to_add"] == ["Gemini"]


def test_parse_remove_and_add():
    intent = parse_intent("去掉 GPT-4o，加上 Llama 3")

    assert intent["intent_type"] == "update_target"
    assert intent["targets_to_remove"] == ["GPT-4o"]
    assert intent["targets_to_add"] == ["Llama 3"]


def test_parse_list_targets():
    intent = parse_intent("现在追踪哪些产品？")

    assert intent["intent_type"] == "list_targets"


def test_parse_full_report():
    intent = parse_intent("生成最近的完整舆情报告")

    assert intent["intent_type"] == "full_report"
    assert intent["report_scope"] == "full"
```

- [ ] **Step 2: Run tests to verify failure**

Run:

```powershell
pytest tests/test_intent_parser.py -v
```

Expected:

```text
ModuleNotFoundError: No module named 'ai_watch_agent.nodes.intent_parser'
```

- [ ] **Step 3: Implement parser**

Create `ai_watch_agent/nodes/intent_parser.py`:

```python
from __future__ import annotations

import re


ADD_MARKERS = ["追踪", "加上", "加入", "添加", "加"]
REMOVE_MARKERS = ["去掉", "删除", "移除", "不追踪"]
LIST_MARKERS = ["哪些产品", "当前目标", "追踪哪些", "现在追踪"]
REPORT_MARKERS = ["报告", "分析", "舆情"]


def _split_targets(text: str) -> list[str]:
    normalized = (
        text.replace("，", ",")
        .replace("、", ",")
        .replace(" 和 ", ",")
        .replace(" 以及 ", ",")
        .replace("也", "")
        .replace("进去", "")
    )
    candidates = [part.strip(" ,。？?") for part in normalized.split(",")]
    return [candidate for candidate in candidates if candidate]


def _extract_after_marker(message: str, markers: list[str]) -> list[str]:
    for marker in markers:
        if marker in message:
            segment = message.split(marker, 1)[1]
            stop_parts = re.split(r"(去掉|删除|移除|加上|加入|添加)", segment, maxsplit=1)
            return _split_targets(stop_parts[0])
    return []


def parse_intent(message: str) -> dict:
    clean_message = message.strip()

    if any(marker in clean_message for marker in LIST_MARKERS):
        return {
            "intent_type": "list_targets",
            "targets_to_add": [],
            "targets_to_remove": [],
            "report_scope": "none",
            "time_range": "recent",
        }

    remove_targets = _extract_after_marker(clean_message, REMOVE_MARKERS)
    add_targets = _extract_after_marker(clean_message, ADD_MARKERS)

    if remove_targets and add_targets:
        intent_type = "update_target"
    elif remove_targets:
        intent_type = "remove_target"
    elif add_targets:
        intent_type = "add_target"
    elif any(marker in clean_message for marker in REPORT_MARKERS):
        intent_type = "full_report"
    else:
        intent_type = "unknown"

    return {
        "intent_type": intent_type,
        "targets_to_add": add_targets,
        "targets_to_remove": remove_targets,
        "report_scope": "full" if intent_type == "full_report" else "none",
        "time_range": "recent",
    }


def intent_parser_node(state: dict) -> dict:
    messages = state.get("messages", [])
    latest_message = messages[-1] if messages else ""
    content = latest_message.get("content", latest_message) if isinstance(latest_message, dict) else str(latest_message)
    return {"user_intent": parse_intent(content)}
```

- [ ] **Step 4: Run tests**

Run:

```powershell
pytest tests/test_intent_parser.py -v
```

Expected:

```text
5 passed
```

- [ ] **Step 5: Commit**

```powershell
git add ai_watch_agent/nodes/intent_parser.py tests/test_intent_parser.py
git commit -m "feat: add deterministic intent parser"
```

### Task 6: Query Planner

**Files:**

- Create: `ai_watch_agent/nodes/query_planner.py`
- Test: `tests/test_query_planner.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_query_planner.py`:

```python
from ai_watch_agent.nodes.query_planner import create_query_plan


def test_full_report_creates_expected_query_types():
    plans = create_query_plan(["Claude"], report_scope="full")

    purposes = {plan["purpose"] for plan in plans}

    assert purposes == {"product_info", "community", "benchmark", "release", "risk"}
    assert all(plan["product_name"] == "Claude" for plan in plans)


def test_community_scope_only_creates_community_and_risk():
    plans = create_query_plan(["Claude"], report_scope="community")

    purposes = {plan["purpose"] for plan in plans}

    assert purposes == {"community", "risk"}


def test_multiple_products_get_separate_query_ids():
    plans = create_query_plan(["Claude", "Gemini"], report_scope="full")

    query_ids = [plan["query_id"] for plan in plans]

    assert len(query_ids) == len(set(query_ids))
```

- [ ] **Step 2: Run tests to verify failure**

Run:

```powershell
pytest tests/test_query_planner.py -v
```

Expected:

```text
ModuleNotFoundError: No module named 'ai_watch_agent.nodes.query_planner'
```

- [ ] **Step 3: Implement planner**

Create `ai_watch_agent/nodes/query_planner.py`:

```python
from __future__ import annotations

from ai_watch_agent.models import QueryPlan, stable_id, utc_now
from ai_watch_agent.nodes.target_manager import active_target_names


TEMPLATES = {
    "product_info": ("huggingface", "{product} model card official documentation"),
    "community": ("reddit", "{product} discussion experience review"),
    "benchmark": ("web", "{product} benchmark vs comparison score performance"),
    "release": ("github", "{product} new release update announcement changelog"),
    "risk": ("web", "{product} issues problems criticism failure"),
}


SCOPES = {
    "full": ["product_info", "community", "benchmark", "release", "risk"],
    "community": ["community", "risk"],
    "release": ["product_info", "release"],
}


def create_query_plan(product_names: list[str], report_scope: str = "full") -> list[dict]:
    purposes = SCOPES.get(report_scope, SCOPES["full"])
    plans: list[dict] = []

    for product_name in product_names:
        for purpose in purposes:
            source, template = TEMPLATES[purpose]
            query = template.format(product=product_name)
            query_id = stable_id("query", f"{product_name}:{source}:{purpose}:{query}")
            plans.append(
                QueryPlan(
                    query_id=query_id,
                    product_name=product_name,
                    source=source,
                    query=query,
                    purpose=purpose,
                    max_results=20,
                    priority="high" if purpose in {"product_info", "release"} else "medium",
                    created_at=utc_now(),
                ).model_dump()
            )

    return plans


def query_planner_node(state: dict) -> dict:
    intent = state.get("user_intent", {})
    report_scope = intent.get("report_scope", "full")
    product_names = active_target_names(state.get("tracking_targets", []))
    return {"query_plan": create_query_plan(product_names, report_scope=report_scope)}
```

- [ ] **Step 4: Run tests**

Run:

```powershell
pytest tests/test_query_planner.py tests/test_target_manager.py -v
```

Expected:

```text
7 passed
```

- [ ] **Step 5: Commit**

```powershell
git add ai_watch_agent/nodes/query_planner.py tests/test_query_planner.py
git commit -m "feat: add query planner"
```

### Task 7: Collector Interface And Mock Collector

**Files:**

- Create: `ai_watch_agent/collectors/base.py`
- Create: `ai_watch_agent/collectors/mock.py`
- Test: `tests/test_collectors.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_collectors.py`:

```python
from ai_watch_agent.collectors.mock import MockCollector
from ai_watch_agent.nodes.query_planner import create_query_plan


def test_mock_collector_returns_source_items_for_each_plan():
    plans = create_query_plan(["Claude"], report_scope="community")
    collector = MockCollector()

    items = collector.collect(plans)

    assert len(items) == 2
    assert {item["product_name"] for item in items} == {"Claude"}
    assert all(item["content"] for item in items)
    assert all(item["query_id"] for item in items)
```

- [ ] **Step 2: Run tests to verify failure**

Run:

```powershell
pytest tests/test_collectors.py -v
```

Expected:

```text
ModuleNotFoundError: No module named 'ai_watch_agent.collectors.base'
```

- [ ] **Step 3: Implement collector interface**

Create `ai_watch_agent/collectors/base.py`:

```python
from __future__ import annotations

from typing import Protocol


class Collector(Protocol):
    def collect(self, query_plan: list[dict]) -> list[dict]:
        """Collect source items for query plans."""
```

- [ ] **Step 4: Implement mock collector**

Create `ai_watch_agent/collectors/mock.py`:

```python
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
            "release": f"Recent release notes mention updates and improvements for {product_name}.",
            "risk": f"Some users report issues and concerns when using {product_name}.",
        }
        return samples.get(purpose, f"{product_name} related source item.")
```

- [ ] **Step 5: Run tests**

Run:

```powershell
pytest tests/test_collectors.py tests/test_query_planner.py -v
```

Expected:

```text
4 passed
```

- [ ] **Step 6: Commit**

```powershell
git add ai_watch_agent/collectors/base.py ai_watch_agent/collectors/mock.py tests/test_collectors.py
git commit -m "feat: add collector interface and mock collector"
```

### Task 8: Cleaner

**Files:**

- Create: `ai_watch_agent/nodes/cleaner.py`
- Test: `tests/test_cleaner.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_cleaner.py`:

```python
from datetime import datetime, timezone

from ai_watch_agent.nodes.cleaner import clean_source_items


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


def test_clean_source_items_drops_short_noise():
    items = [
        _item("s_1", "https://example.com/a", "ok"),
        _item("s_2", "https://example.com/b", "Claude discussion with useful context."),
    ]

    cleaned = clean_source_items(items)

    assert [item["source_id"] for item in cleaned] == ["s_2"]
```

- [ ] **Step 2: Run tests to verify failure**

Run:

```powershell
pytest tests/test_cleaner.py -v
```

Expected:

```text
ModuleNotFoundError: No module named 'ai_watch_agent.nodes.cleaner'
```

- [ ] **Step 3: Implement cleaner**

Create `ai_watch_agent/nodes/cleaner.py`:

```python
from __future__ import annotations


MIN_CONTENT_LENGTH = 12


def clean_source_items(raw_items: list[dict]) -> list[dict]:
    seen_urls: set[str] = set()
    seen_content: set[str] = set()
    cleaned: list[dict] = []

    for item in raw_items:
        content = " ".join(str(item.get("content", "")).split())
        if len(content) < MIN_CONTENT_LENGTH:
            continue

        url = item.get("url")
        if url and url in seen_urls:
            continue

        content_key = content.lower()
        if content_key in seen_content:
            continue

        normalized = dict(item)
        normalized["content"] = content
        if url:
            seen_urls.add(url)
        seen_content.add(content_key)
        cleaned.append(normalized)

    return cleaned


def cleaner_node(state: dict) -> dict:
    return {"cleaned_items": clean_source_items(state.get("raw_items", []))}
```

- [ ] **Step 4: Run tests**

Run:

```powershell
pytest tests/test_cleaner.py -v
```

Expected:

```text
2 passed
```

- [ ] **Step 5: Commit**

```powershell
git add ai_watch_agent/nodes/cleaner.py tests/test_cleaner.py
git commit -m "feat: add source cleaner"
```

### Task 9: Evidence Aggregator

**Files:**

- Create: `ai_watch_agent/nodes/evidence_aggregator.py`
- Test: `tests/test_evidence_aggregator.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_evidence_aggregator.py`:

```python
from datetime import datetime, timezone

from ai_watch_agent.nodes.evidence_aggregator import aggregate_evidence, classify_item


def _source(content: str, source_type: str = "community", platform: str = "reddit") -> dict:
    return {
        "source_id": f"s_{abs(hash(content))}",
        "product_name": "Claude",
        "platform": platform,
        "source_type": source_type,
        "url": "https://example.com/source",
        "title": "Claude source",
        "author": "user",
        "published_at": None,
        "collected_at": datetime.now(timezone.utc),
        "content": content,
        "raw_content": content,
        "engagement": {"upvotes": 20, "comments": 5},
        "language": "en",
        "query_id": "q_1",
    }


def test_classify_item_detects_pricing_topic_and_mixed_sentiment():
    classified = classify_item(_source("Claude is powerful but expensive for teams."))

    assert "pricing" in classified["topics"]
    assert classified["sentiment"] == "mixed"
    assert classified["is_noise"] is False


def test_aggregate_evidence_groups_by_product_and_topic():
    classified = [
        classify_item(_source("Claude pricing is expensive but useful.")),
        classify_item(_source("Claude cost discussion mentions pricing concerns.")),
    ]

    groups = aggregate_evidence(classified)

    assert len(groups) == 1
    assert groups[0]["product_name"] == "Claude"
    assert groups[0]["topic"] == "pricing"
    assert groups[0]["source_count"] == 2
    assert groups[0]["should_include_in_report"] is True
```

- [ ] **Step 2: Run tests to verify failure**

Run:

```powershell
pytest tests/test_evidence_aggregator.py -v
```

Expected:

```text
ModuleNotFoundError: No module named 'ai_watch_agent.nodes.evidence_aggregator'
```

- [ ] **Step 3: Implement classifier and aggregator**

Create `ai_watch_agent/nodes/evidence_aggregator.py`:

```python
from __future__ import annotations

from collections import defaultdict

from ai_watch_agent.models import ClassifiedItem, EvidenceGroup, stable_id


TOPIC_KEYWORDS = {
    "pricing": ["price", "pricing", "cost", "expensive", "cheap"],
    "performance": ["performance", "fast", "slow", "latency", "quality"],
    "release": ["release", "update", "announcement", "changelog"],
    "benchmark": ["benchmark", "score", "comparison", "vs"],
    "bug": ["bug", "issue", "error", "failure", "problem"],
    "user_experience": ["experience", "usable", "workflow", "interface"],
}

POSITIVE_WORDS = {"good", "great", "useful", "powerful", "fast", "improved", "positive"}
NEGATIVE_WORDS = {"bad", "expensive", "slow", "bug", "issue", "failure", "problem", "negative"}
SOURCE_AUTHORITY = {
    "official": 0.9,
    "benchmark": 0.75,
    "media": 0.65,
    "community": 0.6,
    "user_feedback": 0.45,
    "unknown": 0.3,
}


def classify_item(source_item: dict) -> dict:
    content = source_item.get("content", "")
    lower_content = content.lower()
    topics = [
        topic
        for topic, keywords in TOPIC_KEYWORDS.items()
        if any(keyword in lower_content for keyword in keywords)
    ]
    if not topics:
        topics = ["general"]

    positive_hits = sum(1 for word in POSITIVE_WORDS if word in lower_content)
    negative_hits = sum(1 for word in NEGATIVE_WORDS if word in lower_content)

    if positive_hits and negative_hits:
        sentiment = "mixed"
        sentiment_score = 0.0
    elif positive_hits:
        sentiment = "positive"
        sentiment_score = 0.6
    elif negative_hits:
        sentiment = "negative"
        sentiment_score = -0.6
    else:
        sentiment = "neutral"
        sentiment_score = 0.0

    source_type = source_item.get("source_type", "unknown")
    credibility = SOURCE_AUTHORITY.get(source_type, 0.3)
    content_length_bonus = min(len(content) / 500, 0.1)

    classified = ClassifiedItem(
        **source_item,
        topics=topics,
        sentiment=sentiment,
        sentiment_score=sentiment_score,
        relevance_score=0.85 if topics != ["general"] else 0.55,
        credibility_score=min(1.0, credibility + content_length_bonus),
        is_noise=len(content.strip()) < 12,
        noise_reason="content_too_short" if len(content.strip()) < 12 else None,
    )
    return classified.model_dump()


def _confidence(score: float) -> str:
    if score >= 0.8:
        return "high"
    if score >= 0.6:
        return "medium_high"
    if score >= 0.4:
        return "medium"
    return "low"


def aggregate_evidence(classified_items: list[dict]) -> list[dict]:
    buckets: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for item in classified_items:
        if item.get("is_noise"):
            continue
        primary_topic = item.get("topics", ["general"])[0]
        buckets[(item["product_name"], primary_topic)].append(item)

    groups: list[dict] = []
    for (product_name, topic), items in buckets.items():
        source_ids = [item["source_id"] for item in items]
        source_types = sorted({item.get("source_type", "unknown") for item in items})
        avg_score = sum(item["credibility_score"] for item in items) / len(items)
        cross_validation_bonus = 0.1 if len(items) >= 2 else 0.0
        credibility_score = min(1.0, avg_score + cross_validation_bonus)
        sentiment = "mixed" if len({item["sentiment"] for item in items}) > 1 else items[0]["sentiment"]
        claim = f"{product_name} has {topic.replace('_', ' ')} related discussion across {len(items)} source(s)."
        representative_sources = [
            {
                "platform": item["platform"],
                "source_type": item["source_type"],
                "title": item.get("title"),
                "url": item.get("url"),
                "summary": item["content"][:180],
            }
            for item in items[:3]
        ]

        group = EvidenceGroup(
            evidence_group_id=stable_id("evidence", f"{product_name}:{topic}:{','.join(source_ids)}"),
            product_name=product_name,
            topic=topic,
            claim=claim,
            sentiment=sentiment,
            source_ids=source_ids,
            source_count=len(items),
            source_types=source_types,
            representative_sources=representative_sources,
            credibility_score=round(credibility_score, 3),
            confidence_level=_confidence(credibility_score),
            first_seen_at=None,
            latest_seen_at=None,
            should_include_in_report=credibility_score >= 0.4,
        )
        groups.append(group.model_dump())

    return sorted(groups, key=lambda group: (group["product_name"], group["topic"]))


def classifier_node(state: dict) -> dict:
    classified = [classify_item(item) for item in state.get("cleaned_items", [])]
    return {"classified_items": classified}


def evidence_aggregator_node(state: dict) -> dict:
    return {"evidence_groups": aggregate_evidence(state.get("classified_items", []))}
```

- [ ] **Step 4: Run tests**

Run:

```powershell
pytest tests/test_evidence_aggregator.py -v
```

Expected:

```text
2 passed
```

- [ ] **Step 5: Commit**

```powershell
git add ai_watch_agent/nodes/evidence_aggregator.py tests/test_evidence_aggregator.py
git commit -m "feat: add evidence aggregation"
```

### Task 10: Report Generator

**Files:**

- Create: `ai_watch_agent/nodes/report_generator.py`
- Test: `tests/test_report_generator.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_report_generator.py`:

```python
from ai_watch_agent.nodes.report_generator import generate_report


def test_generate_report_contains_product_sections_and_evidence():
    report = generate_report(
        targets=["Claude"],
        evidence_groups=[
            {
                "evidence_group_id": "eg_1",
                "product_name": "Claude",
                "topic": "pricing",
                "claim": "Claude has pricing related discussion across 2 source(s).",
                "sentiment": "mixed",
                "source_ids": ["s_1", "s_2"],
                "source_count": 2,
                "source_types": ["community"],
                "representative_sources": [
                    {
                        "platform": "reddit",
                        "source_type": "community",
                        "title": "Claude pricing",
                        "url": "https://example.com/claude-pricing",
                        "summary": "Users discuss Claude pricing.",
                    }
                ],
                "credibility_score": 0.7,
                "confidence_level": "medium_high",
                "first_seen_at": None,
                "latest_seen_at": None,
                "should_include_in_report": True,
            }
        ],
        errors=[],
    )

    assert "## Claude 舆情报告" in report
    assert "### 社区讨论热点" in report
    assert "Claude has pricing related discussion" in report
    assert "可信度：medium_high" in report
    assert "https://example.com/claude-pricing" in report
```

- [ ] **Step 2: Run tests to verify failure**

Run:

```powershell
pytest tests/test_report_generator.py -v
```

Expected:

```text
ModuleNotFoundError: No module named 'ai_watch_agent.nodes.report_generator'
```

- [ ] **Step 3: Implement report generator**

Create `ai_watch_agent/nodes/report_generator.py`:

```python
from __future__ import annotations

from ai_watch_agent.nodes.target_manager import active_target_names


SECTION_BY_TOPIC = {
    "general": "产品概览",
    "release": "发布动态",
    "pricing": "社区讨论热点",
    "performance": "评测 & 横向比较",
    "benchmark": "评测 & 横向比较",
    "bug": "值得关注",
    "risk": "值得关注",
    "user_experience": "社区讨论热点",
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
            title = source.get("title") or "Untitled"
            url = source.get("url") or ""
            platform = source.get("platform") or "unknown"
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
            section_groups = [
                group for group in target_groups
                if _group_section(group["topic"]) == section
            ]
            if section_groups:
                for group in section_groups:
                    lines.append(_render_group(group))
                    lines.append("")
            else:
                lines.append("当前数据不足，未形成可追溯结论。")
                lines.append("")

    if errors:
        lines.extend(["## 数据源异常说明", ""])
        for error in errors:
            node = error.get("node", "unknown")
            message = error.get("message", "unknown error")
            lines.append(f"- {node}: {message}")
        lines.append("")

    return "\n".join(lines).strip() + "\n"


def report_generator_node(state: dict) -> dict:
    targets = active_target_names(state.get("tracking_targets", []))
    report = generate_report(
        targets=targets,
        evidence_groups=state.get("evidence_groups", []),
        errors=state.get("errors", []),
    )
    return {"report": report, "report_quality_score": 1.0 if "可信度" in report else 0.5}
```

- [ ] **Step 4: Run tests**

Run:

```powershell
pytest tests/test_report_generator.py -v
```

Expected:

```text
1 passed
```

- [ ] **Step 5: Commit**

```powershell
git add ai_watch_agent/nodes/report_generator.py tests/test_report_generator.py
git commit -m "feat: add markdown report generator"
```

### Task 11: Config And Optional Tavily Collector

**Files:**

- Create: `ai_watch_agent/config.py`
- Create: `ai_watch_agent/collectors/tavily.py`
- Test: `tests/test_config.py`

- [ ] **Step 1: Write config tests**

Create `tests/test_config.py`:

```python
from ai_watch_agent.config import Settings


def test_settings_defaults_to_mock_collector():
    settings = Settings()

    assert settings.use_mock_collector is True


def test_settings_reads_environment_flag(monkeypatch):
    monkeypatch.setenv("AI_WATCH_USE_MOCK_COLLECTOR", "false")

    settings = Settings.from_env()

    assert settings.use_mock_collector is False
```

- [ ] **Step 2: Run tests to verify failure**

Run:

```powershell
pytest tests/test_config.py -v
```

Expected:

```text
ModuleNotFoundError: No module named 'ai_watch_agent.config'
```

- [ ] **Step 3: Implement config**

Create `ai_watch_agent/config.py`:

```python
from __future__ import annotations

import os
from dataclasses import dataclass


def _bool(value: str | None, default: bool) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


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
            use_mock_collector=_bool(os.getenv("AI_WATCH_USE_MOCK_COLLECTOR"), True),
        )
```

- [ ] **Step 4: Implement Tavily collector**

Create `ai_watch_agent/collectors/tavily.py`:

```python
from __future__ import annotations

import httpx

from ai_watch_agent.models import SourceItem, stable_id, utc_now


class TavilyCollector:
    def __init__(self, api_key: str):
        self.api_key = api_key

    def collect(self, query_plan: list[dict]) -> list[dict]:
        items: list[dict] = []
        for plan in query_plan:
            items.extend(self._search(plan))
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
        results = payload.get("results", [])

        items: list[dict] = []
        for result in results:
            url = result.get("url")
            content = result.get("content") or result.get("title") or ""
            source_id = stable_id("source", f"{plan['query_id']}:{url}:{content[:80]}")
            item = SourceItem(
                source_id=source_id,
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
```

- [ ] **Step 5: Run tests**

Run:

```powershell
pytest tests/test_config.py -v
```

Expected:

```text
2 passed
```

- [ ] **Step 6: Commit**

```powershell
git add ai_watch_agent/config.py ai_watch_agent/collectors/tavily.py tests/test_config.py
git commit -m "feat: add config and tavily collector"
```

### Task 12: LangGraph Workflow

**Files:**

- Create: `ai_watch_agent/graph.py`
- Test: `tests/test_graph_flow.py`

- [ ] **Step 1: Write graph flow test**

Create `tests/test_graph_flow.py`:

```python
from ai_watch_agent.graph import run_turn
from ai_watch_agent.state import empty_state


def test_graph_flow_add_target_then_generate_report():
    state = empty_state("demo")

    state = run_turn(state, "帮我追踪 Claude")
    assert [target["canonical_name"] for target in state["tracking_targets"] if target["status"] == "active"] == ["Claude"]

    state = run_turn(state, "生成完整报告")

    assert "## Claude 舆情报告" in state["report"]
    assert state["evidence_groups"]
    assert state["report_quality_score"] > 0
```

- [ ] **Step 2: Run test to verify failure**

Run:

```powershell
pytest tests/test_graph_flow.py -v
```

Expected:

```text
ModuleNotFoundError: No module named 'ai_watch_agent.graph'
```

- [ ] **Step 3: Implement workflow runner**

Create `ai_watch_agent/graph.py`:

```python
from __future__ import annotations

from ai_watch_agent.collectors.mock import MockCollector
from ai_watch_agent.config import Settings
from ai_watch_agent.nodes.cleaner import cleaner_node
from ai_watch_agent.nodes.evidence_aggregator import classifier_node, evidence_aggregator_node
from ai_watch_agent.nodes.intent_parser import intent_parser_node
from ai_watch_agent.nodes.query_planner import query_planner_node
from ai_watch_agent.nodes.report_generator import report_generator_node
from ai_watch_agent.nodes.target_manager import target_manager_node


TARGET_ONLY_INTENTS = {"add_target", "remove_target", "update_target", "list_targets", "unknown"}


def run_turn(state: dict, message: str, settings: Settings | None = None) -> dict:
    settings = settings or Settings()
    next_state = dict(state)
    next_state["messages"] = [*state.get("messages", []), {"role": "user", "content": message}]

    next_state.update(intent_parser_node(next_state))
    next_state.update(target_manager_node(next_state))

    intent_type = next_state.get("user_intent", {}).get("intent_type")
    if intent_type in TARGET_ONLY_INTENTS:
        return next_state

    next_state.update(query_planner_node(next_state))

    collector = MockCollector()
    raw_items = collector.collect(next_state["query_plan"])
    next_state["raw_items"] = [*next_state.get("raw_items", []), *raw_items]

    next_state.update(cleaner_node(next_state))
    next_state.update(classifier_node(next_state))
    next_state.update(evidence_aggregator_node(next_state))
    next_state.update(report_generator_node(next_state))
    return next_state
```

This runner is intentionally deterministic. Add actual LangGraph `StateGraph` wiring after the MVP behavior is tested.

- [ ] **Step 4: Run graph flow test**

Run:

```powershell
pytest tests/test_graph_flow.py -v
```

Expected:

```text
1 passed
```

- [ ] **Step 5: Run all tests**

Run:

```powershell
pytest -v
```

Expected:

```text
all tests passed
```

- [ ] **Step 6: Commit**

```powershell
git add ai_watch_agent/graph.py tests/test_graph_flow.py
git commit -m "feat: wire backend workflow"
```

### Task 13: CLI Entrypoint

**Files:**

- Create: `ai_watch_agent/app.py`
- Test: manual CLI run

- [ ] **Step 1: Create CLI**

Create `ai_watch_agent/app.py`:

```python
from __future__ import annotations

import argparse
import json
from pathlib import Path

from ai_watch_agent.graph import run_turn
from ai_watch_agent.state import empty_state


def _state_path(thread_id: str) -> Path:
    state_dir = Path(".ai_watch_agent_state")
    state_dir.mkdir(exist_ok=True)
    return state_dir / f"{thread_id}.json"


def _load_state(thread_id: str) -> dict:
    path = _state_path(thread_id)
    if not path.exists():
        return empty_state(thread_id)
    return json.loads(path.read_text(encoding="utf-8"))


def _save_state(state: dict) -> None:
    path = _state_path(state["thread_id"])
    path.write_text(json.dumps(state, ensure_ascii=False, default=str, indent=2), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="AI Watch Agent backend CLI")
    parser.add_argument("message", help="User message")
    parser.add_argument("--thread-id", default="default", help="Session thread id")
    args = parser.parse_args()

    state = _load_state(args.thread_id)
    state = run_turn(state, args.message)
    _save_state(state)

    if state.get("report"):
        print(state["report"])
    else:
        active_targets = [
            target["canonical_name"]
            for target in state.get("tracking_targets", [])
            if target.get("status") == "active"
        ]
        print("当前追踪目标：" + ("、".join(active_targets) if active_targets else "无"))


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Run CLI target command**

Run:

```powershell
python -m ai_watch_agent.app "帮我追踪 Claude 和 Gemini" --thread-id demo
```

Expected:

```text
当前追踪目标：Claude、Gemini
```

- [ ] **Step 3: Run CLI report command**

Run:

```powershell
python -m ai_watch_agent.app "生成完整报告" --thread-id demo
```

Expected:

```text
# AI Watch Agent 舆情报告
## Claude 舆情报告
...
## Gemini 舆情报告
...
```

- [ ] **Step 4: Commit**

```powershell
git add ai_watch_agent/app.py
git commit -m "feat: add backend cli"
```

Before committing, add `.ai_watch_agent_state/` to `.gitignore` if the repository has or needs one.

### Task 14: Add Git Ignore For Local State

**Files:**

- Create or modify: `.gitignore`

- [ ] **Step 1: Create or update `.gitignore`**

Create `.gitignore` if it does not exist:

```text
.env
.venv/
__pycache__/
.pytest_cache/
.ai_watch_agent_state/
*.pyc
```

If `.gitignore` already exists, append only missing lines from the list above.

- [ ] **Step 2: Verify ignored state**

Run:

```powershell
git status --short
```

Expected:

```text
.ai_watch_agent_state is not listed
```

- [ ] **Step 3: Commit**

```powershell
git add .gitignore ai_watch_agent/app.py
git commit -m "chore: ignore local runtime state"
```

### Task 15: Optional LangGraph StateGraph Wiring

**Files:**

- Modify: `ai_watch_agent/graph.py`
- Test: `tests/test_graph_flow.py`

- [ ] **Step 1: Add LangGraph builder next to deterministic runner**

Modify `ai_watch_agent/graph.py` by adding:

```python
from langgraph.graph import END, StateGraph

from ai_watch_agent.state import AgentState


def _route_after_targets(state: dict) -> str:
    intent_type = state.get("user_intent", {}).get("intent_type")
    if intent_type in TARGET_ONLY_INTENTS:
        return "end"
    return "plan"


def collect_node(state: dict) -> dict:
    collector = MockCollector()
    return {"raw_items": collector.collect(state.get("query_plan", []))}


def build_graph():
    graph = StateGraph(AgentState)
    graph.add_node("intent_parser", intent_parser_node)
    graph.add_node("target_manager", target_manager_node)
    graph.add_node("query_planner", query_planner_node)
    graph.add_node("collect", collect_node)
    graph.add_node("cleaner", cleaner_node)
    graph.add_node("classifier", classifier_node)
    graph.add_node("evidence", evidence_aggregator_node)
    graph.add_node("report", report_generator_node)

    graph.set_entry_point("intent_parser")
    graph.add_edge("intent_parser", "target_manager")
    graph.add_conditional_edges(
        "target_manager",
        _route_after_targets,
        {
            "end": END,
            "plan": "query_planner",
        },
    )
    graph.add_edge("query_planner", "collect")
    graph.add_edge("collect", "cleaner")
    graph.add_edge("cleaner", "classifier")
    graph.add_edge("classifier", "evidence")
    graph.add_edge("evidence", "report")
    graph.add_edge("report", END)
    return graph.compile()
```

- [ ] **Step 2: Keep `run_turn` passing**

Run:

```powershell
pytest tests/test_graph_flow.py -v
```

Expected:

```text
1 passed
```

- [ ] **Step 3: Add graph compile test**

Append to `tests/test_graph_flow.py`:

```python
def test_build_graph_compiles():
    from ai_watch_agent.graph import build_graph

    app = build_graph()

    assert app is not None
```

- [ ] **Step 4: Run graph tests**

Run:

```powershell
pytest tests/test_graph_flow.py -v
```

Expected:

```text
2 passed
```

- [ ] **Step 5: Commit**

```powershell
git add ai_watch_agent/graph.py tests/test_graph_flow.py
git commit -m "feat: add langgraph state graph"
```

## 4. Verification Checklist

Run these commands after all tasks:

```powershell
pytest -v
```

Expected:

```text
all tests passed
```

Run:

```powershell
python -m ai_watch_agent.app "帮我追踪 Claude 和 GPT-4o" --thread-id acceptance
python -m ai_watch_agent.app "把 Gemini 也加进去" --thread-id acceptance
python -m ai_watch_agent.app "去掉 GPT-4o" --thread-id acceptance
python -m ai_watch_agent.app "生成最近的完整舆情报告" --thread-id acceptance
```

Expected:

```text
The final report contains Claude and Gemini.
The final report does not contain a new GPT-4o section.
Each included conclusion shows source count and credibility.
```

## 5. Post-MVP Follow-Up Tasks

Do these only after the MVP loop passes:

- Replace deterministic intent parser with an LLM-backed parser that returns the same JSON schema.
- Add Reddit JSON collector with request interval and User-Agent.
- Add HuggingFace Hub collector for model cards.
- Add GitHub collector for releases and issues.
- Add real Twitter/X collector only after API access is confirmed.
- Add SQLite or Postgres checkpointer for cross-process session persistence.
- Add Report QA node that removes unsupported claims.

## 6. Self-Review

Spec coverage:

- Dynamic target management is covered by Tasks 4, 5, 12, and 13.
- Session-level state is covered by Tasks 3, 12, and 13.
- Query planning is covered by Task 6.
- Multi-source collection is started with the collector interface and mock collector in Task 7, with Tavily in Task 11.
- Deduplication and cleaning are covered by Task 8.
- Evidence and credibility are covered by Task 9.
- Markdown report generation is covered by Task 10.
- LangGraph wiring is covered by Task 15.
- Production persistence is intentionally deferred to Post-MVP because the first goal is a local Python backend MVP.

Placeholder scan:

- No unresolved placeholder markers or undefined implementation steps remain.
- External API collectors beyond Tavily are explicitly listed as Post-MVP follow-up tasks.

Type consistency:

- `TrackingTarget`, `QueryPlan`, `SourceItem`, `ClassifiedItem`, and `EvidenceGroup` are defined in Task 2 and reused consistently.
- State field names match the architecture document: `tracking_targets`, `query_plan`, `raw_items`, `cleaned_items`, `classified_items`, `evidence_groups`, `report`, `errors`.

## 7. Execution Handoff

Plan complete and saved to `docs/superpowers/plans/2026-05-05-ai-watch-agent-python-backend.md`.

Two execution options:

1. **Subagent-Driven (recommended)** - dispatch a fresh subagent per task, review between tasks, fast iteration.
2. **Inline Execution** - execute tasks in this session using executing-plans, batch execution with checkpoints.
