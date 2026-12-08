"""Regression tests for plugin self-development approval recovery."""
import os
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from harry_core import selfdev


class PluginApprovalRecoveryTests(unittest.TestCase):
    def _record(self, approval="ap_old"):
        return {"id": "up_test", "name": "safe_tool",
                "status": "awaiting_approval", "approval": approval,
                "history": ["detect", "analyze", "plan"]}

    def test_live_pending_approval_is_reused(self):
        class Store:
            def approval_state(self, approval, action):
                self.assertions = (approval, action)
                return "pending"

            def request_approval(self, *args, **kwargs):
                raise AssertionError("must not create a duplicate pending approval")

        store = Store()
        with patch("harry_core.admin.get_admin_store", return_value=store), \
             patch.object(selfdev, "_find", return_value=self._record()):
            result = selfdev.request_approval("up_test", requested_by="owner")
        self.assertTrue(result["ok"])
        self.assertTrue(result["already_exists"])
        self.assertEqual(result["status"], "pending")

    def test_denied_expired_used_or_missing_approval_is_renewed(self):
        for state in ("denied", "expired", "used", "missing", "action_mismatch"):
            with self.subTest(state=state):
                class Store:
                    def approval_state(self, approval, action):
                        return state

                    def request_approval(self, action, payload, **kwargs):
                        return {"ok": True, "id": "ap_new", "status": "pending"}

                record = self._record()
                updated = {}

                def update(upgrade_id, **fields):
                    updated.update(fields)
                    return fields

                with patch("harry_core.admin.get_admin_store", return_value=Store()), \
                     patch.object(selfdev, "_find", return_value=record), \
                     patch.object(selfdev, "_update", side_effect=update):
                    result = selfdev.request_approval("up_test", requested_by="owner")

                self.assertTrue(result["ok"])
                self.assertTrue(result["renewed"])
                self.assertEqual(updated["approval"], "ap_new")
                self.assertIn("approval_renewed", updated["history"])

    def test_first_approval_is_recorded_as_requested(self):
        class Store:
            def approval_state(self, approval, action):
                return "missing"

            def request_approval(self, action, payload, **kwargs):
                return {"ok": True, "id": "ap_first", "status": "pending"}

        record = self._record(approval=None)
        updated = {}

        def update(upgrade_id, **fields):
            updated.update(fields)
            return fields

        with patch("harry_core.admin.get_admin_store", return_value=Store()), \
             patch.object(selfdev, "_find", return_value=record), \
             patch.object(selfdev, "_update", side_effect=update):
            result = selfdev.request_approval("up_test", requested_by="owner")

        self.assertTrue(result["ok"])
        self.assertFalse(result["renewed"])
        self.assertIn("approval_requested", updated["history"])


if __name__ == "__main__":
    unittest.main()
