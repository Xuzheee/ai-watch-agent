import {
  Activity,
  AlertCircle,
  AlertTriangle,
  Bot,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Database,
  FileText,
  Info,
  LayoutTemplate,
  Link2,
  Loader2,
  RefreshCw,
  Send,
  ShieldCheck,
  Target,
  User,
  X,
} from "lucide-react";
import React from "react";
import { useMemo, useState } from "react";

const API_BASE = import.meta.env.VITE_API_BASE || "http://127.0.0.1:8765";

const initialState = {
  thread_id: "web",
  intent: {},
  active_targets: [],
  tracking_targets: [],
  query_plan: [],
  evidence_groups: [],
  report: "",
  report_quality_score: 0,
  errors: [],
};

const starterMessages = [
  "帮我追踪 Claude 和 Gemini",
  "去掉 GPT-4o，加上 Llama 3",
  "生成最近的完整舆情报告",
];

const suggestedTargets = ["Claude", "GPT-4o", "Gemini", "Llama 3"];

const initialMessages = [
  {
    id: 1,
    role: "agent",
    text: "我已经准备好。告诉我你想追踪哪些 AI 产品，我会更新目标、收集证据并生成结构化报告。",
  },
];

function topicLabel(topic) {
  return (
    {
      benchmark: "评测比较",
      bug: "风险问题",
      general: "产品概览",
      performance: "性能表现",
      pricing: "价格反馈",
      release: "发布动态",
      user_experience: "用户体验",
    }[topic] ||
    topic ||
    "综合"
  );
}

function confidenceLabel(level) {
  return (
    {
      high: "高",
      low: "低",
      medium: "中",
      medium_high: "中高",
    }[level] ||
    level ||
    "未知"
  );
}

function sentimentLabel(sentiment) {
  return (
    {
      mixed: "混合",
      negative: "负向",
      neutral: "中性",
      positive: "正向",
    }[sentiment] ||
    sentiment ||
    "中性"
  );
}

function sourceTypeLabel(type) {
  return (
    {
      benchmark: "评测",
      community: "社区",
      media: "媒体",
      official: "官方",
      unknown: "未知",
      user_feedback: "用户反馈",
    }[type] ||
    type ||
    "来源"
  );
}

function splitReport(report, activeTarget) {
  if (!report) return "";
  if (!activeTarget) return report;
  const targetSection = report
    .split(/\n(?=## )/g)
    .find((section) => section.trim().startsWith(`## ${activeTarget} 舆情报告`));
  return targetSection?.trim() || report;
}

function buildAgentReply(payload) {
  const targetCount = payload.active_targets?.length || 0;
  const evidenceCount = payload.evidence_groups?.filter((group) => group.should_include_in_report).length || 0;
  const quality = Math.round((payload.report_quality_score || 0) * 100);
  if (!targetCount) {
    return "已更新会话，但当前没有激活的追踪目标。你可以添加一个产品后重新生成报告。";
  }
  return `已完成本轮工作流：当前追踪 ${targetCount} 个产品，聚合 ${evidenceCount} 组可用证据，报告质量评分 ${quality}%。`;
}

function ChatSidebar({
  disabled,
  error,
  input,
  messages,
  onInputChange,
  onSend,
  onStarter,
  threadId,
  onThreadIdChange,
}) {
  function handleSubmit(event) {
    event.preventDefault();
    onSend(input);
  }

  return (
    <aside className="chat-sidebar">
      <div className="sidebar-header">
        <h1>
          <Bot size={20} />
          Watch Agent
        </h1>
        <p>基于 Python 后端的舆情监控助手</p>
      </div>

      <div className="thread-box">
        <label htmlFor="thread-id">Thread</label>
        <input
          id="thread-id"
          value={threadId}
          onChange={(event) => onThreadIdChange(event.target.value)}
        />
      </div>

      <div className="starter-list" aria-label="常用指令">
        {starterMessages.map((message) => (
          <button key={message} onClick={() => onStarter(message)} disabled={disabled}>
            {message}
          </button>
        ))}
      </div>

      <div className="message-list">
        {messages.map((message) => (
          <div className={`message-row ${message.role === "user" ? "from-user" : ""}`} key={message.id}>
            <div className="avatar" aria-hidden="true">
              {message.role === "user" ? <User size={16} /> : <Bot size={16} />}
            </div>
            <div className="message-bubble">
              <p>{message.text}</p>
            </div>
          </div>
        ))}
      </div>

      {error && (
        <div className="error-banner">
          <AlertTriangle size={16} />
          <span>{error}</span>
        </div>
      )}

      <form className="chat-input" onSubmit={handleSubmit}>
        <input
          value={input}
          onChange={(event) => onInputChange(event.target.value)}
          placeholder="告诉 Agent 追踪什么..."
          disabled={disabled}
        />
        <button type="submit" disabled={disabled || !input.trim()} title="发送">
          {disabled ? <Loader2 className="spin" size={18} /> : <Send size={18} />}
        </button>
      </form>
    </aside>
  );
}

function EvidenceCard({ evidence }) {
  const [expanded, setExpanded] = useState(false);
  const score = Math.round((evidence.credibility_score || 0) * 100);
  const sources = evidence.representative_sources || [];

  const sentimentIcon = {
    mixed: <Info size={16} />,
    negative: <AlertTriangle size={16} />,
    neutral: <Activity size={16} />,
    positive: <CheckCircle2 size={16} />,
  }[evidence.sentiment] || <Activity size={16} />;

  return (
    <article className="evidence-card">
      <button className="evidence-main" onClick={() => setExpanded((value) => !value)}>
        <span className="evidence-tags">
          <span className={`sentiment sentiment-${evidence.sentiment || "neutral"}`}>
            {sentimentIcon}
            {sentimentLabel(evidence.sentiment)}
          </span>
          <span className="confidence">
            <ShieldCheck size={14} />
            可信度 {score}% / {confidenceLabel(evidence.confidence_level)}
          </span>
        </span>
        <span className="evidence-toggle">
          {expanded ? <ChevronUp size={18} /> : <ChevronDown size={18} />}
        </span>
        <h3>{topicLabel(evidence.topic)}</h3>
        <p>{evidence.claim}</p>
        <span className="source-summary">
          <Database size={14} />
          {evidence.source_count} 个相关来源
          {(evidence.source_types || []).map((type) => (
            <mark key={type}>{sourceTypeLabel(type)}</mark>
          ))}
        </span>
      </button>

      {expanded && (
        <div className="source-list">
          <h4>
            <Link2 size={14} />
            代表性证据来源
          </h4>
          {sources.length ? (
            sources.map((source) => (
              <a href={source.url || "#"} key={`${source.platform}-${source.title}`} target="_blank" rel="noreferrer">
                <span>{source.platform || sourceTypeLabel(source.source_type)}</span>
                <p>{source.title || source.summary || "Untitled source"}</p>
              </a>
            ))
          ) : (
            <p className="muted-copy">暂无代表性来源。</p>
          )}
        </div>
      )}
    </article>
  );
}

function TargetBar({ activeTargets, disabled, onAddTarget, onRemoveTarget, onRefresh }) {
  return (
    <header className="dashboard-header">
      <div className="target-strip">
        <span>当前监控目标:</span>
        {activeTargets.length ? (
          activeTargets.map((target) => (
            <button className="target-pill" key={target} onClick={() => onRemoveTarget(target)} disabled={disabled}>
              <Activity size={14} />
              {target}
              <X size={14} />
            </button>
          ))
        ) : (
          <p>尚未添加目标</p>
        )}
      </div>
      <div className="header-actions">
        {suggestedTargets.map((target) => (
          <button key={target} onClick={() => onAddTarget(target)} disabled={disabled}>
            <Target size={14} />
            {target}
          </button>
        ))}
        <button className="refresh-action" onClick={onRefresh} disabled={disabled}>
          {disabled ? <Loader2 className="spin" size={16} /> : <RefreshCw size={16} />}
          强制刷新
        </button>
      </div>
    </header>
  );
}

function MetricPanel({ result, visibleEvidence }) {
  const quality = Math.round((result.report_quality_score || 0) * 100);

  return (
    <section className="metric-panel">
      <div className="metric-item">
        <span>{result.active_targets.length}</span>
        <p>追踪目标</p>
      </div>
      <div className="metric-item">
        <span>{result.query_plan.length}</span>
        <p>查询计划</p>
      </div>
      <div className="metric-item">
        <span>{visibleEvidence.length}</span>
        <p>证据组</p>
      </div>
      <div className="metric-item accent">
        <span>{quality}%</span>
        <p>质量评分</p>
      </div>
    </section>
  );
}

function ReportContent({ activeTab, result, targetEvidence }) {
  const report = splitReport(result.report, activeTab);
  const releaseEvidence = targetEvidence.find((item) => item.topic === "release");
  const overviewEvidence = targetEvidence.find((item) => item.topic === "general") || targetEvidence[0];
  const riskEvidence =
    targetEvidence.find((item) => item.sentiment === "negative") ||
    targetEvidence.find((item) => item.topic === "bug") ||
    targetEvidence.find((item) => item.sentiment === "mixed");

  if (!activeTab) {
    return (
      <div className="empty-report">
        <Activity size={48} />
        <p>暂无报告数据，请在左侧发起追踪指令。</p>
      </div>
    );
  }

  return (
    <div className="report-content">
      <div className="report-title">
        <h2>{activeTab}</h2>
        <p>
          <Database size={16} />
          数据来源: Mock Collector / Tavily Collector / Python API
        </p>
      </div>

      <div className="insight-grid">
        <section className="insight-card blue">
          <h3>
            <LayoutTemplate size={20} />
            产品概览
          </h3>
          <p>{overviewEvidence?.claim || "等待证据聚合后生成产品概览。"}</p>
        </section>

        <section className="insight-card green">
          <h3>
            <Activity size={20} />
            发布动态
          </h3>
          <p>{releaseEvidence?.claim || "暂无发布动态相关证据。"}</p>
        </section>
      </div>

      <section className="evidence-section">
        <div className="section-title">
          <h3>
            <Database size={20} />
            核心证据聚合
          </h3>
          <span>基于 {targetEvidence.length} 组可信数据</span>
        </div>
        {targetEvidence.length ? (
          <div className="evidence-grid">
            {targetEvidence.map((evidence) => (
              <EvidenceCard evidence={evidence} key={evidence.evidence_group_id} />
            ))}
          </div>
        ) : (
          <div className="empty-card">当前目标还没有可用证据。</div>
        )}
      </section>

      <section className="risk-section">
        <h3>
          <AlertCircle size={20} />
          风险提示
        </h3>
        <p>{riskEvidence?.claim || "暂无高置信风险信号。"}</p>
      </section>

      {report && (
        <section className="markdown-section">
          <h3>
            <FileText size={20} />
            Markdown 报告
          </h3>
          <pre>{report}</pre>
        </section>
      )}
    </div>
  );
}

function MainDashboard({ activeTab, disabled, onActiveTabChange, onAddTarget, onRefresh, onRemoveTarget, result }) {
  const visibleEvidence = useMemo(
    () => result.evidence_groups.filter((group) => group.should_include_in_report),
    [result.evidence_groups],
  );
  const activeTargets = result.active_targets || [];
  const selectedTarget = activeTargets.includes(activeTab) ? activeTab : activeTargets[0] || "";
  const targetEvidence = visibleEvidence.filter((group) => group.product_name === selectedTarget);

  return (
    <main className="dashboard">
      <TargetBar
        activeTargets={activeTargets}
        disabled={disabled}
        onAddTarget={onAddTarget}
        onRefresh={onRefresh}
        onRemoveTarget={onRemoveTarget}
      />

      <div className="dashboard-body">
        <MetricPanel result={result} visibleEvidence={visibleEvidence} />

        <nav className="report-tabs" aria-label="报告标签">
          {activeTargets.length ? (
            activeTargets.map((target) => (
              <button
                className={selectedTarget === target ? "active" : ""}
                key={target}
                onClick={() => onActiveTabChange(target)}
              >
                <FileText size={16} />
                {target} 舆情报告
              </button>
            ))
          ) : (
            <button className="active" disabled>
              <FileText size={16} />
              等待目标
            </button>
          )}
        </nav>

        <div className="report-shell">
          <ReportContent activeTab={selectedTarget} result={result} targetEvidence={targetEvidence} />
        </div>
      </div>
    </main>
  );
}

export default function App() {
  const [threadId, setThreadId] = useState("web-demo");
  const [input, setInput] = useState("帮我追踪 Claude 和 Gemini");
  const [messages, setMessages] = useState(initialMessages);
  const [result, setResult] = useState(initialState);
  const [activeTab, setActiveTab] = useState("");
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");

  async function sendTurn(nextMessage) {
    const cleanMessage = (nextMessage || input).trim();
    if (!cleanMessage) return;

    const userMessage = { id: Date.now(), role: "user", text: cleanMessage };
    setMessages((items) => [...items, userMessage]);
    setPending(true);
    setError("");

    try {
      const response = await fetch(`${API_BASE}/api/turn`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ thread_id: threadId || "web", message: cleanMessage }),
      });
      const payload = await response.json();
      if (!response.ok) {
        throw new Error(payload.message || payload.error || "请求失败");
      }

      setResult(payload);
      setActiveTab((current) => (payload.active_targets.includes(current) ? current : payload.active_targets[0] || ""));
      setMessages((items) => [
        ...items,
        {
          id: Date.now() + 1,
          role: "agent",
          text: buildAgentReply(payload),
        },
      ]);
      setInput("");
    } catch (exc) {
      const message = exc.message || "无法连接 AI Watch Agent API";
      setError(message);
      setMessages((items) => [...items, { id: Date.now() + 2, role: "agent", text: message }]);
    } finally {
      setPending(false);
    }
  }

  function addTarget(target) {
    sendTurn(`把 ${target} 也加进去`);
  }

  function removeTarget(target) {
    sendTurn(`去掉 ${target}`);
  }

  return (
    <div className="app-frame">
      <ChatSidebar
        disabled={pending}
        error={error}
        input={input}
        messages={messages}
        onInputChange={setInput}
        onSend={sendTurn}
        onStarter={sendTurn}
        onThreadIdChange={setThreadId}
        threadId={threadId}
      />
      <MainDashboard
        activeTab={activeTab}
        disabled={pending}
        onActiveTabChange={setActiveTab}
        onAddTarget={addTarget}
        onRefresh={() => sendTurn("生成最近的完整舆情报告")}
        onRemoveTarget={removeTarget}
        result={result}
      />
    </div>
  );
}
