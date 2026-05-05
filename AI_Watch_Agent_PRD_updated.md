# AI Watch Agent

> AI 产品舆情监控与分析系统 · 产品需求文档

| 字段 | 内容 |
|---|---|
| 文档版本 | v1.0 |
| 文档日期 | 2026年5月 |
| 文档状态 | 草稿 · 待评审 |
| 技术栈 | LangGraph · Python · Twitter API · Reddit API |

---

## 1. 产品概述

### 1.1 背景与目标

AI 产品市场迭代极快，新模型发布、评测数据、社区讨论每天大量产生。研究人员、产品经理和投资者需要花费大量时间手动追踪 Twitter、Reddit 等平台，信息分散且难以系统化分析。

AI Watch Agent 是一个基于 LangGraph ReAct 架构的智能舆情监控系统，通过多轮对话驱动，自动从 Twitter/X 和 Reddit 抓取指定 AI 产品的四类关键信息，并生成结构化分析报告。

> **核心价值主张**  
> 用户通过自然语言对话动态指定监控目标，Agent 自动并发抓取多平台数据，在同一 session 内持续积累上下文，最终生成涵盖产品概览、社区讨论、评测比较、发布动态的结构化报告。

### 1.2 目标用户

| 用户类型 | 核心诉求 | 使用频率 |
|---|---|---|
| AI 研究人员 | 追踪竞品模型技术进展与社区评价 | 每日 |
| 产品经理 | 了解用户对竞品的真实反馈与痛点 | 每周 2-3 次 |
| 投资分析师 | 监控 AI 公司产品动态与市场情绪 | 每周 |
| 技术媒体从业者 | 快速定位热点话题与数据支撑 | 按需 |

### 1.3 产品边界

#### 包含范围

- Twitter/X 和 Reddit 双平台数据抓取
- 四类信息收集：产品本身信息、社区讨论、评测比较、发布动态
- 多轮对话驱动的动态目标管理（session 内）
- 结构化 Markdown 报告生成
- 基于 thread_id 的 session 级记忆持久化

#### 不包含范围（v1.0）

- 跨 session 长期用户画像记忆
- 自动定时任务与推送通知
- 微博、知乎等国内平台数据源
- 可视化图表与仪表盘界面

---

## 2. 功能需求

### 2.1 核心功能模块

### F1 · 动态目标管理

用户在对话中通过自然语言指定、增加或删除监控目标，Agent 实时更新 State 中的 `tracking_targets` 字段，后续所有工具调用均基于最新列表执行。

| 用户输入示例 | Agent 行为 |
|---|---|
| 「帮我追踪 GPT-4o 和 Claude」 | 设置 `tracking_targets = [GPT-4o, Claude]` |
| 「把 Gemini 也加进去」 | 追加 Gemini，更新为三个目标 |
| 「去掉 GPT-4o，加上 Llama 3」 | 删除 GPT-4o，追加 Llama 3 |
| 「现在追踪哪些产品？」 | 列出当前 `tracking_targets` 列表 |

### F2 · 多平台数据抓取

Agent 根据用户意图并发调用多个工具，从 Twitter/X 和 Reddit 抓取目标产品的相关内容。每个工具职责单一，结果追加至 State 的 `collected_data` 字段。

| 工具名称 | 数据来源 | 信息类型 | 核心参数 |
|---|---|---|---|
| `fetch_product_info` | HuggingFace · 官网 | 产品基础信息 | `product_name` |
| `search_community` | Twitter + Reddit | 社区讨论 | `product_name`, `platform` |
| `search_benchmarks` | r/LocalLLaMA · Tavily | 评测比较 | `product_name` |
| `fetch_release_news` | GitHub · News API | 发布动态 | `product_name` |
| `update_tracking_targets` | 内部 State | 目标管理 | `targets: list[str]` |
| `generate_report` | 已收集数据 | 报告生成 | `targets`, `collected_data` |

### F3 · 报告生成

数据收集完成后，Agent 调用 `generate_report` 工具，基于 State 中所有已收集数据生成结构化报告，存储于 `State.report` 字段并呈现给用户。

#### 报告结构规范（每个追踪产品一份）

```markdown
## {产品名} 舆情报告

### 产品概览

版本、参数量、官方定位、核心能力

### 发布动态

最近发布的版本或公告（时间倒序）

### 社区讨论热点

Twitter / Reddit 热议话题，标注平台来源和情感倾向

### 评测 & 横向比较

跑分数据、与竞品对比的主要结论和数据来源

### 值得关注

异常讨论、负面声音、潜在风险或机遇
```

### 2.2 多轮对话记忆

系统使用 LangGraph 的 Checkpointer 机制实现 session 内记忆持久化。每次对话以 `thread_id` 标识，同一 `thread_id` 下的所有轮次共享 State，包括消息历史、追踪目标和收集数据。

| State 字段 | 类型 | 说明 |
|---|---|---|
| `messages` | `list[BaseMessage]`（追加） | 完整对话历史 |
| `tracking_targets` | `list[str]`（覆盖） | 当前追踪产品列表 |
| `collected_data` | `list[dict]`（追加） | 本 session 抓取数据 |
| `report` | `str`（覆盖） | 最新生成的报告 |

### 2.3 证据层与可信度设计

为了避免系统仅停留在“搜索 + 总结”的层面，AI Watch Agent 在报告生成前增加证据层设计。系统不会直接把抓取到的文本交给 LLM 总结，而是先对每条信息进行来源标注、主题归类、情绪判断和可信度评分，再基于证据聚合结果生成最终报告。

#### 2.3.1 设计目标

证据层的核心目标是提升报告的事实性、可解释性和可追溯性。

| 目标 | 说明 |
|---|---|
| 事实可追溯 | 每个核心结论都应绑定来源链接、平台和发布时间 |
| 观点可区分 | 区分官方事实、社区观点、媒体解读和用户反馈 |
| 风险可识别 | 对负面讨论、争议观点和异常热度进行单独标记 |
| 可信度可判断 | 根据来源类型、证据数量、互动数据和交叉验证结果给出可信度等级 |
| 报告可复核 | 用户可以根据证据列表回到原始来源进行人工确认 |

#### 2.3.2 来源类型划分

系统将抓取到的信息分为五类来源，不同来源在报告中的权重不同。

| 来源类型 | 示例来源 | 可信度权重 | 用途 |
|---|---|---:|---|
| 官方来源 | 官网、官方博客、GitHub Release、HuggingFace Model Card | 高 | 产品版本、发布时间、功能变更、参数信息 |
| 技术社区 | Reddit、Hacker News、GitHub Issues | 中高 | 开发者反馈、技术讨论、使用问题 |
| 社交媒体 | Twitter/X、Threads 等 | 中 | 热点传播、用户情绪、短期舆论变化 |
| 媒体/测评 | 技术媒体、benchmark 文章、第三方评测 | 中 | 横向比较、性能评价、行业观点 |
| 个人观点 | 普通用户发帖、评论、转发 | 低至中 | 使用体验、抱怨、主观评价 |

#### 2.3.3 可信度评分规则

每条信息进入报告前，需要计算一个 `credibility_score`，范围为 `0-1`。

| 评分因素 | 权重 | 说明 |
|---|---:|---|
| 来源权威性 | 35% | 官方来源、权威技术媒体、知名社区优先级更高 |
| 交叉验证程度 | 25% | 同一结论是否被多个独立来源支持 |
| 时间新鲜度 | 15% | 发布时间越接近当前分析时间，权重越高 |
| 互动质量 | 15% | 评论数、点赞数、回复质量、GitHub stars/issues 等 |
| 内容完整性 | 10% | 是否包含明确事实、上下文和可验证链接 |

#### 2.3.4 可信度等级

| 分数区间 | 等级 | 含义 | 报告处理方式 |
|---|---|---|---|
| `0.80 - 1.00` | 高 | 多来源验证或官方确认 | 可作为核心结论 |
| `0.60 - 0.79` | 中高 | 来源较可靠，但仍需补充验证 | 可作为主要观察 |
| `0.40 - 0.59` | 中 | 单一社区来源或证据有限 | 标记为“社区观点” |
| `0.20 - 0.39` | 低 | 个人观点、转发、缺少上下文 | 仅作为参考，不进入核心结论 |
| `< 0.20` | 极低 | 广告、噪音、无关内容 | 默认过滤 |

#### 2.3.5 证据聚合规则

系统在生成报告前，会对相似信息进行聚合，形成“证据组”。

| 聚合对象 | 聚合方式 |
|---|---|
| 相同 URL | 直接去重，仅保留一条 |
| 相似文本 | 使用文本相似度或 embedding 相似度进行合并 |
| 同一事件 | 按产品名、发布时间、关键词和来源类型聚合 |
| 同一观点 | 按主题、情绪和观点方向聚合 |
| 同一 benchmark | 按评测指标、模型名称和来源平台聚合 |

#### 2.3.6 报告中的证据呈现格式

最终报告中的核心结论应包含证据摘要，而不是只输出结论。

```markdown
### 关键发现 1：社区对 Claude 的长上下文能力评价较正面，但价格争议仍然存在

- 结论类型：社区反馈
- 涉及产品：Claude
- 情绪倾向：正面为主，伴随价格负面讨论
- 支撑证据：
  - Reddit 讨论 12 条
  - Twitter/X 相关帖子 8 条
  - 官方文档 1 条
- 可信度等级：中高
- 风险提示：样本主要来自技术社区，不能完全代表普通用户群体
```

#### 2.3.7 证据层输出字段

每个证据组输出以下字段，供报告生成模块调用：

| 字段 | 类型 | 说明 |
|---|---|---|
| `evidence_group_id` | `str` | 证据组唯一 ID |
| `product_name` | `str` | 对应产品名 |
| `topic` | `str` | 主题，例如价格、性能、发布、bug、竞品比较 |
| `claim` | `str` | 从证据中抽取出的核心观点或事实 |
| `source_count` | `int` | 支撑该观点的来源数量 |
| `source_types` | `list[str]` | 来源类型列表 |
| `sentiment` | `str` | 正面、中性、负面、混合 |
| `credibility_score` | `float` | 可信度分数 |
| `confidence_level` | `str` | 高 / 中高 / 中 / 低 |
| `representative_sources` | `list[dict]` | 代表性来源链接和摘要 |
| `should_include_in_report` | `bool` | 是否进入最终报告 |

---

## 3. 技术架构

### 3.1 架构概览

系统采用三层架构：对话层负责 session 管理，核心图层实现 ReAct 推理循环，工具层执行实际数据抓取与处理。

| 层级 | 核心组件 | 职责 |
|---|---|---|
| 对话层 | `thread_id + MemorySaver` | session 隔离与 State 持久化 |
| 核心图层 | `StateGraph + LLM Node + ToolNode` | ReAct 推理循环与条件路由 |
| 工具层 | 6 个 `@tool` 函数 | 数据抓取、分析与报告生成 |

### 3.2 技术选型

| 组件 | 选型 | 选择理由 |
|---|---|---|
| Agent 框架 | LangGraph 0.2+ | 原生支持 ReAct、条件边、State 持久化 |
| LLM | Claude `claude-sonnet-4-20250514` | 工具调用能力强，支持并发 `tool_call` |
| Twitter 数据 | Twitter API v2 | 官方 Recent Search，免费额度可用 |
| Reddit 数据 | Reddit JSON API | 无需 OAuth，直接访问 |
| 搜索补充 | Tavily API | v1.0 阶段替代社媒 API 快速验证 |
| 产品信息 | HuggingFace Hub API | AI 模型元数据权威来源 |
| 持久化（开发） | MemorySaver（内存） | 开发阶段零配置快速启动 |
| 持久化（生产） | SqliteSaver / PostgresSaver | 生产环境跨进程持久化 |

### 3.3 工具并发机制

LangGraph 的 ToolNode 原生支持并发执行：当 LLM 节点输出多个 `tool_call` 时，ToolNode 自动并发调用对应工具，无需额外配置。这使得同时抓取 Twitter、Reddit、GitHub 等多个数据源成为可能，显著降低单次查询延迟。

#### 并发执行示例

```text
用户：「分析 GPT-4o 最近的社区反馈和发布动态」

LLM 输出 3 个并发 tool_call：
  · search_community("GPT-4o", platform="both")
  · search_benchmarks("GPT-4o")
  · fetch_release_news("GPT-4o")

ToolNode 并发执行，结果同时追加到 State.collected_data
```

### 3.4 Agent 工作流设计

AI Watch Agent 采用“确定性工作流 + 局部 Agent 决策”的架构，而不是完全依赖 ReAct Agent 自由调用工具。对于舆情监控任务，整体流程相对固定，因此系统使用 LangGraph 将任务拆分为多个节点，每个节点负责明确的处理步骤；只有在目标解析、关键词扩展、报告生成等需要语言理解的环节引入 LLM。

#### 3.4.1 工作流设计原则

| 原则 | 说明 |
|---|---|
| 流程可控 | 固定核心流程，减少 Agent 随机调用工具导致的不稳定 |
| 状态可追踪 | 每个节点读取和更新统一 State，便于调试和复现 |
| 工具可替换 | X、Reddit、Tavily、GitHub 等数据源可以独立替换 |
| 部分失败可容忍 | 单个数据源失败不影响整体报告生成 |
| 结论有证据 | 报告生成前必须经过证据聚合和可信度评估 |

#### 3.4.2 整体工作流

```mermaid
flowchart TD
    A[User Query 用户输入] --> B[Intent Parser 意图识别]
    B --> C[Target Manager 目标管理]
    C --> D[Query Planner 搜索计划生成]
    D --> E1[X/Twitter Collector]
    D --> E2[Reddit Collector]
    D --> E3[GitHub/HuggingFace Collector]
    D --> E4[Web Search Collector]
    E1 --> F[Dedup & Clean 数据去重清洗]
    E2 --> F
    E3 --> F
    E4 --> F
    F --> G[Topic & Sentiment Classifier 主题与情绪识别]
    G --> H[Evidence Aggregator 证据聚合与可信度评分]
    H --> I[Report Generator 报告生成]
    I --> J[Report QA 报告质量检查]
    J --> K[Final Response 返回用户]
```

#### 3.4.3 节点说明

| 节点 | 输入 | 输出 | 是否使用 LLM | 说明 |
|---|---|---|---|---|
| Intent Parser | 用户消息 | 用户意图、任务类型 | 是 | 判断用户是新增目标、删除目标、生成报告还是查询当前状态 |
| Target Manager | 用户意图、当前目标列表 | 更新后的 `tracking_targets` | 部分使用 | 维护当前 session 中追踪的产品列表 |
| Query Planner | 产品列表、任务类型 | 标准化搜索关键词 | 是 | 为不同平台生成搜索词 |
| Collectors | 搜索关键词 | 原始数据列表 | 否 | 调用外部 API 或搜索工具抓取数据 |
| Dedup & Clean | 原始数据列表 | 清洗后的数据 | 否 | 去重、过滤无关内容、标准化字段 |
| Topic & Sentiment Classifier | 清洗数据 | 主题标签、情绪标签 | 是 | 识别讨论主题和情绪倾向 |
| Evidence Aggregator | 已分类数据 | 证据组 | 部分使用 | 聚合同类观点，计算可信度 |
| Report Generator | 证据组、产品列表 | Markdown 报告 | 是 | 生成结构化分析报告 |
| Report QA | 报告、证据组 | 修正后的报告 | 是 | 检查是否缺少来源、是否有 unsupported claim |

#### 3.4.4 State 流转设计

系统在 LangGraph 中维护统一 State。每个节点只更新自己负责的字段，避免状态混乱。

```python
from typing import Annotated, TypedDict
import operator

class AgentState(TypedDict):
    messages: Annotated[list, operator.add]
    thread_id: str
    user_intent: str
    tracking_targets: list[str]
    query_plan: list[dict]
    raw_items: Annotated[list[dict], operator.add]
    cleaned_items: list[dict]
    classified_items: list[dict]
    evidence_groups: list[dict]
    report: str
    report_quality_score: float
    errors: Annotated[list[dict], operator.add]
```

#### 3.4.5 条件路由规则

不同用户输入会进入不同流程，避免每次都执行完整抓取。

| 用户输入类型 | 路由路径 |
|---|---|
| 新增追踪目标 | Intent Parser → Target Manager → 返回当前目标 |
| 删除追踪目标 | Intent Parser → Target Manager → 返回当前目标 |
| 查询当前目标 | Intent Parser → Target Manager → 返回当前目标 |
| 生成完整报告 | Intent Parser → Query Planner → Collectors → Clean → Classify → Evidence → Report |
| 只看社区反馈 | Intent Parser → Query Planner → Community Collectors → Clean → Classify → Evidence → Report |
| 只看发布动态 | Intent Parser → Query Planner → Official/GitHub Collector → Clean → Evidence → Report |

#### 3.4.6 工具调用策略

系统不让 LLM 随机决定所有工具调用，而是由 Query Planner 生成明确的工具调用计划。

```json
[
  {
    "tool": "search_community",
    "product_name": "Claude",
    "platform": "reddit",
    "query": "Claude AI user feedback pricing context window discussion",
    "max_results": 20
  },
  {
    "tool": "fetch_release_news",
    "product_name": "Claude",
    "source": "official_blog",
    "query": "Claude latest release update announcement",
    "max_results": 10
  },
  {
    "tool": "search_benchmarks",
    "product_name": "Claude",
    "query": "Claude benchmark comparison GPT Gemini",
    "max_results": 10
  }
]
```

#### 3.4.7 异常处理流程

```mermaid
flowchart TD
    A[Collector 调用外部 API] --> B{是否成功}
    B -->|成功| C[写入 raw_items]
    B -->|失败| D[记录 errors]
    D --> E{是否达到重试上限}
    E -->|否| F[指数退避重试]
    F --> A
    E -->|是| G[返回 partial result]
    G --> H[Report 中标记数据源缺失]
```

#### 3.4.8 Report QA 规则

报告生成后，系统需要进行一次质量检查，防止 LLM 输出没有证据支撑的判断。

| QA 项 | 检查规则 |
|---|---|
| 结论是否有来源 | 每个关键结论至少绑定一个 `evidence_group` |
| 是否混淆事实和观点 | 官方事实与社区观点必须分开表述 |
| 是否有过度推断 | 没有证据支持的预测需要删除或标注为推测 |
| 是否覆盖主要模块 | 产品概览、发布动态、社区讨论、评测比较至少覆盖 3 类 |
| 是否披露数据不足 | 某一数据源为空时，需要在报告中说明 |

---

### 3.5 数据结构设计

为了让系统具备可扩展性和可调试性，AI Watch Agent 对所有数据对象进行标准化建模。系统中的数据不直接以自由文本形式传递，而是统一转换为结构化对象，便于后续去重、分类、证据聚合和报告生成。

#### 3.5.1 核心数据对象

系统包含五类核心数据对象：

| 对象 | 说明 |
|---|---|
| `TrackingTarget` | 用户当前追踪的 AI 产品 |
| `QueryPlan` | 针对不同数据源生成的搜索计划 |
| `SourceItem` | 从外部平台抓取到的单条原始信息 |
| `EvidenceGroup` | 聚合后的证据组 |
| `ReportSection` | 最终报告中的结构化模块 |

#### 3.5.2 TrackingTarget

`TrackingTarget` 用于表示用户想要追踪的 AI 产品。

```python
from pydantic import BaseModel
from typing import Literal
from datetime import datetime

class TrackingTarget(BaseModel):
    target_id: str
    canonical_name: str
    aliases: list[str]
    category: Literal["model", "agent", "app", "framework", "company", "unknown"]
    added_at: datetime
    status: Literal["active", "removed"]
```

| 字段 | 类型 | 说明 |
|---|---|---|
| `target_id` | `str` | 目标唯一 ID |
| `canonical_name` | `str` | 标准产品名，例如 `Claude` |
| `aliases` | `list[str]` | 别名，例如 `Claude Sonnet`, `Claude Code` |
| `category` | `str` | 产品类别 |
| `added_at` | `datetime` | 加入追踪的时间 |
| `status` | `str` | 当前是否仍在追踪 |

#### 3.5.3 QueryPlan

`QueryPlan` 用于表示系统为每个产品、每个数据源生成的搜索任务。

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

示例：

```json
{
  "query_id": "q_001",
  "product_name": "Claude",
  "source": "reddit",
  "query": "Claude AI user feedback pricing long context discussion",
  "purpose": "community",
  "max_results": 20,
  "priority": "high"
}
```

#### 3.5.4 SourceItem

`SourceItem` 是系统中最重要的基础数据结构，用于保存每一条抓取到的外部信息。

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

| 字段 | 类型 | 说明 |
|---|---|---|
| `source_id` | `str` | 单条信息唯一 ID |
| `product_name` | `str` | 关联产品 |
| `platform` | `str` | 数据来源平台 |
| `source_type` | `str` | 来源类型 |
| `url` | `str` | 原始链接 |
| `title` | `str` | 标题或帖子标题 |
| `author` | `str` | 作者或账号 |
| `published_at` | `datetime` | 发布时间 |
| `collected_at` | `datetime` | 系统抓取时间 |
| `content` | `str` | 清洗后的正文 |
| `raw_content` | `str` | 原始文本 |
| `engagement` | `dict` | 点赞、评论、转发、upvote 等互动信息 |
| `language` | `str` | 语言 |
| `query_id` | `str` | 对应搜索任务 ID |

engagement 示例：

```json
{
  "likes": 120,
  "comments": 34,
  "shares": 18,
  "upvotes": 230,
  "reply_count": 45
}
```

#### 3.5.5 ClassifiedItem

`ClassifiedItem` 是对 `SourceItem` 进行主题识别和情绪分析后的结果。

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

| 字段 | 说明 |
|---|---|
| `topics` | 可包含价格、性能、bug、发布、API、竞品比较、用户体验等 |
| `sentiment` | 判断该内容对产品的态度 |
| `sentiment_score` | 情绪分数，范围 `-1` 到 `1` |
| `relevance_score` | 与目标产品和任务的相关性，范围 `0` 到 `1` |
| `credibility_score` | 来源可信度，范围 `0` 到 `1` |
| `is_noise` | 是否为噪音数据 |
| `noise_reason` | 噪音原因，例如广告、无关、重复、内容过短 |

#### 3.5.6 EvidenceGroup

`EvidenceGroup` 用于聚合多个相似的 `ClassifiedItem`，形成一个可以进入报告的观点或事实。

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

representative_sources 示例：

```json
[
  {
    "platform": "reddit",
    "source_type": "community",
    "title": "Discussion about Claude pricing",
    "url": "https://reddit.com/...",
    "summary": "Several users discuss whether Claude's pricing is justified."
  },
  {
    "platform": "official_blog",
    "source_type": "official",
    "title": "Claude product update",
    "url": "https://...",
    "summary": "Official update describing new capabilities."
  }
]
```

#### 3.5.7 ReportSection

`ReportSection` 用于控制最终 Markdown 报告的结构。

```python
class ReportSection(BaseModel):
    section_id: str
    product_name: str
    title: str
    section_type: Literal[
        "overview",
        "release_updates",
        "community_discussion",
        "benchmark_comparison",
        "risks",
        "recommendations"
    ]
    content: str
    evidence_group_ids: list[str]
    confidence_level: Literal["high", "medium_high", "medium", "low"]
```

#### 3.5.8 数据表设计

如果后续接入 SQLite 或 PostgreSQL，可以设计以下表：

| 表名 | 用途 |
|---|---|
| `sessions` | 存储 thread_id、创建时间、最近更新时间 |
| `tracking_targets` | 存储每个 session 的追踪目标 |
| `query_plans` | 存储每次搜索计划 |
| `source_items` | 存储原始抓取数据 |
| `classified_items` | 存储分类后的数据 |
| `evidence_groups` | 存储证据聚合结果 |
| `reports` | 存储最终生成的报告 |

#### 3.5.9 简化版数据库结构

```sql
CREATE TABLE sessions (
    thread_id TEXT PRIMARY KEY,
    created_at TIMESTAMP,
    updated_at TIMESTAMP
);

CREATE TABLE tracking_targets (
    target_id TEXT PRIMARY KEY,
    thread_id TEXT,
    canonical_name TEXT,
    aliases TEXT,
    category TEXT,
    status TEXT,
    added_at TIMESTAMP
);

CREATE TABLE source_items (
    source_id TEXT PRIMARY KEY,
    thread_id TEXT,
    product_name TEXT,
    platform TEXT,
    source_type TEXT,
    url TEXT,
    title TEXT,
    author TEXT,
    published_at TIMESTAMP,
    collected_at TIMESTAMP,
    content TEXT,
    engagement_json TEXT,
    query_id TEXT
);

CREATE TABLE evidence_groups (
    evidence_group_id TEXT PRIMARY KEY,
    thread_id TEXT,
    product_name TEXT,
    topic TEXT,
    claim TEXT,
    sentiment TEXT,
    source_count INTEGER,
    source_ids_json TEXT,
    credibility_score REAL,
    confidence_level TEXT,
    should_include_in_report BOOLEAN
);

CREATE TABLE reports (
    report_id TEXT PRIMARY KEY,
    thread_id TEXT,
    product_names TEXT,
    report_markdown TEXT,
    quality_score REAL,
    created_at TIMESTAMP
);
```

---

## 4. 非功能需求

### 4.1 性能指标

| 指标 | 目标值 | 备注 |
|---|---|---|
| 单次完整报告生成时间 | ≤ 30 秒 | 含并发工具调用 |
| 每个产品抓取数据量 | Twitter ≥ 20 条，Reddit ≥ 20 条 | 每次分析 |
| API 错误率 | ≤ 5% | 含自动重试 |
| State 加载延迟 | ≤ 200ms | 从 Checkpointer 恢复 |

### 4.2 可靠性要求

- API 限流处理：所有外部 API 调用需实现指数退避重试，最多重试 3 次
- 空结果处理：工具返回空数据时，Agent 应向用户说明并建议调整关键词
- 部分失败容忍：单个工具失败不应中断整体流程，其余工具结果正常汇入报告
- State 一致性：`collected_data` 使用 `Annotated[list, operator.add]` 保证追加语义，不覆盖历史数据

### 4.3 安全与隐私

- API 密钥通过环境变量注入，不硬编码在代码中
- Twitter API 遵守平台服务条款，不存储用户个人信息
- Reddit 数据仅用于分析目的，不重新发布原始内容

---

## 5. 开发计划

### 5.1 分阶段交付

| 阶段 | 时间 | 交付内容 | 验收标准 |
|---|---|---|---|
| Week 1 | 第 1-2 周 | State 设计 + LLM 节点 + Tavily 搜索工具 | 能输出含摘要的报告 |
| Week 2 | 第 3-4 周 | 补齐 6 个工具，接入真实 Twitter/Reddit API | 多平台数据正常抓取 |
| Week 3 | 第 5-6 周 | 提示词调优，边界情况处理，SqliteSaver 接入 | 稳定运行，错误率 ≤ 5% |
| Week 4 | 第 7-8 周 | 性能优化，文档完善，v1.0 发布 | 满足所有性能指标 |

### 5.2 技术风险

| 风险 | 概率 | 应对策略 |
|---|---|---|
| Twitter API 免费额度不足 | 中 | 优先 Tavily 搜索替代，或升级 Basic 付费计划 |
| Reddit 反爬机制触发 | 低 | 控制请求频率（≥1s 间隔），设置正确 User-Agent |
| LLM 工具调用幻觉 | 中 | 工具参数强类型校验，添加 Pydantic schema 约束 |
| 报告质量不稳定 | 中 | 固定报告结构模板，Few-shot 示例写入系统提示词 |

---

## 6. 成功指标

### 6.1 业务指标

- 用户完成一次完整分析（提问 → 获得报告）的成功率 ≥ 90%
- 单次对话平均轮次 ≤ 3 轮即可获得满意报告
- 报告覆盖四类信息的完整率 ≥ 85%（至少三类有实质内容）

### 6.2 技术指标

- 工具调用并发成功率 ≥ 95%
- State 跨轮次持久化正确率 100%（`tracking_targets` 不丢失）
- API 限流错误经重试后恢复率 ≥ 90%

---

## 附录

### A. 关键词搜索模板

以下模板用于标准化工具的搜索词，避免 LLM 自由发挥导致结果质量不稳定：

| 工具 | 搜索词模板 |
|---|---|
| 社区讨论 | `{product} discussion experience review` |
| 评测比较 | `{product} benchmark vs comparison score performance` |
| 发布动态 | `{product} new release update announcement changelog` |
| 负面舆情 | `{product} issues problems criticism failure` |

### B. Reddit 子版块分配

| 工具 | 目标子版块 |
|---|---|
| 社区讨论 | r/MachineLearning + r/artificial + r/ChatGPT |
| 评测比较 | r/LocalLLaMA + r/MachineLearning |
| 发布动态 | r/MachineLearning + r/artificial + r/technology |

### C. 术语表

| 术语 | 定义 |
|---|---|
| ReAct Agent | 结合推理（Reasoning）与行动（Action）的 LLM Agent 模式 |
| LangGraph | 基于图结构的 LLM 应用框架，支持 State 管理与条件路由 |
| StateGraph | LangGraph 核心类，定义节点、边与 State 流转逻辑 |
| ToolNode | LangGraph 内置节点，自动并发执行 LLM 输出的 `tool_call` |
| Checkpointer | LangGraph 持久化组件，按 `thread_id` 存储和恢复 State |
| thread_id | 标识一个对话 session 的唯一 ID，同 ID 共享完整历史 |
| tracking_targets | State 字段，存储当前 session 追踪的 AI 产品列表 |
| collected_data | State 字段，本 session 所有工具抓取数据的累积列表 |
