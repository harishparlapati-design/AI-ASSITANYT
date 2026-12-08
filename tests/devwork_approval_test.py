"""Regression tests for self-development approval recovery."""
import os
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from harry_core import admin, devwork


class ApprovalStateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="harry-approval-test-")
        self.store = admin.AdminStore(os.path.join(self.temp.name, "admin.db"))

    def tearDown(self):
        self.temp.cleanup()

    def test_context_managed_connections_close_the_database_handle(self):
        connection = self.store._connect()
        with connection as db:
            self.assertEqual(db.execute("SELECT 1").fetchone()[0], 1)
        with self.assertRaises(self.store._sqlite.ProgrammingError):
            connection.execute("SELECT 1")

    def test_missing_pending_approved_denied_expired_and_used_states(self):
        self.assertEqual(self.store.approval_state(None, devwork.ACTION), "missing")
        pending = self.store.request_approval(devwork.ACTION, {"run_id": "dev_a"})
        self.assertEqual(self.store.approval_state(pending["id"], devwork.ACTION), "pending")
        self.assertEqual(self.store.approval_state(pending["id"], "other"), "action_mismatch")

        approved = self.store.request_approval(devwork.ACTION, {"run_id": "dev_b"})
        self.store.decide_approval(approved["id"], True, decided_by="admin")
        self.assertEqual(self.store.approval_state(approved["id"], devwork.ACTION), "approved")
        self.store.consume_approval(approved["id"], actor="admin")
        self.assertEqual(self.store.approval_state(approved["id"], devwork.ACTION), "used")
        self.assertFalse(self.store.approved(approved["id"], devwork.ACTION))

        denied = self.store.request_approval(devwork.ACTION, {"run_id": "dev_c"})
        self.store.decide_approval(denied["id"], False, decided_by="admin")
        self.assertEqual(self.store.approval_state(denied["id"], devwork.ACTION), "denied")

        expired = self.store.request_approval(devwork.ACTION, {"run_id": "dev_d"})
        db = self.store._connect()
        try:
            db.execute("UPDATE approvals SET expires=? WHERE id=?",
                       (time.time() - 1, expired["id"]))
            db.commit()
        finally:
            db.close()
        self.assertEqual(self.store.approval_state(expired["id"], devwork.ACTION), "expired")

    def test_request_approval_renews_denied_or_expired_approval(self):
        class FakeStore:
            def __init__(self):
                self.states = ["denied"]
                self.created = 0

            def approval_state(self, approval_id, action):
                return self.states[-1]

            def request_approval(self, *args, **kwargs):
                self.created += 1
                self.states.append("pending")
                return {"ok": True, "id": "ap_replacement", "status": "pending"}

        store = FakeStore()
        record = {"id": "dev_test", "request": "Add a feature",
                  "status": devwork.AWAITING_APPROVAL, "approval": "ap_old"}
        updated = dict(record)

        def update(_run_id, **fields):
            updated.update(fields)
            return updated

        with patch("harry_core.admin.get_admin_store", return_value=store), \
             patch.object(devwork, "_find", return_value=record), \
             patch.object(devwork, "_update", side_effect=update), \
             patch.object(devwork, "_log_event"):
            result = devwork.request_approval("dev_test", requested_by="admin")

        self.assertTrue(result["ok"])
        self.assertTrue(result["renewed"])
        self.assertEqual(result["approval"], "ap_replacement")
        self.assertEqual(updated["approval"], "ap_replacement")
        self.assertEqual(updated["status"], devwork.AWAITING_APPROVAL)
        self.assertEqual(store.created, 1)

    def test_live_pending_approval_is_reused_not_duplicated(self):
        class FakeStore:
            def approval_state(self, approval_id, action):
                return "pending"

            def request_approval(self, *args, **kwargs):
                raise AssertionError("must not create a duplicate pending approval")

        record = {"id": "dev_test", "request": "Add a feature",
                  "status": devwork.AWAITING_APPROVAL, "approval": "ap_pending"}
        with patch("harry_core.admin.get_admin_store", return_value=FakeStore()), \
             patch.object(devwork, "_find", return_value=record):
            result = devwork.request_approval("dev_test", requested_by="admin")
        self.assertTrue(result["ok"])
        self.assertTrue(result["already_exists"])
        self.assertEqual(result["approval_status"], "pending")


    def test_existing_approval_reconciles_proposed_run_after_partial_write(self):
        class FakeStore:
            def approval_state(self, approval_id, action):
                return "pending"

            def request_approval(self, *args, **kwargs):
                raise AssertionError("an existing pending approval must be reused")

        record = {"id": "dev_recovery", "request": "Add a feature",
                  "status": devwork.PROPOSED, "approval": "ap_existing"}
        updated = dict(record)

        def update(_run_id, **fields):
            updated.update(fields)
            return updated

        with patch("harry_core.admin.get_admin_store", return_value=FakeStore()), \
             patch.object(devwork, "_find", return_value=record), \
             patch.object(devwork, "_update", side_effect=update), \
             patch.object(devwork, "_log_event"):
            result = devwork.request_approval("dev_recovery", requested_by="admin")

        self.assertTrue(result["ok"])
        self.assertTrue(result["already_exists"])
        self.assertEqual(result["approval_status"], "pending")
        self.assertEqual(updated["status"], devwork.AWAITING_APPROVAL)
        self.assertEqual(result["run"]["status"], devwork.AWAITING_APPROVAL)

if __name__ == "__main__":
    unittest.main()
