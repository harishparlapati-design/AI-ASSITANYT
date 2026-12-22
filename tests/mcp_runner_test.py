"""Tests for the allowlisted local MCP diagnostics runner."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch, Mock

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from harry_core import mcp_server


class SafeCheckRunnerTests(unittest.TestCase):
    def test_unknown_or_arbitrary_commands_are_rejected(self):
        for name in ("", "dir", "powershell -Command whoami", "python -c pass"):
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    mcp_server.run_harry_check(name)

    @patch.object(mcp_server.subprocess, "run")
    def test_runs_only_fixed_command_without_shell(self, run):
        run.return_value = Mock(returncode=0, stdout="all good", stderr="")
        result = mcp_server.run_harry_check("imports")
        self.assertTrue(result["ok"])
        self.assertEqual(result["stdout"], "all good")
        self.assertEqual(run.call_args.args[0], mcp_server.SAFE_CHECKS["imports"])
        self.assertFalse(run.call_args.kwargs["shell"])
        self.assertEqual(run.call_args.kwargs["cwd"], str(mcp_server.ROOT))

    @patch.object(mcp_server.subprocess, "run")
    def test_timeout_is_bounded_and_reported(self, run):
        import subprocess
        run.side_effect = subprocess.TimeoutExpired("cmd", 1)
        result = mcp_server.run_harry_check("compile", timeout_seconds=99999)
        self.assertFalse(result["ok"])
        self.assertTrue(result["timed_out"])
        self.assertEqual(run.call_args.kwargs["timeout"], mcp_server.MAX_CHECK_TIMEOUT)

    @patch.object(mcp_server.subprocess, "run")
    def test_output_is_bounded(self, run):
        run.return_value = Mock(returncode=1, stdout="x" * 25000, stderr="")
        result = mcp_server.run_harry_check("dashboard")
        self.assertEqual(len(result["stdout"]), mcp_server.MAX_CHECK_OUTPUT)
        self.assertTrue(result["output_truncated"])


if __name__ == "__main__":
    unittest.main()