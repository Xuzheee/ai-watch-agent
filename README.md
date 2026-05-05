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

## Run Web UI

Start the Python API:

```powershell
python -m ai_watch_agent.server --host 127.0.0.1 --port 8765
```

Start the frontend in another PowerShell window:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5173`.
