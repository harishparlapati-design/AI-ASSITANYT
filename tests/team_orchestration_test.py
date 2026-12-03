"""Offline tests for Harry's internal specialist-team orchestration."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from harry_core import team


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def run():
    coding = team.compose_team("debug this Python API and add tests", "task")
    check(coding["leader"] == "coordinator", "Harry must remain team leader")
    check(coding["lead_specialist"] == "coding", "coding specialist should lead")
    keys = [member["key"] for member in coding["members"]]
    check(len(keys) == len(set(keys)), "team roles must be unique")
    check({"coordinator", "coding", "architect", "implementer", "verifier",
           "security", "communication"}.issubset(set(keys)),
          "engineering work needs architecture, implementation and review roles")
    check(coding["shared_context"] is True, "roles must share request context")
    check(coding["final_authority"] == "harry_coordinator",
          "only Harry owns the final decision")
    check(coding["external_ai_dependencies"] == [],
          "team must not require external AI services")
    check(coding["execution_mode"] == "single_configured_model_with_internal_roles",
          "team must use Harry's configured model with internal roles")
    research = team.compose_team("research latest sources and cite them", "question")
    research_keys = [member["key"] for member in research["members"]]
    check("research" in research_keys, "research role should join research requests")
    check("verifier" not in research_keys,
          "read-only questions should not receive a task execution team")
    general = team.compose_team("hello", "conversation", "general")
    check(general["lead_specialist"] == "general", "general chat should use general role")
    check("security" not in [m["key"] for m in general["members"]],
          "conversation should not activate task security workflow")
    charter = team.planning_guidance(coding)
    check("capability status" in charter and "administrator approval" in charter,
          "team charter must preserve capability and approval gates")
    summary = team.public_summary(coding)
    check(summary["external_ai_dependencies"] == [],
          "summary must report no external AI dependencies")
    check(summary["leader"] == "coordinator", "summary must preserve coordinator")
    print("Internal team orchestration: all checks passed")


if __name__ == "__main__":
    run()
