# AI Watch Agent 架构设计文档

> 基于 `AI_Watch_Agent_PRD_updated.md` 编写  
> 文档版本：v1.0  
> 文档状态：草稿  
> 适用阶段：MVP 到 v1.0 实现

---

## 1. 文档目标

本文档描述 AI Watch Agent 的技术架构、核心模块、状态流转、数据模型、外部依赖和可靠性设计，用于指导后续开发、评审和测试。

AI Watch Agent 是一个面向 AI 产品舆情监控的多轮对话 Agent。用户通过自然语言指定追踪目标，系统在同一 session 内维护目标列表和历史上下文，并从 X/Twitter、Reddit、GitHub、HuggingFace、官方博客和 Web 搜索等来源采集信息，经过清洗、分类、证据聚合和可信度评分后，生成结构化 Markdown 报告。

## 2. 架构目标

### 2.1 设计目标

- 支持多轮对话中的动态目标管理。
- 支持同一 session 内的 State 持久化和上下文累积。
- 支持多数据源并发采集，并允许单个数据源失败。
- 在报告生成前建立证据层，避免无来源、不可追溯的总结。
- 将确定性流程和局部 LLM 推理结合，降低 Agent 随机工具调用带来的不稳定性。
- 让各数据源、分类器、聚合器和持久化后端可以独立替换。

### 2.2 非目标

v1.0 不覆盖以下能力：

- 跨 session 的长期用户画像记忆。
- 自动定时监控和推送通知。
- 可视化仪表盘。
- 微博、知乎等中文平台采集。
- 企业级权限系统和多租户隔离。

## 3. 总体架构

系统采用三层结构：

| 层级 | 主要组件 | 职责 |
|---|---|---|
| 对话接入层 | CLI / API / Chat Interface、`thread_id` | 接收用户输入，注入 session 标识，返回最终结果 |
| Agent 编排层 | LangGraph `StateGraph`、节点、条件路由、Checkpointer | 管理工作流、状态读写、节点执行和异常收敛 |
| 工具与数据层 | Collector、Cleaner、Classifier、Evidence Aggregator、Report Generator | 采集外部数据，标准化处理，生成证据和报告 |

```mermaid
flowchart TD
    U[User] --> A[Conversation Adapter]
    A --> B[LangGraph StateGraph]
    B --> C[Intent Parser]
    C --> D[Target Manager]
    D --> E{Route}
    E -->|目标管理| R1[Return Current Targets]
    E -->|生成报告| F[Query Planner]
    F --> G1[X/Twitter Collector]
    F --> G2[Reddit Collector]
    F --> G3[GitHub/HuggingFace Collector]
    F --> G4[Web Search Collector]
    G1 --> H[Dedup & Clean]
    G2 --> H
    G3 --> H
    G4 --> H
    H --> I[Topic & Sentiment Classifier]
    I --> J[Evidence Aggregator]
    J --> K[Report Generator]
    K --> L[Report QA]
    L --> M[Final Response]
    B <--> S[Checkpointer]
```

## 4. 核心设计原则

### 4.1 确定性流程优先

舆情监控的主流程相对固定，因此系统不采用完全自由的 ReAct Agent。LLM 只参与需要语言理解或生成的局部任务，例如意图识别、搜索词规划、主题情绪判断、报告生成和报告 QA。

### 4.2 State 是唯一事实来源

所有节点通过统一的 `AgentState` 读取和写入数据。节点之间不通过隐式全局变量传递信息，避免状态漂移。

### 4.3 采集和分析解耦

Collector 只负责获取和标准化外部原始数据，不直接输出结论。结论必须经过清洗、分类、证据聚合和可信度评分。

### 4.4 证据先于结论

最终报告中的核心判断必须能回溯到 `EvidenceGroup`。没有证据支持的推断需要删除、降级或显式标记为推测。

### 4.5 部分失败可接受

单个外部 API 失败不应中断整条报告链路。系统记录错误，继续使用其他来源生成 partial report，并在报告中披露缺失数据源。

## 5. LangGraph 工作流设计

### 5.1 State 定义

```python
from typing import Annotated, TypedDict
import operator

class AgentState(TypedDict):
    messages: Annotated[list, operator.add]
    thread_id: str
    user_intent: str
    tracking_targets: list[dict]
    query_plan: list[dict]
    raw_items: Annotated[list[dict], operator.add]
    cleaned_items: list[dict]
    classified_items: list[dict]
    evidence_groups: list[dict]
    report: str
    report_quality_score: float
    errors: Annotated[list[dict], operator.add]
```

字段设计说明：

| 字段 | 更新策略 | 说明 |
|---|---|---|
| `messages` | 追加 | 保存完整对话历史 |
| `tracking_targets` | 覆盖 | 保存当前仍在追踪的目标 |
| `query_plan` | 覆盖 | 保存本轮生成的搜索计划 |
| `raw_items` | 追加 | 保存所有采集到的原始数据 |
| `cleaned_items` | 覆盖 | 保存本轮清洗后的数据 |
| `classified_items` | 覆盖 | 保存本轮分类和评分后的数据 |
| `evidence_groups` | 覆盖 | 保存本轮聚合后的证据组 |
| `report` | 覆盖 | 保存最新报告 |
| `errors` | 追加 | 保存外部调用和节点错误 |

### 5.2 节点职责

| 节点 | 是否使用 LLM | 输入 | 输出 | 职责 |
|---|---|---|---|---|
| Intent Parser | 是 | 最新用户消息、历史目标 | `user_intent` | 判断用户意图和任务类型 |
| Target Manager | 部分使用 | `user_intent`、`tracking_targets` | 新目标列表 | 增加、删除、查询追踪目标 |
| Query Planner | 是 | 目标列表、任务类型 | `query_plan` | 为不同来源生成标准化搜索任务 |
| Collectors | 否 | `query_plan` | `raw_items` | 并发调用外部 API 或搜索服务 |
| Dedup & Clean | 否 | `raw_items` | `cleaned_items` | 去重、过滤、字段标准化 |
| Topic & Sentiment Classifier | 是 | `cleaned_items` | `classified_items` | 识别主题、情绪、相关性 |
| Evidence Aggregator | 部分使用 | `classified_items` | `evidence_groups` | 聚合同类证据，计算可信度 |
| Report Generator | 是 | `evidence_groups`、目标列表 | `report` | 生成 Markdown 报告 |
| Report QA | 是 | `report`、`evidence_groups` | 修正后报告、质量分 | 检查来源、事实/观点边界和覆盖度 |

### 5.3 条件路由

```mermaid
flowchart TD
    A[Intent Parser] --> B[Target Manager]
    B --> C{Intent Type}
    C -->|add_target| D[Return Targets]
    C -->|remove_target| D
    C -->|list_targets| D
    C -->|full_report| E[Query Planner]
    C -->|community_only| E
    C -->|release_only| E
    E --> F[Collectors]
    F --> G[Dedup & Clean]
    G --> H[Classifier]
    H --> I[Evidence Aggregator]
    I --> J[Report Generator]
    J --> K[Report QA]
```

路由规则：

| 用户意图 | 执行路径 |
|---|---|
| 添加目标 | Intent Parser → Target Manager → Final Response |
| 删除目标 | Intent Parser → Target Manager → Final Response |
| 查询当前目标 | Intent Parser → Target Manager → Final Response |
| 生成完整报告 | Intent Parser → Target Manager → Query Planner → Collectors → Clean → Classify → Evidence → Report → QA |
| 只看社区反馈 | 仅生成 community 相关 query plan，后续流程不变 |
| 只看发布动态 | 仅执行 release / official / GitHub 相关 collector，后续流程不变 |

## 6. 模块设计

### 6.1 Conversation Adapter

职责：

- 接收用户输入。
- 生成或透传 `thread_id`。
- 调用 LangGraph app。
- 将最终报告或目标列表返回给用户。

MVP 可以先实现为 CLI 或简单 Python 函数，后续再封装为 HTTP API。

### 6.2 Intent Parser

职责：

- 判断用户是目标管理、报告生成还是查询状态。
- 从自然语言中抽取产品名和操作。
- 输出结构化意图。

建议输出结构：

```json
{
  "intent_type": "full_report",
  "targets_to_add": ["Claude"],
  "targets_to_remove": [],
  "report_scope": "full",
  "time_range": "recent"
}
```

### 6.3 Target Manager

职责：

- 维护当前 session 的追踪目标。
- 对新增目标生成 `target_id`、标准名、别名和加入时间。
- 将删除操作表示为 `status = "removed"`，或在简化版中直接从活动列表移除。

MVP 可以只维护 `list[str]`。当需要更强可追溯性时，再升级为 `TrackingTarget` 对象。

### 6.4 Query Planner

职责：

- 根据目标和报告范围生成多个 `QueryPlan`。
- 固定搜索模板，降低 LLM 自由发挥带来的查询漂移。
- 为不同来源设置 `purpose`、`max_results` 和优先级。

搜索模板：

| 目的 | 模板 |
|---|---|
| 社区讨论 | `{product} discussion experience review` |
| 评测比较 | `{product} benchmark vs comparison score performance` |
| 发布动态 | `{product} new release update announcement changelog` |
| 负面舆情 | `{product} issues problems criticism failure` |

### 6.5 Collectors

Collector 统一输入 `QueryPlan`，统一输出 `SourceItem`。

| Collector | 来源 | 主要用途 | MVP 策略 |
|---|---|---|---|
| X/Twitter Collector | Twitter API v2 或 Tavily 搜索 | 热点传播、短期情绪 | 优先用 Tavily 替代真实 API |
| Reddit Collector | Reddit JSON API | 技术社区反馈 | 使用公开 JSON endpoint |
| GitHub Collector | GitHub Release / Issues | 发布动态、开发者问题 | 使用公开 API |
| HuggingFace Collector | HuggingFace Hub API | 模型元数据、Model Card | 使用公开 API |
| Web Search Collector | Tavily API | 新闻、博客、评测补充 | Week 1 MVP 主数据源 |

Collector 约束：

- 不直接生成报告结论。
- 失败时返回结构化错误，写入 `errors`。
- 每个外部请求最多重试 3 次。
- 对 Reddit 等来源设置合理 User-Agent 和请求间隔。

### 6.6 Dedup & Clean

职责：

- 按 URL 去重。
- 过滤无关、广告、内容过短数据。
- 标准化平台名、时间、标题、作者和互动字段。
- 截断过长内容，保留摘要和原始链接。

去重策略：

| 对象 | 策略 |
|---|---|
| 相同 URL | 直接去重 |
| 相似标题 | 标题归一化后比较 |
| 相似正文 | MVP 使用关键词和哈希，后续可升级 embedding |
| 同一发布事件 | 按产品名、日期、关键词聚合 |

### 6.7 Topic & Sentiment Classifier

职责：

- 给每条 `SourceItem` 标注主题。
- 判断情绪倾向。
- 计算相关性分数。
- 标记噪音数据。

建议主题集合：

- `pricing`
- `performance`
- `release`
- `benchmark`
- `bug`
- `api`
- `user_experience`
- `competition`
- `risk`

MVP 可以使用 LLM 批量分类；当数据量变大后，再考虑规则和模型结合。

### 6.8 Evidence Aggregator

职责：

- 将多个 `ClassifiedItem` 聚合为 `EvidenceGroup`。
- 抽取每个证据组的核心 claim。
- 计算可信度分数和等级。
- 决定是否进入最终报告。

可信度计算：

```text
credibility_score =
  source_authority * 0.35 +
  cross_validation * 0.25 +
  recency * 0.15 +
  engagement_quality * 0.15 +
  content_completeness * 0.10
```

可信度等级：

| 分数区间 | 等级 | 报告处理 |
|---|---|---|
| `0.80 - 1.00` | `high` | 可作为核心结论 |
| `0.60 - 0.79` | `medium_high` | 可作为主要观察 |
| `0.40 - 0.59` | `medium` | 标记为社区观点 |
| `0.20 - 0.39` | `low` | 仅作为参考 |
| `< 0.20` | 过滤 | 默认不进入报告 |

### 6.9 Report Generator

职责：

- 基于 `EvidenceGroup` 生成结构化 Markdown。
- 每个追踪产品生成一份报告。
- 在结论中呈现证据摘要、来源数量、可信度等级和风险提示。

报告结构：

```markdown
## {产品名} 舆情报告

### 产品概览

### 发布动态

### 社区讨论热点

### 评测 & 横向比较

### 值得关注
```

### 6.10 Report QA

职责：

- 检查关键结论是否绑定证据。
- 检查官方事实和社区观点是否混淆。
- 删除或降级无证据推断。
- 检查报告是否披露数据源缺失。
- 输出 `report_quality_score`。

QA 规则：

| 检查项 | 规则 |
|---|---|
| 来源支撑 | 每个关键结论至少关联一个 `EvidenceGroup` |
| 事实/观点区分 | 官方事实和社区反馈分开表述 |
| 数据不足披露 | 某类来源为空时必须说明 |
| 覆盖度 | 完整报告至少覆盖 3 类信息 |
| 过度推断 | 没有证据的预测删除或标记为推测 |

## 7. 数据模型

### 7.1 TrackingTarget

```python
class TrackingTarget(BaseModel):
    target_id: str
    canonical_name: str
    aliases: list[str]
    category: Literal["model", "agent", "app", "framework", "company", "unknown"]
    added_at: datetime
    status: Literal["active", "removed"]
```

### 7.2 QueryPlan

```python
class QueryPlan(BaseModel):
    query_id: str
    product_name: str
    source: Literal["x", "reddit", "github", "huggingface", "official_blog", "web"]
    query: str
    purpose: Literal["product_info", "community", "benchmark", "release", "risk"]
    max_results: int = 20
    priority: Literal["high", "medium", "low"] = "medium"
    created_at: datetime
```

### 7.3 SourceItem

```python
class SourceItem(BaseModel):
    source_id: str
    product_name: str
    platform: Literal["x", "reddit", "github", "huggingface", "official_blog", "web"]
    source_type: Literal["official", "community", "media", "benchmark", "user_feedback", "unknown"]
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
```

### 7.4 ClassifiedItem

```python
class ClassifiedItem(SourceItem):
    topics: list[str]
    sentiment: Literal["positive", "neutral", "negative", "mixed", "unknown"]
    sentiment_score: float
    relevance_score: float
    credibility_score: float
    is_noise: bool
    noise_reason: str | None
```

### 7.5 EvidenceGroup

```python
class EvidenceGroup(BaseModel):
    evidence_group_id: str
    product_name: str
    topic: str
    claim: str
    sentiment: Literal["positive", "neutral", "negative", "mixed", "unknown"]
    source_ids: list[str]
    source_count: int
    source_types: list[str]
    representative_sources: list[dict]
    credibility_score: float
    confidence_level: Literal["high", "medium_high", "medium", "low"]
    first_seen_at: datetime | None
    latest_seen_at: datetime | None
    should_include_in_report: bool
```

## 8. 持久化设计

### 8.1 开发阶段

开发阶段使用 LangGraph `MemorySaver`：

- 零配置。
- 适合本地调试。
- 进程退出后数据丢失。

### 8.2 生产阶段

生产阶段建议使用 `SqliteSaver` 或 `PostgresSaver`。

| 方案 | 适用场景 | 优点 | 限制 |
|---|---|---|---|
| SqliteSaver | 单机部署、个人工具 | 简单、无需额外服务 | 并发和扩展性有限 |
| PostgresSaver | 多用户、服务化部署 | 稳定、可扩展、易查询 | 需要数据库运维 |

### 8.3 数据表

建议表结构：

| 表名 | 用途 |
|---|---|
| `sessions` | 存储 `thread_id` 和更新时间 |
| `tracking_targets` | 存储 session 内追踪目标 |
| `query_plans` | 存储搜索计划 |
| `source_items` | 存储采集数据 |
| `classified_items` | 存储分类结果 |
| `evidence_groups` | 存储证据组 |
| `reports` | 存储最终报告 |

MVP 阶段可以只依赖 Checkpointer 保存 State，不单独落业务表。

## 9. 外部依赖和配置

### 9.1 外部服务

| 服务 | 用途 | 是否 MVP 必需 |
|---|---|---|
| LLM API | 意图识别、分类、报告生成 | 是 |
| Tavily API | Web 搜索、MVP 数据源 | 是 |
| Reddit JSON API | 社区讨论 | 是 |
| Twitter API v2 | 社交媒体讨论 | 否，可后置 |
| GitHub API | Release / Issues | 否，可用公开接口 |
| HuggingFace Hub API | 模型元数据 | 是 |

### 9.2 环境变量

建议配置：

```text
LLM_API_KEY=
TAVILY_API_KEY=
TWITTER_BEARER_TOKEN=
GITHUB_TOKEN=
REDDIT_USER_AGENT=AIWatchAgent/0.1
```

原则：

- API Key 只能通过环境变量注入。
- 不允许硬编码密钥。
- 缺失非必需 API Key 时，系统降级到可用数据源。

## 10. 并发和失败处理

### 10.1 并发策略

Query Planner 为每个目标生成多个 `QueryPlan`。Collectors 可按数据源和产品并发执行。

并发粒度：

- 不同产品之间可以并发。
- 同一产品的不同数据源可以并发。
- 同一平台内部需要遵守限流策略。

### 10.2 重试策略

外部 API 调用统一使用指数退避：

| 尝试次数 | 等待时间 |
|---|---|
| 第 1 次失败 | 1 秒 |
| 第 2 次失败 | 2 秒 |
| 第 3 次失败 | 4 秒 |

达到重试上限后：

- 写入 `errors`。
- 标记对应数据源失败。
- 继续后续流程。
- 在报告中披露数据源缺失。

### 10.3 错误对象

```json
{
  "node": "reddit_collector",
  "source": "reddit",
  "product_name": "Claude",
  "error_type": "rate_limit",
  "message": "HTTP 429",
  "retry_count": 3,
  "created_at": "2026-05-05T12:00:00Z"
}
```

## 11. 安全与隐私

- API 密钥必须通过环境变量配置。
- 不存储不必要的用户个人信息。
- 对社交媒体内容只保存分析所需字段。
- 报告中优先引用来源链接和摘要，不大段复制原文。
- 遵守 Twitter/X、Reddit、GitHub 和 HuggingFace 的服务条款。
- 日志中不得输出 API Key、Bearer Token 或完整授权头。

## 12. 可观测性

建议记录以下指标：

| 指标 | 说明 |
|---|---|
| `report_generation_latency` | 单次报告生成总耗时 |
| `collector_success_rate` | Collector 成功率 |
| `collector_error_count` | 按来源统计错误数量 |
| `source_item_count` | 每次采集的数据量 |
| `evidence_group_count` | 生成的证据组数量 |
| `report_quality_score` | QA 后报告质量分 |
| `empty_source_rate` | 空数据源比例 |

日志建议按 `thread_id` 贯穿整条链路，便于调试单次 session。

## 13. 测试策略

### 13.1 单元测试

重点覆盖：

- 目标添加、删除和查询。
- QueryPlan 生成。
- URL 去重和噪音过滤。
- 可信度评分边界。
- 报告 QA 规则。

### 13.2 集成测试

重点覆盖：

- 同一 `thread_id` 下多轮目标管理不丢失。
- 一个 Collector 失败时仍能生成 partial report。
- 空结果时报告中有明确说明。
- 多产品并发采集后数据不串目标。

### 13.3 回归样例

建议维护固定输入：

```text
帮我追踪 Claude 和 GPT-4o
把 Gemini 也加进去
去掉 GPT-4o
生成最近的完整舆情报告
```

预期结果：

- 最终目标为 Claude、Gemini。
- 报告不包含 GPT-4o 的新增采集任务。
- 报告至少包含社区讨论、发布动态、产品概览三类信息。

## 14. MVP 实现路线

### 阶段 1：最小闭环

目标：跑通从用户输入到 Markdown 报告的完整链路。

范围：

- `AgentState`
- Intent Parser
- Target Manager
- Query Planner
- Tavily Web Search Collector
- 简化版 Cleaner
- 简化版 Evidence Aggregator
- Report Generator
- MemorySaver

验收：

- 用户能添加目标。
- 用户能生成一份有来源摘要的报告。
- 同一 `thread_id` 下目标不丢失。

### 阶段 2：多数据源增强

目标：补齐 PRD 中的主要数据源。

范围：

- Reddit Collector
- HuggingFace Collector
- GitHub Collector
- Twitter API Collector
- 统一错误处理和重试

验收：

- 多平台数据能并发采集。
- 单个数据源失败时报告仍能生成。
- `errors` 中能看到失败原因。

### 阶段 3：证据层完善

目标：提升报告可信度和可复核性。

范围：

- ClassifiedItem
- 主题和情绪分类
- 可信度评分
- EvidenceGroup 聚合
- Report QA

验收：

- 核心结论都有关联证据。
- 低可信度内容不进入核心结论。
- 报告能区分官方事实和社区观点。

### 阶段 4：生产化

目标：支持稳定运行。

范围：

- SqliteSaver 或 PostgresSaver
- 结构化日志
- 指标采集
- 配置管理
- 文档和部署脚本

验收：

- 报告生成时间满足目标。
- 错误率和重试恢复率满足 PRD 指标。
- 进程重启后 session 状态可恢复。

## 15. 目录结构建议

```text
ai_watch_agent/
  app.py
  graph.py
  state.py
  config.py
  nodes/
    intent_parser.py
    target_manager.py
    query_planner.py
    cleaner.py
    classifier.py
    evidence_aggregator.py
    report_generator.py
    report_qa.py
  collectors/
    base.py
    tavily.py
    reddit.py
    twitter.py
    github.py
    huggingface.py
  models/
    tracking_target.py
    query_plan.py
    source_item.py
    classified_item.py
    evidence_group.py
    report_section.py
  prompts/
    intent_parser.md
    query_planner.md
    classifier.md
    report_generator.md
    report_qa.md
  tests/
    test_target_manager.py
    test_query_planner.py
    test_cleaner.py
    test_evidence_aggregator.py
    test_graph_memory.py
```

## 16. 关键权衡

### 16.1 ReAct Agent vs 固定工作流

选择固定工作流加局部 LLM 决策。

原因：

- 舆情监控流程明确。
- 固定流程更容易测试和复现。
- 工具调用更可控。
- 证据层和 QA 可以作为强制步骤。

代价：

- 灵活性低于完全自由的 Agent。
- 新增任务类型时需要补充路由和节点。

### 16.2 MemorySaver vs 数据库持久化

MVP 使用 MemorySaver，生产切换到 SqliteSaver 或 PostgresSaver。

原因：

- MVP 阶段优先验证功能闭环。
- Checkpointer 接口可以平滑替换。

代价：

- MemorySaver 不适合进程重启和多实例部署。

### 16.3 Tavily 优先 vs 直接接入所有平台 API

MVP 优先使用 Tavily 和公开 API。

原因：

- 降低初始实现成本。
- 避免 Twitter API 额度和权限阻塞。
- 更快验证报告质量。

代价：

- 数据完整性和实时性不如官方平台 API。
- 来源字段需要更谨慎地标准化。

## 17. 待确认问题

- MVP 第一版是否必须接入真实 Twitter API，还是允许 Tavily 替代 X/Twitter 搜索。
- LLM 供应商和模型是否固定为 Claude `claude-sonnet-4-20250514`。
- 报告输出是否只需要 Markdown，还是需要同时保存 JSON 结构化报告。
- 生产阶段优先使用 SQLite 还是 PostgreSQL。
- 是否需要支持中文产品名、中文报告和英文来源混合分析。
- 是否需要为每个证据组保留完整原文，还是只保留摘要和链接。

## 18. 验收标准

架构实现完成后，应满足：

- 能在同一 `thread_id` 下连续添加、删除和查询追踪目标。
- 能基于当前目标生成搜索计划。
- 能从至少 2 个数据源采集数据。
- Collector 局部失败不影响最终报告生成。
- 报告中的关键结论可以追溯到证据组。
- API Key 不出现在代码、日志或报告中。
- 完整报告生成时间在目标范围内逐步优化到 30 秒以内。

