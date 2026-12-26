# litellm-vercel

A small, stateless [LiteLLM](https://docs.litellm.ai) gateway for Vercel, meant for about 1-4 users. There is no database: users, keys and models all come from environment variables and one config file.

- Each user gets their own API key, which you add or remove yourself.
- Users never see your provider keys or the master key.
- Only providers you have set a key for are shown.
- Works with OpenAI and Anthropic style clients, including streaming.

## Quick start

1. Create a master key, plus one key per user:

   ```bash
   echo "sk-$(openssl rand -hex 32)"
   ```

2. Import this repo in Vercel and add these environment variables:

   | Variable | Value |
   | --- | --- |
   | `LITELLM_MASTER_KEY` | Your admin key |
   | `CLIENT_API_KEYS` | `alice:sk-xxx,bob:sk-yyy` |
   | At least one provider key | For example `OPENAI_API_KEY` |

3. Deploy, then check it:

   ```bash
   curl https://YOUR-APP.vercel.app/v1/models -H "Authorization: Bearer sk-xxx"
   ```

## Docs

| Page | What's in it |
| --- | --- |
| [Deployment](docs/deployment.md) | Deploying, updating, rolling back, Hobby plan limits |
| [Configuration](docs/configuration.md) | Environment variables, models, fallbacks |
| [Administration](docs/administration.md) | Managing users, logs, spending limits, leaked keys |
| [Using the API](docs/usage.md) | Send this one to your users |
| [Architecture](docs/architecture.md) | How it works, and what it can't do |
| [Development](docs/development.md) | Running locally, tests, upgrades |
| [Troubleshooting](docs/troubleshooting.md) | Common errors and fixes |
