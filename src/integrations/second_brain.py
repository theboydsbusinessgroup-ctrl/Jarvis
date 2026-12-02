from __future__ import annotations

import base64
import json
import os
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlparse
from urllib.request import Request, urlopen

STATE_OWNER = os.getenv("JARVIS_STATE_OWNER", "theboydsbusinessgroup-ctrl")
STATE_REPO = os.getenv("JARVIS_STATE_REPO", "Jarvis-State")
STATE_REF = os.getenv("JARVIS_STATE_REF", "main")
MODEL_OVERRIDE_ENV = "JARVIS_SECOND_BRAIN_MODEL"
ANTHROPIC_MODEL_ENV = "JARVIS_ANTHROPIC_MODEL"
ANTHROPIC_MODEL = "claude-sonnet-5-5"
OPENROUTER_MODEL = "anthropic/claude-sonnet-5"
OLLAMA_MODEL = "qwen2.5:7b"
ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"
ANTHROPIC_VERSION = "2023-06-01"
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
NO_LLM_ERROR = "No LLM configured: set ANTHROPIC_API_KEY"
SYSTEM_PROMPT = "You are Jarvis's independent second-brain CTO/red-team reviewer. Follow the supplied output contract. Be concise, challenge assumptions, and do not reveal chain-of-thought."

DEFAULT_STATE_FILES = (
    "OPERATING_PROTOCOLS.md",
    "AGENT_ROLES.md",
    "CURRENT_STATUS.md",
    "REVENUE_PRIORITY.md",
    "DECISIONS.md",
    "CONTEXT_PACKET_SPEC.md",
)


@dataclass(frozen=True)
class SecondBrainResult:
    status: str
    model: str
    review_mode: str
    response: str | None = None
    error: str | None = None
    usage: dict[str, Any] | None = None
    truncated: bool = False
    note: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "model": self.model,
            "review_mode": self.review_mode,
            "response": self.response,
            "error": self.error,
            "usage": self.usage,
            "truncated": self.truncated,
            "note": self.note,
        }


def _request_json(url: str, *, headers: dict[str, str], method: str = "GET", body: dict[str, Any] | None = None, timeout: int = 20) -> dict[str, Any]:
    payload = None if body is None else json.dumps(body).encode("utf-8")
    req = Request(url, data=payload, headers=headers, method=method)
    try:
        with urlopen(req, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code}: {detail[:500]}") from exc
    except URLError as exc:
        raise RuntimeError(f"Network error: {exc.reason}") from exc


def load_private_state(paths: tuple[str, ...] = DEFAULT_STATE_FILES) -> dict[str, str]:
    token = os.getenv("GITHUB_STATE_TOKEN")
    if not token:
        raise RuntimeError("GITHUB_STATE_TOKEN is not configured")

    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "jarvis-control-plane",
    }
    state: dict[str, str] = {}
    for path in paths:
        encoded_path = quote(path, safe="/")
        url = f"https://api.github.com/repos/{STATE_OWNER}/{STATE_REPO}/contents/{encoded_path}?ref={quote(STATE_REF)}"
        data = _request_json(url, headers=headers)
        if data.get("encoding") != "base64" or not data.get("content"):
            raise RuntimeError(f"Unexpected GitHub content format for {path}")
        raw = base64.b64decode(data["content"])
        state[path] = raw.decode("utf-8", errors="replace")
    return state


def build_context_packet(*, task: str, decision_criteria: str = "", review_mode: str = "parallel", evidence: str = "") -> str:
    state = load_private_state()
    sections = [
        "# JARVIS SECOND-BRAIN CONTEXT PACKET",
        f"REVIEW_MODE: {review_mode.upper()}",
        "",
        "## TASK",
        task.strip(),
        "",
        "## DECISION CRITERIA",
        decision_criteria.strip() or "Revenue impact, risk, cost, speed, reversibility, compliance, and operational burden.",
        "",
        "## EVIDENCE",
        evidence.strip() or "No additional evidence supplied.",
    ]
    for path in DEFAULT_STATE_FILES:
        sections.extend(["", f"## STATE: {path}", state[path].strip()])
    sections.extend([
        "",
        "## OUTPUT CONTRACT",
        "Return: Decision (APPROVE/MODIFY/REJECT), Top reason, Required material changes, Risk if ignored, Eric required (YES/NO), Confidence (LOW/MEDIUM/HIGH). Do not reveal private chain-of-thought.",
    ])
    return "\n".join(sections)


def _model_for(default: str) -> str:
    return os.getenv(MODEL_OVERRIDE_ENV) or default


def _anthropic_model() -> str:
    explicit = os.getenv(ANTHROPIC_MODEL_ENV)
    if explicit:
        return explicit
    shared = os.getenv(MODEL_OVERRIDE_ENV)
    # OpenRouter-style ids ("vendor/model") are rejected by Anthropic's API.
    if shared and "/" not in shared:
        return shared
    return ANTHROPIC_MODEL


def call_second_brain(*, task: str, decision_criteria: str = "", review_mode: str = "parallel", evidence: str = "") -> SecondBrainResult:
    # Provider resolution: explicit OpenAI-compatible URL, Anthropic, OpenRouter, else not configured.
    explicit_base_url = os.getenv("JARVIS_LLM_BASE_URL")
    anthropic_key = os.getenv("ANTHROPIC_API_KEY")
    openrouter_key = os.getenv("OPENROUTER_API_KEY")

    if explicit_base_url:
        provider = "openai_compatible"
        model = _model_for(OLLAMA_MODEL)
        base_url = explicit_base_url.rstrip("/")
        host = (urlparse(base_url).hostname or "").lower()
        api_key = os.getenv("JARVIS_LLM_API_KEY")
        if not api_key and (host == "openrouter.ai" or host.endswith(".openrouter.ai")):
            api_key = openrouter_key
    elif anthropic_key:
        provider = "anthropic"
        model = _anthropic_model()
        api_key = anthropic_key
    elif openrouter_key:
        provider = "openai_compatible"
        model = _model_for(OPENROUTER_MODEL)
        base_url = OPENROUTER_BASE_URL
        api_key = openrouter_key
    else:
        return SecondBrainResult(
            status="not_configured",
            model=_anthropic_model(),
            review_mode=review_mode,
            error=NO_LLM_ERROR,
        )

    try:
        timeout = float(os.getenv("JARVIS_LLM_TIMEOUT") or 120)
        if timeout <= 0:
            timeout = 120
    except ValueError:
        timeout = 120

    try:
        packet = build_context_packet(
            task=task,
            decision_criteria=decision_criteria,
            review_mode=review_mode,
            evidence=evidence,
        )
        if provider == "anthropic":
            data = _request_json(
                ANTHROPIC_URL,
                method="POST",
                headers={
                    "x-api-key": api_key,
                    "anthropic-version": ANTHROPIC_VERSION,
                    "content-type": "application/json",
                },
                body={
                    "model": model,
                    "max_tokens": 1200,
                    "system": SYSTEM_PROMPT,
                    "messages": [{"role": "user", "content": packet}],
                },
                timeout=timeout,
            )
            text = "".join(
                block.get("text") or ""
                for block in (data.get("content") or [])
                if isinstance(block, dict) and block.get("type") == "text"
            ).strip()
            truncated = data.get("stop_reason") == "max_tokens"
        else:
            truncated = False
            body = {
                "model": model,
                "temperature": 0.2,
                "max_tokens": 1200,
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": packet},
                ],
            }
            headers = {"Content-Type": "application/json", "X-Title": "Jarvis Second Brain"}
            if api_key:
                headers["Authorization"] = f"Bearer {api_key}"
            data = _request_json(
                f"{base_url}/chat/completions",
                method="POST",
                headers=headers,
                body=body,
                timeout=timeout,
            )
            choices = data.get("choices") or []
            message = (choices[0].get("message") or {}) if choices else {}
            text = (message.get("content") or "").strip()
        if not text:
            raise RuntimeError("Model returned no usable text")
        return SecondBrainResult(
            status="ok",
            model=data.get("model") or model,
            review_mode=review_mode,
            response=text,
            usage=data.get("usage"),
            truncated=truncated,
            note="Response truncated: model hit max_tokens limit." if truncated else None,
        )
    except Exception as exc:
        return SecondBrainResult(
            status="error",
            model=model,
            review_mode=review_mode,
            error=str(exc),
        )
