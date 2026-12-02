# Second-Brain Runtime

Jarvis exposes a bounded advisory endpoint at `POST /api/second-brain`.

## What it does
1. Reads only the canonical files listed in `src/integrations/second_brain.py` from the private `Jarvis-State` repository.
2. Builds a minimal context packet around the submitted task, decision criteria, evidence, and review mode.
3. Sends the packet to the configured model through an OpenAI-compatible endpoint (default: self-hosted Ollama).
4. Returns the model's structured advisory response and usage metadata.

## What it does not do
- It cannot publish, spend, trade, sign, delete, transfer funds, or write back to canonical state.
- It does not expose GitHub or LLM API secrets in responses.
- Model recommendations do not become canonical state automatically.

## Required deployment secrets
These must be configured in the deployment environment and never committed to GitHub:

- `GITHUB_STATE_TOKEN` — narrowly scoped read access to `Jarvis-State`.

## Local model (default)
Install Ollama (https://ollama.com), then run `ollama pull qwen2.5:7b` (Apache-2.0 open weights). No API key is needed.

Optional settings:
- `JARVIS_LLM_BASE_URL` (default `http://localhost:11434/v1`; calls `POST {base}/chat/completions`). Set to `https://openrouter.ai/api/v1` to use OpenRouter, and also set `JARVIS_SECOND_BRAIN_MODEL` to an OpenRouter model id (for example `openai/gpt-4o-mini`); the default `qwen2.5:7b` is not an OpenRouter id. If the default localhost URL is unreachable, the endpoint returns 503 ("LLM host unreachable").
- `JARVIS_LLM_API_KEY` (applies to any host; `OPENROUTER_API_KEY` is used as a fallback only when the base URL host is `openrouter.ai`; the Authorization header is sent only if a key is set)
- `JARVIS_LLM_TIMEOUT` (seconds, default `120`; local models can be slow on first load)
- `JARVIS_STATE_OWNER` (default `theboydsbusinessgroup-ctrl`)
- `JARVIS_STATE_REPO` (default `Jarvis-State`)
- `JARVIS_STATE_REF` (default `main`)
- `JARVIS_SECOND_BRAIN_MODEL` (default `qwen2.5:7b`)

## Review modes
- `parallel`: the reviewer receives a neutral task without the orchestrator's conclusion.
- `adversarial`: the evidence field may include a proposed plan for the reviewer to attack.

## Security boundary
The runtime remains advisory-only. Any future write-back mechanism must be separately authenticated, policy-checked, auditable, and idempotent.
