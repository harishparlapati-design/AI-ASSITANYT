"""Harry's internal specialist-team coordinator.

Roles are coordinated inside Harry, not separate external AI services. They
share one request context and Harry's configured model. Deterministic policy,
capability checks and administrator approvals remain authoritative.
"""
from __future__ import annotations

from . import agents

_ROLE_DETAILS = {
    "coordinator": ("Harry Coordinator", "Own the request, shared context, work sequence and final response."),
    "architect": ("Architecture Specialist", "Design the smallest change that fits existing modules and interfaces."),
    "research": ("Research Specialist", "Find evidence and mark unknowns rather than guessing."),
    "implementer": ("Implementation Specialist", "Map assigned work to enabled capabilities and tools."),
    "verifier": ("Verification Specialist", "Check acceptance criteria, outputs and test evidence."),
    "security": ("Safety and Security Specialist", "Check permissions, data boundaries, destructive effects and policy."),
    "communication": ("Communication Specialist", "Respect explicit language and detail preferences in the final response."),
}


def compose_team(goal, intent="task", domain=None):
    """Build an inspectable, deterministic team without external services."""
    goal = str(goal or "").strip()
    try:
        lead = agents.AGENTS.get(str(domain or "")) or agents.select_agent(goal)
    except Exception:
        lead = agents.GENERAL
    members = [
        {"key": "coordinator", "name": _ROLE_DETAILS["coordinator"][0],
         "responsibility": _ROLE_DETAILS["coordinator"][1]},
        {"key": lead.key, "name": lead.name, "responsibility": lead.description},
    ]
    lower = goal.lower()
    if any(word in lower for word in ("research", "search", "latest", "source", "cite", "compare")):
        members.append({"key": "research", "name": _ROLE_DETAILS["research"][0],
                        "responsibility": _ROLE_DETAILS["research"][1]})
    if intent in ("task", "development") and lead.key in ("coding", "computer", "files"):
        members.append({"key": "architect", "name": _ROLE_DETAILS["architect"][0],
                        "responsibility": _ROLE_DETAILS["architect"][1]})
    if intent in ("task", "development"):
        for key in ("implementer", "verifier", "security"):
            members.append({"key": key, "name": _ROLE_DETAILS[key][0],
                            "responsibility": _ROLE_DETAILS[key][1]})
    members.append({"key": "communication", "name": _ROLE_DETAILS["communication"][0],
                    "responsibility": _ROLE_DETAILS["communication"][1]})
    unique, seen = [], set()
    for member in members:
        if member["key"] not in seen:
            seen.add(member["key"])
            unique.append(member)
    return {
        "leader": "coordinator", "lead_specialist": lead.key,
        "lead_name": lead.name, "members": unique,
        "execution_mode": "single_configured_model_with_internal_roles",
        "shared_context": True, "final_authority": "harry_coordinator",
        "approval_required_for_sensitive_actions": True,
        "external_ai_dependencies": [],
    }


def planning_guidance(team):
    """Compact team charter injected into Harry's normal local planning call."""
    members = (team or {}).get("members") or []
    roles = "\n".join(
        f"- {item.get('name')}: {item.get('responsibility')}"
        for item in members if isinstance(item, dict)
    )
    return (
        "INTERNAL HARRY TEAM CHARTER (roles are coordinated by Harry, not "
        "external services or separate authorities):\n" + roles + "\n"
        "Handoff: coordinator frames the goal; lead specialist proposes work; "
        "implementer maps it to enabled tools; verifier defines observable "
        "checks; security flags approvals and unsafe effects; coordinator owns "
        "the result. Share the same request context. Never claim separate model "
        "or process execution. Never bypass capability status, permissions or "
        "administrator approval."
    )


def public_summary(team):
    """Small JSON-safe summary for routing and diagnostics."""
    team = team or {}
    return {
        "leader": team.get("leader", "coordinator"),
        "lead_specialist": team.get("lead_specialist", "general"),
        "members": [m.get("key") for m in team.get("members", [])
                    if isinstance(m, dict) and m.get("key")],
        "execution_mode": team.get("execution_mode",
                                   "single_configured_model_with_internal_roles"),
        "external_ai_dependencies": [],
    }
