import os
import tempfile
import yaml

from litellm.proxy import proxy_server

CONFIG_PATH = os.path.join(os.path.dirname(__file__), "litellm_config.yaml")

with open(CONFIG_PATH, "r", encoding="utf-8") as f:
    config = yaml.safe_load(f) or {}

active_models = []
active_names = set()

for entry in config.get("model_list", []):
    api_key_ref = entry.get("litellm_params", {}).get("api_key", "")
    # Keep models whose env var is set and non-empty
    if isinstance(api_key_ref, str) and api_key_ref.startswith("os.environ/"):
        env_var = api_key_ref.split("/", 1)[1]
        if not os.getenv(env_var, "").strip():
            continue
    active_models.append(entry)
    active_names.add(entry["model_name"])

config["model_list"] = active_models

# Clean up fallback lists so they never point to hidden models
settings = config.get("litellm_settings", {})
if "fallbacks" in settings:
    cleaned_fallbacks = []
    for fb_rule in settings["fallbacks"]:
        for primary, targets in fb_rule.items():
            if primary in active_names:
                valid_targets = [t for t in targets if t in active_names]
                if valid_targets:
                    cleaned_fallbacks.append({primary: valid_targets})
    settings["fallbacks"] = cleaned_fallbacks
    config["litellm_settings"] = settings

# Write filtered config to /tmp (writable on Vercel serverless)
tmp_cfg = os.path.join(tempfile.gettempdir(), "litellm_config_active.yaml")
with open(tmp_cfg, "w", encoding="utf-8") as f:
    yaml.safe_dump(config, f)

os.environ["CONFIG_FILE_PATH"] = tmp_cfg

app = proxy_server.app
