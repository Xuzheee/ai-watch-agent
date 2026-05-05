from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import urlparse

from ai_watch_agent.app import _active_target_names, _load_state, _save_state
from ai_watch_agent.graph import run_turn


def turn_response(thread_id: str, message: str) -> dict[str, Any]:
    state = _load_state(thread_id)
    state = run_turn(state, message)
    _save_state(state)
    return {
        "thread_id": thread_id,
        "intent": state.get("user_intent", {}),
        "active_targets": _active_target_names(state),
        "tracking_targets": state.get("tracking_targets", []),
        "query_plan": state.get("query_plan", []),
        "evidence_groups": state.get("evidence_groups", []),
        "report": state.get("report", ""),
        "report_quality_score": state.get("report_quality_score", 0.0),
        "errors": state.get("errors", []),
    }


class ApiHandler(BaseHTTPRequestHandler):
    server_version = "AIWatchAgentHTTP/0.1"

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False, default=str).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self) -> None:  # noqa: N802
        self._send_json(204, {})

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path == "/api/health":
            self._send_json(200, {"status": "ok"})
            return
        self._send_json(404, {"error": "not_found"})

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path != "/api/turn":
            self._send_json(404, {"error": "not_found"})
            return

        length = int(self.headers.get("Content-Length", "0"))
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            thread_id = str(payload.get("thread_id") or "web")
            message = str(payload["message"]).strip()
            if not message:
                raise ValueError("message is required")
        except (KeyError, ValueError, json.JSONDecodeError) as exc:
            self._send_json(400, {"error": "bad_request", "message": str(exc)})
            return

        self._send_json(200, turn_response(thread_id, message))

    def log_message(self, format: str, *args: Any) -> None:
        return


def run_server(host: str = "127.0.0.1", port: int = 8765) -> None:
    server = ThreadingHTTPServer((host, port), ApiHandler)
    print(f"AI Watch Agent API running at http://{host}:{port}")
    server.serve_forever()


def main() -> None:
    parser = argparse.ArgumentParser(description="AI Watch Agent HTTP API")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    run_server(args.host, args.port)


if __name__ == "__main__":
    main()
