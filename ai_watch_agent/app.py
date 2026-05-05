from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from ai_watch_agent.graph import run_turn
from ai_watch_agent.state import empty_state


STATE_DIR = Path(".ai_watch_agent_state")


def _state_path(thread_id: str) -> Path:
    STATE_DIR.mkdir(exist_ok=True)
    return STATE_DIR / f"{thread_id}.json"


def _load_state(thread_id: str) -> dict[str, Any]:
    path = _state_path(thread_id)
    if not path.exists():
        return empty_state(thread_id)
    return json.loads(path.read_text(encoding="utf-8"))


def _save_state(state: dict[str, Any]) -> None:
    path = _state_path(state["thread_id"])
    path.write_text(
        json.dumps(state, ensure_ascii=False, default=str, indent=2),
        encoding="utf-8",
    )


def _active_target_names(state: dict[str, Any]) -> list[str]:
    return [
        target["canonical_name"]
        for target in state.get("tracking_targets", [])
        if target.get("status") == "active"
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description="AI Watch Agent backend CLI")
    parser.add_argument("message", help="User message")
    parser.add_argument("--thread-id", default="default", help="Session thread id")
    args = parser.parse_args()

    state = _load_state(args.thread_id)
    state = run_turn(state, args.message)
    _save_state(state)

    if state.get("report"):
        print(state["report"], end="")
        return

    active_targets = _active_target_names(state)
    print("当前追踪目标：" + ("、".join(active_targets) if active_targets else "无"))


if __name__ == "__main__":
    main()
