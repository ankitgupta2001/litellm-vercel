# Configuration

Secrets go in environment variables. Everything else is in `litellm_config.yaml`. Both need a [new deployment](deployment.md#updating) to take effect.

## Environment variables

| Variable | Required | Notes |
| --- | --- | --- |
| `LITELLM_MASTER_KEY` | Yes | Admin key. Never share it. |
| `CLIENT_API_KEYS` | For users | `name:key` pairs separated by commas |
| `OPENAI_API_KEY` | At least one provider | |
| `ANTHROPIC_API_KEY` | | |
| `GEMINI_API_KEY` | | |
| `DEEPSEEK_API_KEY` | | |
| `DASHSCOPE_API_KEY` | | Qwen, international endpoint |
| `GROQ_API_KEY` | | |
| `CEREBRAS_API_KEY` | | |
| `LITELLM_LOG` | No | Default `WARNING`. Use `DEBUG` only briefly, as it can log message contents. |
| `NO_DOCS`, `NO_OPENAPI` | No | Default `True`, which turns off LiteLLM's docs pages |

A provider with no key is hidden: its models are not listed and are removed from fallbacks.

## Models

Add an entry under `model_list` in `litellm_config.yaml`:

```yaml
- model_name: groq/some-model        # the name users send
  litellm_params:
    model: groq/some-model           # provider/model for LiteLLM
    api_key: os.environ/GROQ_API_KEY
```

Always write keys as `os.environ/NAME`. Never paste a real key into this file.

For a provider that LiteLLM doesn't know but that is OpenAI-compatible, use the `openai/` prefix and set `api_base`, as the Qwen entry does.

### Adding a new provider

1. Add the model entry with a new `os.environ/NEW_API_KEY`.
2. Add `NEW_API_KEY=` to `.env.example`.
3. Add `NEW_API_KEY` to `PROVIDER_ENV_VARS` in `tests/conftest.py`.
4. Run `uv run pytest`, set the key in Vercel, and deploy.

### Removing or renaming a model

Update `fallbacks` in the same file too. The tests fail if a fallback names a model that doesn't exist. The gateway tests use `openai/gpt-6-luna`, so if you rename that one, change `MODEL` in `tests/test_gateway.py`.

Providers retire models regularly. When one stops working, check the provider's model list and update the name here.

## Fallbacks

If a model fails, LiteLLM tries the listed models in order:

```yaml
fallbacks:
  - anthropic/claude-sonnet-5-6: ["openai/gpt-6-luna", "gemini/gemini-3.5-flash-lite"]
```

The user may get an answer from a different model, billed to that provider.

## Other settings

| Setting | Why |
| --- | --- |
| `drop_params: true` | Ignores options a provider doesn't support instead of failing |
| `num_retries: 1`, `request_timeout: 180` | Retries once, and limits how long the gateway waits for a provider. Vercel still stops the whole request at 300 seconds. |
| `turn_off_message_logging: true` | Keeps prompts and replies out of LiteLLM's logging |
| `disable_cooldowns: true` | Stops one user's failed request from blocking a model for everyone |
