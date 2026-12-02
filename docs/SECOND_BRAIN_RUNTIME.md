# Second-Brain Runtime

Jarvis exposes a bounded advisory endpoint at `POST /api/second-brain`.

## What it does
1. Reads only the canonical files listed in `src/integrations/second_brain.py` from the private `Jarvis-State` repository.
2. Builds a minimal context packet around the submitted task, decision criteria, evidence, and review mode.
3. Sends the packet to the configured model to Claude (default) via the Anthropic Messages API. An OpenAI-compatible endpoint such as self-hosted Ollama is an opt-in alternative.
4. Returns the model's structured advisory response and usage metadata.

## What it does not do
- It cannot publish, spend, trade, sign, delete, transfer funds, or write back to canonical state.
- It does not expose GitHub or LLM API secrets in responses.
- Model recommendations do not become canonical state automatically.

## Required deployment secrets
These must be configured in the deployment environment and never committed to GitHub:

- `GITHUB_STATE_TOKEN` — narrowly scoped read access to `Jarvis-State`.

## LLM provider resolution
The first matching rule wins:

1. `JARVIS_LLM_BASE_URL` set: OpenAI-compatible path (`POST {base}/chat/completions`), for example local Ollama. Default model `qwen2.5:7b`.
2. `ANTHROPIC_API_KEY` set: Anthropic Messages API (`POST https://api.anthropic.com/v1/messages`, headers `x-api-key`, `anthropic-version: 2023-06-01`). Default model `claude-sonnet-5-5`.
3. `OPENROUTER_API_KEY` set: OpenRouter (`https://openrouter.ai/api/v1`). Default model `anthropic/claude-sonnet-5`.
4. Otherwise the endpoint returns 503 with "No LLM configured: set ANTHROPIC_API_KEY".

`ANTHROPIC_API_KEY` is only ever sent to `api.anthropic.com`; `OPENROUTER_API_KEY` only to `openrouter.ai`.

## Local model (opt-in, free)
Install Ollama (https://ollama.com), run `ollama pull qwen2.5:7b`, and set `JARVIS_LLM_BASE_URL=http://localhost:11434/v1`. No API key is needed.

Optional settings:
- `ANTHROPIC_API_KEY` (default provider; deployment secret, never commit)
- `JARVIS_LLM_BASE_URL` (opt-in OpenAI-compatible endpoint; set to `https://openrouter.ai/api/v1` to force OpenRouter and also set `JARVIS_SECOND_BRAIN_MODEL` to an OpenRouter model id)
- `JARVIS_LLM_API_KEY` (key for the `JARVIS_LLM_BASE_URL` host; `OPENROUTER_API_KEY` is used as a fallback only when that host is `openrouter.ai`; the Authorization header is sent only if a key is set)
- `JARVIS_LLM_TIMEOUT` (seconds, default `120`)
- `JARVIS_STATE_OWNER` (default `theboydsbusinessgroup-ctrl`)
- `JARVIS_STATE_REPO` (default `Jarvis-State`)
- `JARVIS_STATE_REF` (default `main`)
- `JARVIS_SECOND_BRAIN_MODEL` (overrides the per-provider default model; on the direct Anthropic path a value containing `/`, such as an OpenRouter id, is ignored)
- `JARVIS_ANTHROPIC_MODEL` (Anthropic direct path only; takes precedence over `JARVIS_SECOND_BRAIN_MODEL`; default `claude-sonnet-5-5`)

## Review modes
- `parallel`: the reviewer receives a neutral task without the orchestrator's conclusion.
- `adversarial`: the evidence field may include a proposed plan for the reviewer to attack.

## Security boundary
The runtime remains advisory-only. Any future write-back mechanism must be separately authenticated, policy-checked, auditable, and idempotent.
