# Architecture

```
client --user key--> gateway/auth.py --master key--> LiteLLM --provider key--> provider
```

Everything runs in one Vercel Function.

## Files

| File | Purpose |
| --- | --- |
| `app.py` | Vercel entrypoint. Prepares the config, loads LiteLLM, adds the key check. |
| `gateway/auth.py` | Checks user keys, limits which endpoints they can call, logs requests |
| `gateway/config_loader.py` | Sets defaults and hides models that have no provider key |
| `litellm_config.yaml` | Models, fallbacks and LiteLLM settings |
| `pyproject.toml`, `uv.lock` | Dependencies, with some heavy ones left out |
| `.vercelignore` | Keeps `.env`, tests and docs out of deployments |

## Startup

1. `app.py` sets defaults, then writes a filtered copy of the config to the temp directory, the only place Vercel allows writing. It contains key names, not key values.
2. LiteLLM loads. It reads its environment on import, so step 1 must come first.
3. The key check is added in front of LiteLLM. Startup stops here if the keys are set up unsafely.

## Each request

1. `/health/liveliness` passes without a key. Everything else needs one.
2. The key is read from `Authorization: Bearer` or `x-api-key`. A missing or unknown key gets 401.
3. User keys can only call a fixed list of endpoints. Others get 403. The master key can call anything.
4. All incoming key headers are removed and replaced with the master key. Without a database, LiteLLM accepts only that key.
5. LiteLLM calls the provider with your provider key and returns or streams the reply.

## What stateless means here

Nothing is saved between requests, so there is nothing to back up or migrate. It also means the gateway has:

- No budgets, usage history or per-user rate limits
- No key changes without a redeploy
- No admin dashboard for managing keys
- The same models for every user

Those features need shared storage such as Redis or Postgres.
