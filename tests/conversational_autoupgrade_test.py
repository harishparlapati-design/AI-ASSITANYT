"""Tests for MFA-backed conversational self-upgrades."""
import os
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from harry_core import admin, autonomous_coder, devwork


class _Store:
    def __init__(self, admin=True, mfa=True):
        self.admin = admin
        self.mfa = mfa
        self.audits = []

    def is_admin(self, user_id):
        return self.admin

    def totp_required(self, user_id):
        return self.mfa

    def audit(self, *args, **kwargs):
        self.audits.append((args, kwargs))


class ConversationalUpgradeAuthorityTests(unittest.TestCase):
    def test_requires_a_live_elevated_admin_context(self):
        with patch("harry_core.admin.require_admin",
                   side_effect=admin.AdminRequired("not elevated")):
            with self.assertRaises(admin.AdminRequired):
                devwork.require_conversational_upgrade_authority("owner")

    def test_requires_matching_admin_and_enrolled_mfa(self):
        store = _Store()
        with patch("harry_core.admin.require_admin",
                   return_value={"user_id": "owner"}), \
             patch("harry_core.admin.get_admin_store", return_value=store):
            result = devwork.require_conversational_upgrade_authority("owner")
        self.assertEqual(result["user_id"], "owner")

        with patch("harry_core.admin.require_admin",
                   return_value={"user_id": "owner"}), \
             patch("harry_core.admin.get_admin_store", return_value=_Store(mfa=False)):
            with self.assertRaisesRegex(admin.AdminRequired, "MFA"):
                devwork.require_conversational_upgrade_authority("owner")

    def test_rejects_actor_mismatch_and_demoted_admin(self):
        with patch("harry_core.admin.require_admin",
                   return_value={"user_id": "owner"}), \
             patch("harry_core.admin.get_admin_store", return_value=_Store()):
            with self.assertRaisesRegex(admin.AdminRequired, "does not match"):
                devwork.require_conversational_upgrade_authority("someone-else")

        with patch("harry_core.admin.require_admin",
                   return_value={"user_id": "owner"}), \
             patch("harry_core.admin.get_admin_store", return_value=_Store(admin=False)):
            with self.assertRaisesRegex(admin.AdminRequired, "no longer"):
                devwork.require_conversational_upgrade_authority("owner")

    def test_proposed_run_cannot_skip_approval_without_owner_flag(self):
        record = {"id": "dev_test", "status": devwork.PROPOSED, "approval": None}
        with patch.object(devwork, "_find", return_value=record), \
             patch("harry_core.admin.get_admin_store", return_value=_Store()):
            result = devwork.start("dev_test", actor="owner")
        self.assertFalse(result["ok"])
        self.assertTrue(result["needs_approval"])

    def test_owner_path_still_requires_verified_mfa_and_git_worktree(self):
        record = {"id": "dev_test", "status": devwork.PROPOSED, "approval": None}
        with patch.object(devwork, "_find", return_value=record), \
             patch("harry_core.admin.get_admin_store", return_value=_Store()), \
             patch.object(devwork, "require_conversational_upgrade_authority") as auth, \
             patch.object(devwork, "repo_root", return_value=None):
            result = devwork.start("dev_test", actor="owner", owner_authorized=True)
        auth.assert_called_once_with("owner")
        self.assertFalse(result["ok"])
        self.assertIn("git checkout", result["error"])

    def test_coder_rejects_protected_security_and_upgrade_control_files(self):
        for path in (
            "harry_core/admin.py", "harry_core/adminui.py",
            "harry_core/security.py", "harry_core/config.py",
            "harry_core/devwork.py", "harry_core/autonomous_coder.py",
            "harry_core/selfdev.py", "harry_core/capabilities.py",
            "harry_core/brain.py", "harry_core/intelligence.py",
            "harry_core/events.py", "harry_core/tools.py",
            "harry_core/builtin_tools.py", "harry_core/task_engine.py",
        ):
            with self.subTest(path=path):
                with self.assertRaises(autonomous_coder.CodeGenerationError):
                    autonomous_coder._safe_relative_path(path)

    def test_coder_allows_regular_core_and_test_modules(self):
        self.assertEqual(autonomous_coder._safe_relative_path("harry_core/brain.py"),
                         "harry_core/brain.py")
        self.assertEqual(autonomous_coder._safe_relative_path("tests/new_feature_test.py"),
                         "tests/new_feature_test.py")


if __name__ == "__main__":
    unittest.main()
