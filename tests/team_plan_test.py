"""Tests for persisted team plans, safe role assignment and progress events."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from harry_core.task_engine import Task, normalise_plan_steps
from harry_core.team import compose_team


def check(value, message):
    if not value:
        raise AssertionError(message)


def run():
    team = compose_team("implement a Python feature with tests", "task", "coding")
    allowed = {member["key"] for member in team["members"]}
    proposed = [
        {"description": "Design the change", "owner_role": "architect",
         "verification": "Interfaces are identified", "args": {}},
        {"description": "Write code", "owner_role": "implementer",
         "verification": "Module imports", "tool": "write_file", "args": {"path": "x.py"}},
        {"description": "Run tests", "owner_role": "not-a-real-role",
         "verification": "All tests pass", "args": []},
        {"description": "Skip invalid item", "owner_role": "security"},
        {"tool": "write_file"},
    ]
    steps = normalise_plan_steps(proposed, team)
    check(len(steps) == 4, "described steps should be retained; entries without descriptions should be dropped")
    check(steps[0]["owner_role"] == "architect", "valid role assignment should survive")
    check(steps[1]["owner_role"] == "implementer", "implementation role should survive")
    check(steps[2]["owner_role"] == team["lead_specialist"],
          "unknown role must safely fall back to lead specialist")
    check(steps[3]["owner_role"] == "security",
          "valid security review role should remain assigned")
    check(all(step["owner_role"] in allowed for step in steps),
          "every plan role must exist in the selected team")
    check(steps[1]["args"] == {"path": "x.py"}, "valid tool args should be retained")
    check(steps[2]["args"] == {}, "non-object tool args must be discarded")
    check(steps[0]["status"] == "pending", "new steps must start pending")
    check(steps[0]["verification"], "verification criteria should be retained")

    task = Task("implement a feature", team=team)
    restored = Task.from_dict(task.to_dict())
    check(restored.team == team, "team roster must survive task persistence round-trip")
    check(restored.to_dict()["team"]["leader"] == "coordinator",
          "Harry remains the persisted team leader")

    legacy = Task.from_dict({"id": "legacy", "title": "old task"})
    check(legacy.team == {}, "legacy task files must load without a team")
    print("Team task planning and persistence: all checks passed")


if __name__ == "__main__":
    run()
