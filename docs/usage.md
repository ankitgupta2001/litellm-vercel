# Using the API

You need two things from the admin: the gateway address and your own API key. Keep the key private.

## List the models

```bash
curl https://YOUR-APP.vercel.app/v1/models -H "Authorization: Bearer sk-xxx"
```

Use the `id` values exactly as shown, including the part before the slash.

## OpenAI clients

Set the base URL to `https://YOUR-APP.vercel.app/v1`:

```python
from openai import OpenAI

client = OpenAI(base_url="https://YOUR-APP.vercel.app/v1", api_key="sk-xxx")
reply = client.chat.completions.create(
    model="openai/gpt-6-luna",
    messages=[{"role": "user", "content": "Hello"}],
)
print(reply.choices[0].message.content)
```

Any app that lets you set an OpenAI base URL and key should work the same way.

## Anthropic clients

Set the base URL without `/v1`:

```python
from anthropic import Anthropic

client = Anthropic(base_url="https://YOUR-APP.vercel.app", api_key="sk-xxx")
reply = client.messages.create(
    model="anthropic/claude-sonnet-5-6",
    max_tokens=500,
    messages=[{"role": "user", "content": "Hello"}],
)
print(reply.content[0].text)
```

## Token usage

Normal replies include a `usage` field. For streamed chat completions, ask for it with `"stream_options": {"include_usage": true}`.

## Endpoints

| Endpoint | Also works without `/v1` |
| --- | --- |
| `POST /v1/chat/completions` | Yes |
| `POST /v1/completions` | Yes |
| `POST /v1/responses` | Yes |
| `POST /v1/embeddings` (only if the admin added an embedding model) | Yes |
| `GET /v1/models` | Yes |
| `POST /v1/messages` and `/v1/messages/count_tokens` | No |

Anything else returns 403.

## Good to know

- The first request after a quiet period is slow while the gateway starts.
- Requests are cut off after 300 seconds. Stream long answers so you see them as they arrive.
- Requests over 4.5 MB fail, so shrink large images.
- If a model is down, another one may answer instead. The `model` field in the reply can help you tell.
