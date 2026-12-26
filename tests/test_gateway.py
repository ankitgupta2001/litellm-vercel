"""End-to-end tests: gateway auth + real LiteLLM + fake provider."""

import logging

import pytest

from conftest import ALICE_KEY, BOB_KEY, MASTER_KEY, PROVIDER_KEY

MODEL = "openai/gpt-6-luna"
CHAT = {"model": MODEL, "messages": [{"role": "user", "content": "hi"}]}


def bearer(key):
    return {"Authorization": f"Bearer {key}"}


@pytest.mark.parametrize("key", [ALICE_KEY, BOB_KEY, MASTER_KEY])
@pytest.mark.parametrize("path", ["/v1/chat/completions", "/chat/completions"])
def test_each_key_can_chat(client, key, path):
    response = client.post(path, json=CHAT, headers=bearer(key))
    assert response.status_code == 200, response.text
    assert response.json()["choices"][0]["message"]["content"] == "hello"


def test_provider_sees_only_the_provider_key(client, provider_requests):
    client.post("/v1/chat/completions", json=CHAT, headers=bearer(ALICE_KEY))
    (request,) = provider_requests
    assert request["headers"]["authorization"] == f"Bearer {PROVIDER_KEY}"
    assert ALICE_KEY not in str(request)
    assert MASTER_KEY not in str(request)


def test_streaming(client):
    response = client.post(
        "/v1/chat/completions", json={**CHAT, "stream": True}, headers=bearer(ALICE_KEY)
    )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert '"hel"' in response.text and '"lo"' in response.text
    assert "[DONE]" in response.text


def test_anthropic_style_request_with_x_api_key(client):
    response = client.post(
        "/v1/messages",
        json={**CHAT, "max_tokens": 10},
        headers={"x-api-key": ALICE_KEY, "anthropic-version": "2023-06-01"},
    )
    assert response.status_code == 200, response.text
    assert response.json()["content"][0]["text"] == "hello"


def test_responses_api(client):
    response = client.post(
        "/v1/responses", json={"model": MODEL, "input": "hi"}, headers=bearer(ALICE_KEY)
    )
    assert response.status_code == 200, response.text
    assert response.json()["output"][0]["content"][0]["text"] == "hello"


def test_one_users_failure_does_not_block_another(client):
    failing = {**CHAT, "messages": [{"role": "user", "content": "fail"}]}
    for _ in range(3):
        response = client.post(
            "/v1/chat/completions", json=failing, headers=bearer(ALICE_KEY)
        )
        assert response.status_code == 500
    response = client.post("/v1/chat/completions", json=CHAT, headers=bearer(BOB_KEY))
    assert response.status_code == 200, response.text


def test_models_lists_only_configured_providers(client):
    response = client.get("/v1/models", headers=bearer(ALICE_KEY))
    assert response.status_code == 200
    assert [m["id"] for m in response.json()["data"]] == [MODEL]


@pytest.mark.parametrize("headers", [{}, bearer(""), bearer("sk-wrong")])
@pytest.mark.parametrize("path", ["/v1/models", "/", "/openapi.json", "/key/list"])
def test_missing_or_wrong_key_is_rejected(client, headers, path):
    response = client.get(path, headers=headers)
    assert response.status_code == 401
    assert response.json()["error"]["message"]


def test_non_ascii_key_is_rejected_cleanly(client):
    response = client.get(
        "/v1/models", headers={"Authorization": "Bearer clé".encode("latin-1")}
    )
    assert response.status_code == 401


@pytest.mark.parametrize(
    "method, path",
    [
        ("GET", "/key/list"),
        ("POST", "/key/generate"),
        ("GET", "/model/info"),
        ("POST", "/config/update"),
        ("GET", "/v1/models-something-else"),
        ("POST", "/v1/messages/batches"),
        ("POST", "/v1/chat/completions/../../../key/generate"),
        ("DELETE", "/v1/models/anything"),
    ],
)
def test_user_keys_cannot_reach_other_routes(client, method, path):
    response = client.request(method, path, headers=bearer(ALICE_KEY))
    assert response.status_code == 403


def test_master_key_can_reach_admin_routes(client):
    assert client.get("/model/info", headers=bearer(MASTER_KEY)).status_code == 200


def test_other_litellm_key_headers_do_not_interfere(client):
    headers = {**bearer(ALICE_KEY), "x-litellm-api-key": "sk-junk", "api-key": "sk-junk"}
    response = client.post("/v1/chat/completions", json=CHAT, headers=headers)
    assert response.status_code == 200, response.text


def test_health_is_public(client):
    assert client.get("/health/liveliness").status_code == 200


def test_requests_are_logged_by_user_name_without_keys(client, caplog):
    with caplog.at_level(logging.INFO, logger="gateway"):
        client.get("/v1/models", headers=bearer(ALICE_KEY))
    assert "user=alice" in caplog.text
    assert ALICE_KEY not in caplog.text
