"""Unit tests for key parsing, config filtering and the shipped config file."""

import os

import pytest
import yaml

from conftest import PROVIDER_ENV_VARS, ROOT
from gateway.auth import load_keys
from gateway.config_loader import (
    apply_default_env,
    build_active_config_file,
    clean_fallbacks,
    filter_active_models,
)

CONFIG_PATH = ROOT / "litellm_config.yaml"


def set_keys(monkeypatch, master, clients):
    monkeypatch.setenv("LITELLM_MASTER_KEY", master)
    monkeypatch.setenv("CLIENT_API_KEYS", clients)


def test_load_keys_accepts_named_and_plain_keys(monkeypatch):
    set_keys(monkeypatch, "sk-admin", " alice:sk-a , sk-b ,")
    assert load_keys() == ("sk-admin", {"sk-a": "alice", "sk-b": "user2"})


@pytest.mark.parametrize(
    "master, clients",
    [
        ("", "alice:sk-a"),  # LiteLLM must never start without a master key
        ("sk-admin", "alice:sk-admin"),  # a user must not hold the master key
        ("sk-admin", "alice:sk-a,bob:sk-a"),  # each user needs their own key
        ("sk-admin", "alice:"),
    ],
)
def test_load_keys_rejects_unsafe_setups(monkeypatch, master, clients):
    set_keys(monkeypatch, master, clients)
    with pytest.raises(RuntimeError):
        load_keys()


def test_defaults_fill_blank_values_but_keep_overrides(monkeypatch):
    monkeypatch.setenv("NO_DOCS", "")
    monkeypatch.setenv("LITELLM_LOG", "DEBUG")
    apply_default_env()
    assert os.environ["NO_DOCS"] == "True"
    assert os.environ["LITELLM_LOG"] == "DEBUG"


def test_models_without_a_provider_key_are_hidden(monkeypatch):
    monkeypatch.setenv("SET_KEY", "x")
    monkeypatch.setenv("BLANK_KEY", "  ")
    config = {
        "model_list": [
            {"model_name": "on", "litellm_params": {"api_key": "os.environ/SET_KEY"}},
            {"model_name": "off", "litellm_params": {"api_key": "os.environ/BLANK_KEY"}},
        ]
    }
    models, names = filter_active_models(config)
    assert names == {"on"} and len(models) == 1


def test_empty_model_list_and_fallbacks():
    assert filter_active_models({"model_list": None}) == ([], set())
    assert clean_fallbacks(None, set()) == []


def test_fallbacks_only_point_to_active_models():
    rules = [{"a": ["b", "gone"]}, {"gone": ["a"]}, {"b": ["gone"]}]
    assert clean_fallbacks(rules, {"a", "b"}) == [{"a": ["b"]}]


def test_active_config_never_contains_secrets(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "very-secret")
    with open(build_active_config_file(str(CONFIG_PATH))) as f:
        assert "very-secret" not in f.read()


def test_shipped_config_is_consistent():
    config = yaml.safe_load(CONFIG_PATH.read_text())
    names = {m["model_name"] for m in config["model_list"]}
    for rule in config["litellm_settings"]["fallbacks"]:
        for primary, targets in rule.items():
            assert {primary, *targets} <= names

    env_example = (ROOT / ".env.example").read_text()
    for model in config["model_list"]:
        env_var = model["litellm_params"]["api_key"].removeprefix("os.environ/")
        assert env_var in PROVIDER_ENV_VARS
        # A comment after "KEY=" can be imported as the value and enable the provider.
        assert f"\n{env_var}=\n" in env_example


def test_shipped_config_has_no_retired_models():
    models = {
        m["litellm_params"]["model"]
        for m in yaml.safe_load(CONFIG_PATH.read_text())["model_list"]
    }
    assert not models & {"anthropic/claude-sonnet-4-5", "deepseek/deepseek-chat"}
