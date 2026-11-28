from __future__ import annotations

import hmac
from html import escape
import os
from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI, Header, HTTPException, Request, Response
from threading import BoundedSemaphore
from datetime import datetime, timezone
from pydantic import BaseModel, Field
from fastapi.responses import HTMLResponse, FileResponse

from src.core.health_aggregator import aggregate, load_registry
from src.core.orchestration_gate import OrchestrationGate
from src.core.policy_engine import PolicyEngine
from src.core.resource_allocator import ResourceAllocator
from src.core.revenue_ledger import RevenueLedger
from src.core.command_router import route_command
from src.integrations.hermes_agent import delegate_to_hermes
from src.integrations.revenue_recovery import load_recovery_snapshot
from src.integrations.second_brain import call_second_brain
from src.integrations.revenue_feed import load_revenue_feed
from src.integrations.portfolio_readiness import load_live_readiness
from src.core.conversation import converse, proxy_conversation
from src.core.owner_session import COOKIE, SESSION_SECONDS, authenticated, issue_session, owner_key, rate_limit, require_owner, require_same_origin

ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = ROOT / "contracts" / "portfolio-registry.json"
POLICY_PATH = ROOT / "config" / "autonomy-policy.json"
ORCHESTRATION_PATH = ROOT / "config" / "orchestration-policy.json"
ALLOCATION_PATH = ROOT / "config" / "resource-allocation.json"
DASHBOARD_PATH = ROOT / "web" / "dashboard.html"
RECOVERY_PATH = ROOT / "data" / "revenue-recovery.json"

app = FastAPI(title="JARVIS Control Plane", version="0.3.0")
CONVERSATION_SLOTS = BoundedSemaphore(2)


def build_state() -> dict[str, Any]:
    registry = load_registry(REGISTRY_PATH)
    health = aggregate(registry)
    allocator = ResourceAllocator.from_file(ALLOCATION_PATH)
    ledger = RevenueLedger()
    recovery = load_recovery_snapshot(RECOVERY_PATH)
    return {
        "service": "jarvis-control-plane",
        "mode": "read_only",
        "schema_version": "1.2",
        "portfolio": health,
        "allocation": allocator.config["baseline_percent"],
        "verified_revenue": {**ledger.summary(), "observed_at": None,
                             **{k: v for k, v in load_revenue_feed().items() if v is not None},
                             "note": "Content Pack webhook receipts net of recorded refunds; other lanes are not connected."},
        "revenue_recovery": recovery,
        "guardrails": {
            "revenue_truth": "verified_only",
            "recovery_value_is_not_revenue": True,
            "domain_systems_authoritative": True,
            "writes_enabled": False,
            "second_brain_advisory_only": True,
            "action_control_plane": "implemented_not_wired_to_live_connectors",
            "tool_policy_default": "fail_closed",
            "approval_checkpoint_backend": "local_adapter_only_shared_backend_required_for_serverless_writes",
            "orchestration_gate": "implemented_bounded_pilot",
            "protocol_boundary": "mcp_tools_data_a2a_agents_contract_only",
        },
    }


@app.get("/health")
def health() -> dict[str, Any]:
    state = build_state()
    return {"status": "ok", "service": state["service"], "mode": state["mode"], "project_count": state["portfolio"]["project_count"], "recovery_signal_status": state["revenue_recovery"]["status"]}


@app.get("/api/control-plane")
def control_plane() -> dict[str, Any]:
    return build_state()


@app.get("/api/readiness")
def live_readiness(response: Response) -> dict[str, Any]:
    """Fresh public service/publishing evidence, distinct from dated registry state."""
    response.headers["Cache-Control"] = "no-store"
    return load_live_readiness()


@app.get("/api/projects")
def projects() -> dict[str, Any]:
    state = build_state()
    return {"projects": state["portfolio"]["projects"], "counts": state["portfolio"]["counts"], "action_queue": state["portfolio"]["action_queue"], "needs_user": state["portfolio"]["needs_user"]}


@app.get("/api/projects/{project_id}")
def project(project_id: str) -> dict[str, Any]:
    for item in build_state()["portfolio"]["projects"]:
        if item["id"] == project_id:
            return item
    raise HTTPException(status_code=404, detail="Project not found")


@app.get("/api/revenue")
def revenue(request: Request, response: Response) -> dict[str, Any]:
    require_owner(request)
    response.headers['Cache-Control']='no-store'
    return load_revenue_feed()


@app.get("/api/recovery")
def recovery() -> dict[str, Any]:
    return build_state()["revenue_recovery"]


@app.get("/api/allocation")
def allocation() -> dict[str, Any]:
    allocator = ResourceAllocator.from_file(ALLOCATION_PATH)
    return {"baseline": allocator.config["baseline_percent"], "bounds": allocator.config["bounds_percent"], "rules": allocator.config["rules"]}


@app.get("/api/policy/{project_id}/{action}")
def policy(project_id: str, action: str, authority_tier: str = "UNKNOWN") -> dict[str, Any]:
    engine = PolicyEngine.from_file(POLICY_PATH)
    return engine.decide(action, project_id=project_id, context={"authority_tier": authority_tier})


class VoiceCommandRequest(BaseModel):
    transcript: str = Field(min_length=1, max_length=4000)


class ConversationTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=2000)


class ConversationRequest(VoiceCommandRequest):
    history: list[ConversationTurn] = Field(default_factory=list, max_length=12)


class LoginRequest(BaseModel):
    key: str = Field(min_length=1, max_length=256)


@app.get("/api/voice/config")
def voice_config(request: Request):
    enabled = os.getenv("HERMES_ENABLED", "").lower() in {"true", "1", "yes", "on"}
    return {"version": "voice-1", "authenticated": authenticated(request),
            "owner_login_configured": bool(owner_key()),
            "hermes_configured": bool(os.getenv("JARVIS_CONVERSATION_PROXY_URL")) or (enabled and bool(os.getenv("HERMES_API_URL")) and bool(os.getenv("HERMES_API_KEY"))),
            "device_actions_connected": False}


@app.post("/api/owner/login")
def owner_login(body: LoginRequest, request: Request, response: Response):
    require_same_origin(request)
    rate_limit("login", limit=10)
    key = owner_key()
    if not key:
        raise HTTPException(503, "Owner sign-in is not configured")
    if not hmac.compare_digest(body.key.encode(), key.encode()):
        raise HTTPException(401, "Incorrect owner access code")
    response.set_cookie(COOKIE, issue_session(), max_age=SESSION_SECONDS,
                        secure=True, httponly=True, samesite="strict", path="/")
    response.headers["Cache-Control"] = "no-store"
    return {"authenticated": True}


@app.post("/api/owner/logout")
def owner_logout(request: Request, response: Response):
    require_same_origin(request)
    response.delete_cookie(COOKIE, path="/")
    return {"authenticated": False}


@app.post("/api/conversation")
def conversation(body: ConversationRequest, request: Request):
    require_owner(request)
    rate_limit("conversation")
    if not CONVERSATION_SLOTS.acquire(blocking=False):
        raise HTTPException(429, "Jarvis is handling another request. Please retry shortly.")
    try:
        if os.getenv("JARVIS_CONVERSATION_PROXY_URL"):
            try:
                return proxy_conversation(body.transcript, [t.model_dump() for t in body.history])
            except Exception:
                raise HTTPException(502, "The Hermes conversation channel is unavailable. Please retry shortly.") from None
        return converse(body.transcript, build_state(), [t.model_dump() for t in body.history],
                        OrchestrationGate.from_file(ORCHESTRATION_PATH))
    finally:
        CONVERSATION_SLOTS.release()


@app.post("/api/command")
def command(request: VoiceCommandRequest) -> dict[str, Any]:
    state = build_state()
    return route_command(request.transcript, state).to_dict()


class SecondBrainRequest(BaseModel):
    task: str = Field(min_length=3, max_length=12000)
    decision_criteria: str = Field(default="", max_length=4000)
    evidence: str = Field(default="", max_length=16000)
    review_mode: Literal["parallel", "adversarial"] = "parallel"


@app.post("/api/second-brain")
def second_brain(request: SecondBrainRequest, http_request: Request) -> dict[str, Any]:
    require_owner(http_request)
    rate_limit("second-brain", limit=5)
    result = call_second_brain(task=request.task, decision_criteria=request.decision_criteria, evidence=request.evidence, review_mode=request.review_mode)
    if result.status == "not_configured":
        raise HTTPException(status_code=503, detail=result.error)
    if result.status == "error":
        raise HTTPException(status_code=502, detail=result.error)
    return result.to_dict()


def _require_hermes_probe_auth(authorization: str | None) -> None:
    key = os.getenv("HERMES_API_KEY", "").strip()
    if not key:
        raise HTTPException(status_code=503, detail="HERMES_API_KEY is not configured")
    expected = f"Bearer {key}"
    if not authorization or not hmac.compare_digest(authorization, expected):
        raise HTTPException(status_code=401, detail="Unauthorized")


@app.post("/api/hermes/probe")
def hermes_probe(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    """Authenticated fixed-purpose probe for the JARVIS -> Hermes production path."""
    _require_hermes_probe_auth(authorization)
    return _run_hermes_probe()


@app.post("/api/owner/hermes/probe")
def owner_hermes_probe(request: Request) -> dict[str, Any]:
    """Let the signed-in owner test the worker without exposing its service key."""
    require_owner(request)
    rate_limit("hermes-probe", limit=3)
    return _run_hermes_probe()


def _run_hermes_probe() -> dict[str, Any]:
    gate = OrchestrationGate.from_file(ORCHESTRATION_PATH)
    task = "Reply with exactly: JARVIS_HERMES_E2E_OK"
    context = {
        "task_id": "jarvis-hermes-e2e-probe",
        "trace_id": "jarvis-hermes-e2e-probe",
        "project_id": "jarvis",
        "objective": task,
        "constraints": ["dry-run only", "no external writes", "return only the requested probe string"],
        "authority_context": {"tier": "GREEN", "mode": "dry_run"},
        "evidence_refs": ["runtime:jarvis-hermes-production-probe"],
    }
    result = delegate_to_hermes(gate=gate, task=task, context=context, role="specialist")
    if result.status in {"disabled", "not_configured"}:
        raise HTTPException(status_code=503, detail=result.error)
    if result.status == "blocked":
        raise HTTPException(status_code=403, detail=result.error)
    if result.status == "error":
        raise HTTPException(status_code=502, detail="Hermes worker is unavailable; retry shortly")
    if (result.response or "").strip() != "JARVIS_HERMES_E2E_OK":
        raise HTTPException(status_code=502, detail="Hermes responded, but the fixed-purpose probe was not verified")
    return {"status": "ok", "worker_verified": True,
            "observed_at": datetime.now(timezone.utc).isoformat(), "external_writes": False}


@app.get("/api/etsy/callback", response_class=HTMLResponse)
def etsy_callback(code: str | None = None, state: str | None = None, error: str | None = None) -> str:
    if error:
        return f"<h1>Etsy authorization failed</h1><p>{escape(error)}</p>"
    if not code:
        return "<h1>Etsy OAuth callback is ready</h1><p>This endpoint is configured for Etsy authorization.</p>"
    return "<h1>Etsy authorization received</h1><p>The authorization callback reached JARVIS successfully. Return to Claude to finish the connection.</p>"


@app.get("/privacy-policy", response_class=HTMLResponse)
def privacy_policy() -> str:
    return """
    <!doctype html><html lang="en"><head><meta charset="utf-8"/><meta name="viewport" content="width=device-width, initial-scale=1"/><title>Privacy Policy | The Boyds Business Group</title><style>body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;max-width:780px;margin:48px auto;padding:0 20px;line-height:1.65;color:#111}h1,h2{line-height:1.2}small{color:#555}</style></head><body>
    <h1>Privacy Policy</h1><p><small>Last updated: September 11, 2026</small></p>
    <p>The Boyds Business Group operates internal software and automation tools used to manage business content, reporting, and connected services.</p>
    <h2>Information we access</h2><p>When a connected platform authorizes access, our applications may access account information, content, boards, Pins, publishing status, and related analytics that the account owner permits through that platform's API.</p>
    <h2>How we use information</h2><p>We use authorized information only to create, schedule, publish, organize, and report on content for accounts owned or managed by The Boyds Business Group, and to operate related internal business workflows.</p>
    <h2>Sharing and sale of data</h2><p>We do not sell personal information or platform data. We do not share platform data with third parties except service providers required to operate our applications, or when required by law.</p>
    <h2>Data retention and security</h2><p>We retain only the information reasonably necessary to operate the authorized service and use reasonable safeguards to protect credentials and connected-account data.</p>
    <h2>Your choices</h2><p>Access can be revoked through the connected platform at any time. Revocation stops future API access subject to the platform's own processing and retention rules.</p>
    <h2>Contact</h2><p>Questions about this policy may be sent to the business contact associated with The Boyds Business Group.</p></body></html>
    """


@app.get("/", response_class=HTMLResponse)
def dashboard() -> str:
    return DASHBOARD_PATH.read_text(encoding="utf-8")


@app.get("/voice.js")
def voice_script():
    return FileResponse(ROOT / "web" / "voice.js", media_type="application/javascript",
                        headers={"Cache-Control": "no-cache"})


@app.get("/readiness.js")
def readiness_script():
    return FileResponse(ROOT / "web" / "readiness.js", media_type="application/javascript",
                        headers={"Cache-Control": "no-cache"})
