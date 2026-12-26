# Administration

## Users

Users are listed in the `CLIENT_API_KEYS` variable in Vercel:

```
alice:sk-xxx,bob:sk-yyy
```

- **Add a user:** append `,name:key`.
- **Remove a user:** delete their `name:key` entry.
- **Replace a key:** change the part after the colon.

Then [redeploy](deployment.md#updating). Create keys with `echo "sk-$(openssl rand -hex 32)"`, and give each user their key and the [Using the API](usage.md) page.

The app refuses to start if the master key is missing, two users share a key, or a user has the master key.

## If a key leaks

1. Replace the key in Vercel. For a provider key, revoke it in the provider's dashboard first.
2. Redeploy.
3. Delete older deployments in Vercel. They keep working at their own URLs with the old keys.

## Logs

Each request that passes the key check writes one line to the Vercel logs. It never includes keys or messages:

```
user=alice POST /v1/chat/completions status=200 duration=1.42s
```

Hobby keeps logs for 1 hour.

## Token usage

The gateway does not store token counts. See the total for all users in each provider's dashboard. Users can see their own counts in the `usage` field of each [API reply](usage.md#token-usage).

## Spending limits

Set these in each provider's own account. The provider enforces them, so they work even though the gateway stores nothing.

| Provider | How to cap spend |
| --- | --- |
| [OpenAI](https://developers.openai.com/api/docs/guides/spend-limits) | Project **Limits > Spend**, and turn on **Enforce a hard limit** |
| [Anthropic](https://platform.claude.com/docs/en/manage-claude/workspaces) | Monthly spend limit on the organization, or on a workspace you create |
| [Gemini](https://aistudio.google.com/docs/billing) | AI Studio **Spend > Monthly spend cap** (per project, experimental) |
| [Groq](https://console.groq.com/docs/spend-limits) | **Settings > Billing > Limits** (paid tier) |
| [Qwen](https://www.alibabacloud.com/help/en/model-studio/bill-query-and-cost-management) | **Budget Management**, and enable stopping when the budget is reached |
| [DeepSeek](https://api-docs.deepseek.com/quick_start/error_codes/) | Prepaid: only top up what you can spend |
| [Cerebras](https://inference-docs.cerebras.ai/console/account-billing) | Prepaid: keep auto-recharge off |

These limits can lag by several minutes, so leave some margin. They cover everyone using that provider key, not one user.
