"""Per-user API keys for a LiteLLM proxy that has no database."""

import hmac
import logging
import os
import sys
import time

from starlette.datastructures import Headers
from starlette.responses import JSONResponse

logger = logging.getLogger("gateway")

PUBLIC_PATHS = {"/health/liveliness"}

# The only routes user keys may call. Everything else needs the master key.
CLIENT_ROUTES = {
    (method, prefix + path)
    for prefix in ("", "/v1")
    for method, path in (
        ("POST", "/chat/completions"),
        ("POST", "/completions"),
        ("POST", "/embeddings"),
        ("POST", "/responses"),
        ("GET", "/models"),
    )
} | {("POST", "/v1/messages"), ("POST", "/v1/messages/count_tokens")}

# Every header LiteLLM may read a key from.
KEY_HEADERS = {
    b"authorization",
    b"x-api-key",
    b"api-key",
    b"x-litellm-api-key",
    b"x-goog-api-key",
    b"ocp-apim-subscription-key",
}


def load_keys() -> tuple[str, dict[str, str]]:
    """Return the master key and a {key: user name} map, refusing unsafe setups."""
    master_key = os.getenv("LITELLM_MASTER_KEY", "").strip()
    if not master_key:
        raise RuntimeError("LITELLM_MASTER_KEY is not set")

    client_keys: dict[str, str] = {}
    entries = [e.strip() for e in os.getenv("CLIENT_API_KEYS", "").split(",")]
    for number, entry in enumerate(filter(None, entries), start=1):
        name, separator, key = entry.partition(":")
        if not separator:
            name, key = f"user{number}", entry
        name, key = name.strip(), key.strip()
        if not name or not key:
            raise RuntimeError(f"CLIENT_API_KEYS entry {number} must be name:key")
        if key == master_key:
            raise RuntimeError(f"CLIENT_API_KEYS: {name} is using the master key")
        if key in client_keys:
            raise RuntimeError(f"CLIENT_API_KEYS: {name} has a duplicate key")
        client_keys[key] = name
    return master_key, client_keys


def extract_token(headers: Headers) -> str:
    auth = headers.get("authorization", "")
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    return headers.get("x-api-key", "").strip()


def keys_match(a: str, b: str) -> bool:
    # Compare bytes: compare_digest raises on non-ASCII strings.
    return hmac.compare_digest(a.encode(), b.encode())


def error(status: int, message: str) -> JSONResponse:
    """OpenAI-style error, so client SDKs show the message."""
    return JSONResponse(
        {"error": {"message": message, "type": "auth_error", "code": str(status)}},
        status_code=status,
    )


class ClientKeyGateway:
    """ASGI middleware that checks user keys and hands LiteLLM the master key."""

    def __init__(self, app, master_key: str, client_keys: dict[str, str]):
        self.app = app
        self.master_key = master_key
        self.client_keys = client_keys

    async def __call__(self, scope, receive, send):
        # LiteLLM checks WebSocket keys itself, so those need the master key.
        if scope["type"] != "http" or scope["path"] in PUBLIC_PATHS:
            return await self.app(scope, receive, send)

        token = extract_token(Headers(scope=scope))
        if not token:
            return await error(401, "Missing API key")(scope, receive, send)

        if keys_match(token, self.master_key):
            user = "admin"
        else:
            user = next(
                (n for k, n in self.client_keys.items() if keys_match(token, k)), None
            )
            if user is None:
                return await error(401, "Invalid API key")(scope, receive, send)
            if (scope["method"], scope["path"]) not in CLIENT_ROUTES:
                message = "This endpoint requires the master key"
                return await error(403, message)(scope, receive, send)

        headers = [(k, v) for k, v in scope["headers"] if k.lower() not in KEY_HEADERS]
        headers.append((b"authorization", f"Bearer {self.master_key}".encode()))

        status = 500
        started = time.monotonic()

        async def send_and_record(message):
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
            await send(message)

        try:
            await self.app({**scope, "headers": headers}, receive, send_and_record)
        finally:
            logger.info(
                "user=%s %s %s status=%s duration=%.2fs",
                user,
                scope["method"],
                scope["path"],
                status,
                time.monotonic() - started,
            )


def register_auth_middleware(app) -> None:
    master_key, client_keys = load_keys()
    if not logger.handlers:
        logger.addHandler(logging.StreamHandler(sys.stdout))
    logger.setLevel(logging.INFO)
    app.add_middleware(
        ClientKeyGateway, master_key=master_key, client_keys=client_keys
    )
