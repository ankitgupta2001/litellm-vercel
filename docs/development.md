# Development

Needs [uv](https://docs.astral.sh/uv/). It installs Python 3.12 if you don't have it.

## Run locally

```bash
cp .env.example .env    # then fill it in
uv sync
uv run --env-file .env uvicorn app:app --port 4000
```

The gateway is then at `http://localhost:4000`.

## Tests

```bash
uv run pytest
```

They run the real app against a fake provider, so they need no real keys and cost nothing. They can't tell you whether a real provider still offers a model.

- `tests/test_gateway.py`: keys, endpoints, streaming, errors
- `tests/test_config.py`: key parsing, model filtering, and whether `litellm_config.yaml` is consistent

## Upgrading LiteLLM

```bash
uv lock --upgrade-package litellm
uv sync
uv run pytest
```

Commit `uv.lock` afterwards.

`pyproject.toml` leaves out some heavy packages (`override-dependencies`) to stay under Vercel's 500 MB limit. If an upgrade fails with `ModuleNotFoundError` for one of them, remove its line there and run `uv lock` again.
