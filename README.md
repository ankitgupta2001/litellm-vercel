# litellm-vercel

A small, stateless [LiteLLM](https://docs.litellm.ai) gateway for Vercel, meant for about 1-4 users. There is no database: users, keys and models all come from environment variables and one config file.

- Each user gets their own API key, which you add or remove yourself.
- Users never see your provider keys or the master key.
- Only providers you have set a key for are shown.
- Works with OpenAI and Anthropic style clients, including streaming.

## One-click deploy

[![Deploy with Vercel](https://vercel.com/button)](https://vercel.com/new/clone?repository-url=https%3A%2F%2Fgithub.com%2Fankitgupta2001%2Flitellm-vercel%2Ftree%2Fvercel-prod&project-name=litellm-gateway&repository-name=litellm-gateway&env=LITELLM_MASTER_KEY,CLIENT_API_KEYS,ANTHROPIC_API_KEY&envDescription=Your%20admin%20key%2C%20then%20name%3Akey%20pairs%20for%20users%2C%20then%20your%20Anthropic%20key&envLink=https%3A%2F%2Fgithub.com%2Fankitgupta2001%2Flitellm-vercel%2Fblob%2Fvercel-prod%2Fdocs%2Fconfiguration.md)

The button copies this branch into a new repository in your GitHub account and asks for:

| Variable | What to enter |
| --- | --- |
| `LITELLM_MASTER_KEY` | A new admin key: `echo "sk-$(openssl rand -hex 32)"` |
| `CLIENT_API_KEYS` | One `name:key` per user or device, such as `laptop:sk-xxx,phone:sk-yyy` |
| `ANTHROPIC_API_KEY` | Your Anthropic key |

Add other [provider keys](docs/configuration.md#environment-variables) in Vercel afterwards, then redeploy.

Later changes go to the new copy, not to this repository. To deploy this repository itself, use the quick start below.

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
