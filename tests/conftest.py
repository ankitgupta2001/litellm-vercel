"""Runs the real LiteLLM app against a fake provider, so no real keys are needed."""

import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

MASTER_KEY = "sk-admin-test"
ALICE_KEY = "sk-user-alice"
BOB_KEY = "sk-user-bob"
PROVIDER_KEY = "provider-secret"

PROVIDER_ENV_VARS = (
    "OPENAI_API_KEY",
    "ANTHROPIC_API_KEY",
    "GEMINI_API_KEY",
    "DEEPSEEK_API_KEY",
    "DASHSCOPE_API_KEY",
    "GROQ_API_KEY",
    "CEREBRAS_API_KEY",
)


def responses_api_reply(model):
    return {
        "id": "resp_1",
        "object": "response",
        "created_at": 1,
        "status": "completed",
        "model": model,
        "output": [
            {
                "type": "message",
                "id": "msg_1",
                "status": "completed",
                "role": "assistant",
                "content": [{"type": "output_text", "text": "hello", "annotations": []}],
            }
        ],
        "parallel_tool_calls": True,
        "tool_choice": "auto",
        "tools": [],
        "usage": {"input_tokens": 1, "output_tokens": 1, "total_tokens": 2},
    }


class FakeOpenAI(BaseHTTPRequestHandler):
    """Minimal OpenAI-compatible provider that records what it receives."""

    received: list[dict] = []

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.received.append(
            {
                "path": self.path,
                "headers": {k.lower(): v for k, v in self.headers.items()},
                "body": body,
            }
        )
        if body.get("messages") == [{"role": "user", "content": "fail"}]:
            return self.send_json(500, {"error": {"message": "provider is down"}})
        if self.path.endswith("/responses"):
            return self.send_json(200, responses_api_reply(body["model"]))
        base = {"id": "chatcmpl-1", "created": 1, "model": body["model"]}
        if body.get("stream"):
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            for delta, finish in (
                ({"role": "assistant", "content": "hel"}, None),
                ({"content": "lo"}, None),
                ({}, "stop"),
            ):
                chunk = {
                    **base,
                    "object": "chat.completion.chunk",
                    "choices": [{"index": 0, "delta": delta, "finish_reason": finish}],
                }
                self.wfile.write(f"data: {json.dumps(chunk)}\n\n".encode())
            self.wfile.write(b"data: [DONE]\n\n")
            return

        self.send_json(
            200,
            {
                **base,
                "object": "chat.completion",
                "choices": [
                    {
                        "index": 0,
                        "message": {"role": "assistant", "content": "hello"},
                        "finish_reason": "stop",
                    }
                ],
                "usage": {
                    "prompt_tokens": 1,
                    "completion_tokens": 1,
                    "total_tokens": 2,
                },
            },
        )

    def send_json(self, status, body):
        payload = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *args):
        pass


@pytest.fixture(scope="session")
def client():
    from fastapi.testclient import TestClient

    server = ThreadingHTTPServer(("127.0.0.1", 0), FakeOpenAI)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    # LiteLLM reads its settings at import time, so set them before importing app.
    for name in (*PROVIDER_ENV_VARS, "NO_DOCS", "NO_OPENAPI", "DATABASE_URL"):
        os.environ.pop(name, None)
    os.environ.update(
        LITELLM_MODE="PRODUCTION",
        LITELLM_MASTER_KEY=MASTER_KEY,
        CLIENT_API_KEYS=f"alice:{ALICE_KEY},{BOB_KEY}",
        OPENAI_API_KEY=PROVIDER_KEY,
        OPENAI_BASE_URL=f"http://127.0.0.1:{server.server_port}/v1",
    )

    from app import app

    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client
    server.shutdown()


@pytest.fixture
def provider_requests():
    FakeOpenAI.received.clear()
    return FakeOpenAI.received
