# Troubleshooting

Start with the **Logs** tab in Vercel. Hobby keeps logs for 1 hour, so repeat the request if needed.

| Problem | Likely cause and fix |
| --- | --- |
| Every request returns 500 | The app failed to start. The log gives the reason, such as `LITELLM_MASTER_KEY is not set`. Fix the variable and redeploy. |
| Production works but a preview fails | The variables are only set for Production. Add them for Preview too, or ignore previews. |
| A Vercel login page appears | Turn off **Settings > Deployment Protection** for that deployment. |
| 401 `Missing API key` | Send `Authorization: Bearer sk-xxx` or `x-api-key: sk-xxx`. |
| 401 `Invalid API key` | The key is wrong, or you changed `CLIENT_API_KEYS` without redeploying. |
| 403 `This endpoint requires the master key` | User keys can't call that endpoint. See the [list](usage.md#endpoints). An extra or missing `/v1` in the base URL also causes this. |
| A model is missing from `/v1/models` | Its provider key is blank, or was added without redeploying. |
| An authentication error from a provider | The provider key is wrong or revoked. |
| Model not found, from a provider | The provider retired or renamed it. Update `litellm_config.yaml`. |
| 429 or an insufficient balance error | You hit a provider's rate limit, spending limit or prepaid balance. |
| 504 `FUNCTION_INVOCATION_TIMEOUT` | The request took over 300 seconds. Use streaming, a faster model or a shorter prompt. |
| 413 | The request is over 4.5 MB. |
| The first request is slow | Normal: LiteLLM is starting up. |
| The build fails on size | A dependency grew. See [Development](development.md#upgrading-litellm). |
