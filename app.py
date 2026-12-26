"""Vercel entrypoint: the LiteLLM proxy behind per-user API keys."""

import os

from gateway.auth import register_auth_middleware
from gateway.config_loader import apply_default_env, build_active_config_file

CONFIG_PATH = os.path.join(os.path.dirname(__file__), "litellm_config.yaml")

# LiteLLM reads its environment at import time, so this must run first.
apply_default_env()
os.environ["CONFIG_FILE_PATH"] = build_active_config_file(CONFIG_PATH)

from litellm.proxy import proxy_server  # noqa: E402

app = proxy_server.app
register_auth_middleware(app)
