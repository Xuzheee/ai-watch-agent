import {
  Activity,
  AlertTriangle,
  ArrowRight,
  BadgeCheck,
  Bot,
  CheckCircle2,
  Clock3,
  FileText,
  Gauge,
  GitBranch,
  Loader2,
  Plus,
  Radar,
  RefreshCw,
  Search,
  ShieldCheck,
  Sparkles,
  Target,
  Trash2,
} from "lucide-react";
import { useMemo, useState } from "react";

const API_BASE = import.meta.env.VITE_API_BASE || "http://127.0.0.1:8765";

const suggestedTargets = ["Claude", "GPT-4o", "Gemini", "Llama 3"];
const starterMessages = [
  "帮我追踪 Claude 和 Gemini",
  "去掉 GPT-4o，加上 Llama 3",
  "生成最近的完整舆情报告",
];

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

function confidenceLabel(level) {
  return {
    high: "高",
    medium_high: "中高",
    medium: "中",
    low: "低",
  }[level] || level || "未知";
}

function topicLabel(topic) {
  return {
    general: "产品概览",
    release: "发布动态",
    pricing: "价格反馈",
    performance: "性能体验",
    benchmark: "评测比较",
    bug: "风险问题",
    user_experience: "用户体验",
  }[topic] || topic || "综合";
}

function splitReport(report) {
  if (!report) return [];
  return report
    .split(/\n(?=## )/g)
    .map((section) => section.trim())
    .filter(Boolean);
}

export default function App() {
  const [threadId, setThreadId] = useState("web-demo");
  const [message, setMessage] = useState("帮我追踪 Claude 和 Gemini");
  const [result, setResult] = useState(initialState);
  const [history, setHistory] = useState([]);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");

  const reportSections = useMemo(() => splitReport(result.report), [result.report]);
  const includedEvidence = result.evidence_groups.filter((group) => group.should_include_in_report);
  const quality = Math.round((result.report_quality_score || 0) * 100);

  async function sendTurn(nextMessage = message) {
    const cleanMessage = nextMessage.trim();
    if (!cleanMessage) return;

    setPending(true);
    setError("");
    try {
      const response = await fetch(`${API_BASE}/api/turn`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ thread_id: threadId, message: cleanMessage }),
      });
      const payload = await response.json();
      if (!response.ok) {
        throw new Error(payload.message || payload.error || "请求失败");
      }
      setResult(payload);
      setHistory((items) => [
        { message: cleanMessage, intent: payload.intent?.intent_type || "unknown" },
        ...items,
      ].slice(0, 5));
      setMessage("");
    } catch (exc) {
      setError(exc.message || "无法连接 AI Watch Agent API");
    } finally {
      setPending(false);
    }
  }

  function addTarget(target) {
    setMessage(`把 ${target} 也加进去`);
    sendTurn(`把 ${target} 也加进去`);
  }

  function removeTarget(target) {
    sendTurn(`去掉 ${target}`);
  }

  return (
    <main className="app-shell">
      <aside className="side-rail" aria-label="AI Watch Agent navigation">
        <div className="brand-mark" aria-hidden="true">
          <Radar size={22} />
        </div>
        <button className="rail-button active" title="舆情监控">
          <Activity size={20} />
        </button>
        <button className="rail-button" title="证据层">
          <ShieldCheck size={20} />
        </button>
        <button className="rail-button" title="报告">
          <FileText size={20} />
        </button>
        <button className="rail-button" title="工作流">
          <GitBranch size={20} />
        </button>
      </aside>

      <section className="workspace">
        <header className="topbar">
          <div>
            <p className="eyebrow">AI PRODUCT INTELLIGENCE</p>
            <h1>AI Watch Agent</h1>
          </div>
          <div className="status-strip" aria-label="system status">
            <span><CheckCircle2 size={16} /> Mock Collector</span>
            <span><Clock3 size={16} /> Session {threadId}</span>
          </div>
        </header>

        <div className="dashboard-grid">
          <section className="control-panel" aria-label="tracking controls">
            <div className="panel-heading">
              <div>
                <p className="eyebrow">CONTROL</p>
                <h2>追踪目标</h2>
              </div>
              <Target size={22} />
            </div>

            <label className="field-label" htmlFor="thread-id">Thread ID</label>
            <input
              id="thread-id"
              className="text-input"
              value={threadId}
              onChange={(event) => setThreadId(event.target.value)}
            />

            <label className="field-label" htmlFor="agent-message">自然语言指令</label>
            <textarea
              id="agent-message"
              className="command-box"
              value={message}
              onChange={(event) => setMessage(event.target.value)}
              placeholder="例如：帮我追踪 Claude 和 Gemini"
            />

            <div className="action-row">
              <button className="primary-action" onClick={() => sendTurn()} disabled={pending}>
                {pending ? <Loader2 className="spin" size={18} /> : <ArrowRight size={18} />}
                执行
              </button>
              <button
                className="icon-action"
                onClick={() => sendTurn("生成最近的完整舆情报告")}
                disabled={pending}
                title="生成报告"
              >
                <RefreshCw size={18} />
              </button>
            </div>

            {error && (
              <div className="error-banner">
                <AlertTriangle size={16} />
                <span>{error}</span>
              </div>
            )}

            <div className="suggestion-grid">
              {suggestedTargets.map((target) => (
                <button key={target} onClick={() => addTarget(target)}>
                  <Plus size={15} />
                  {target}
                </button>
              ))}
            </div>

            <div className="target-list">
              <div className="mini-heading">当前追踪</div>
              {result.active_targets.length ? (
                result.active_targets.map((target) => (
                  <div className="target-pill" key={target}>
                    <span>{target}</span>
                    <button onClick={() => removeTarget(target)} title={`移除 ${target}`}>
                      <Trash2 size={14} />
                    </button>
                  </div>
                ))
              ) : (
                <p className="empty-copy">还没有目标。先添加一个产品。</p>
              )}
            </div>
          </section>

          <section className="overview-panel">
            <div className="signal-header">
              <div>
                <p className="eyebrow">SESSION SNAPSHOT</p>
                <h2>本轮分析状态</h2>
              </div>
              <Sparkles size={24} />
            </div>
            <div className="metric-row">
              <div className="metric-tile">
                <span>{result.active_targets.length}</span>
                <p>追踪产品</p>
              </div>
              <div className="metric-tile">
                <span>{result.query_plan.length}</span>
                <p>查询计划</p>
              </div>
              <div className="metric-tile">
                <span>{includedEvidence.length}</span>
                <p>证据组</p>
              </div>
              <div className="metric-tile accent">
                <span>{quality}%</span>
                <p>报告质量</p>
              </div>
            </div>

            <div className="workflow-band">
              {["Intent", "Targets", "Query", "Collect", "Evidence", "Report"].map((step, index) => (
                <div className="workflow-step" key={step}>
                  <span>{index + 1}</span>
                  <p>{step}</p>
                </div>
              ))}
            </div>

            <div className="prompt-strip">
              {starterMessages.map((item) => (
                <button key={item} onClick={() => sendTurn(item)}>
                  <Bot size={15} />
                  {item}
                </button>
              ))}
            </div>
          </section>

          <section className="evidence-panel">
            <div className="panel-heading compact">
              <div>
                <p className="eyebrow">EVIDENCE</p>
                <h2>证据层</h2>
              </div>
              <Gauge size={22} />
            </div>
            <div className="evidence-list">
              {includedEvidence.length ? (
                includedEvidence.slice(0, 8).map((group) => (
                  <article className="evidence-item" key={group.evidence_group_id}>
                    <div className="evidence-topline">
                      <span>{group.product_name}</span>
                      <mark>{confidenceLabel(group.confidence_level)}</mark>
                    </div>
                    <h3>{topicLabel(group.topic)}</h3>
                    <p>{group.claim}</p>
                    <div className="evidence-meta">
                      <span>{group.source_count} sources</span>
                      <span>{group.sentiment}</span>
                      <span>{group.credibility_score}</span>
                    </div>
                  </article>
                ))
              ) : (
                <div className="empty-state">
                  <Search size={28} />
                  <p>生成报告后，这里会显示可追溯证据。</p>
                </div>
              )}
            </div>
          </section>

          <section className="report-panel">
            <div className="panel-heading compact">
              <div>
                <p className="eyebrow">REPORT</p>
                <h2>Markdown 报告</h2>
              </div>
              <FileText size={22} />
            </div>
            {reportSections.length ? (
              <div className="report-reader">
                {reportSections.map((section, index) => (
                  <pre key={`${section.slice(0, 20)}-${index}`}>{section}</pre>
                ))}
              </div>
            ) : (
              <div className="empty-report">
                <BadgeCheck size={34} />
                <p>报告会在证据聚合完成后出现。</p>
              </div>
            )}
          </section>

          <section className="history-panel">
            <div className="mini-heading">最近指令</div>
            {history.length ? (
              history.map((item) => (
                <div className="history-row" key={`${item.message}-${item.intent}`}>
                  <span>{item.intent}</span>
                  <p>{item.message}</p>
                </div>
              ))
            ) : (
              <p className="empty-copy">暂无会话历史。</p>
            )}
          </section>
        </div>
      </section>
    </main>
  );
}
