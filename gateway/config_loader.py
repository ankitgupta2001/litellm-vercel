import os
import tempfile

import yaml

DEFAULTS = {
    "LITELLM_MODE": "PRODUCTION",
    "LITELLM_LOG": "WARNING",
    "NO_DOCS": "True",
    "NO_OPENAPI": "True",
}


def apply_default_env() -> None:
    """Apply stateless production defaults before LiteLLM is imported."""
    for key, value in DEFAULTS.items():
        if not os.getenv(key, "").strip():
            os.environ[key] = value


def filter_active_models(config: dict) -> tuple[list[dict], set[str]]:
    """Keep only models whose os.environ/* API key is set and non-empty."""
    active_models = []
    active_names = set()

    for entry in config.get("model_list") or []:
        api_key_ref = entry.get("litellm_params", {}).get("api_key", "")
        if isinstance(api_key_ref, str) and api_key_ref.startswith("os.environ/"):
            env_var = api_key_ref.split("/", 1)[1]
            if not os.getenv(env_var, "").strip():
                continue
        active_models.append(entry)
        active_names.add(entry["model_name"])

    return active_models, active_names


def clean_fallbacks(fallbacks: list | None, active_names: set[str]) -> list:
    """Remove fallback rules or targets pointing to hidden models."""
    cleaned = []
    for rule in fallbacks or []:
        for primary, targets in rule.items():
            if primary in active_names:
                valid_targets = [t for t in targets if t in active_names]
                if valid_targets:
                    cleaned.append({primary: valid_targets})
    return cleaned


def build_active_config_file(source_path: str) -> str:
    """Filter models/fallbacks and write the result to a writable temp file."""
    with open(source_path, encoding="utf-8") as f:
        config = yaml.safe_load(f) or {}
    active_models, active_names = filter_active_models(config)
    config["model_list"] = active_models

    settings = config.get("litellm_settings") or {}
    if "fallbacks" in settings:
        settings["fallbacks"] = clean_fallbacks(settings["fallbacks"], active_names)
        config["litellm_settings"] = settings

    # Only the temp directory is writable on Vercel.
    tmp_path = os.path.join(tempfile.gettempdir(), "litellm_config_active.yaml")
    with open(tmp_path, "w", encoding="utf-8") as f:
        yaml.safe_dump(config, f)
    return tmp_path
