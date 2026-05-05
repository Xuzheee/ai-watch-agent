import json
import os
from pathlib import Path
import subprocess
import sys
from uuid import uuid4


def _run_cli(message, thread_id):
    env = os.environ.copy()
    repo_root = Path(__file__).resolve().parents[1]
    env["PYTHONPATH"] = str(repo_root)
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run(
        [
            sys.executable,
            "-m",
            "ai_watch_agent.app",
            message,
            "--thread-id",
            thread_id,
        ],
        cwd=repo_root,
        env=env,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def test_cli_persists_targets_and_prints_report():
    repo_root = Path(__file__).resolve().parents[1]
    thread_id = f"demo-test-{uuid4().hex}"

    first = _run_cli("帮我追踪 Claude 和 Gemini", thread_id)

    assert first.returncode == 0
    assert "当前追踪目标：" in first.stdout
    assert "Claude" in first.stdout
    assert "Gemini" in first.stdout

    state_path = repo_root / ".ai_watch_agent_state" / f"{thread_id}.json"
    assert state_path.exists()
    state = json.loads(state_path.read_text(encoding="utf-8"))
    assert [target["canonical_name"] for target in state["tracking_targets"]] == ["Claude", "Gemini"]

    second = _run_cli("生成完整报告", thread_id)

    assert second.returncode == 0
    assert "## Claude 舆情报告" in second.stdout
    assert "## Gemini 舆情报告" in second.stdout


def test_cli_reloads_persisted_target_and_adds_second_target():
    repo_root = Path(__file__).resolve().parents[1]
    thread_id = f"reload-test-{uuid4().hex}"

    first = _run_cli("帮我追踪 Claude", thread_id)
    second = _run_cli("Gemini 也加进去", thread_id)

    assert first.returncode == 0
    assert second.returncode == 0

    state_path = repo_root / ".ai_watch_agent_state" / f"{thread_id}.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    assert [target["canonical_name"] for target in state["tracking_targets"]] == ["Claude", "Gemini"]
