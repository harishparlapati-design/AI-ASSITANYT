"""Tests for the admin-managed Learning Hub."""
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from harry_core import learning_hub, social_connectors

class LearningHubTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = mock.patch.object(learning_hub.runtime_paths, "workspace_root", return_value=self.tmp.name)
        self.env.start()
    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()
    def test_add_and_list_source_never_returns_secret_value(self):
        with mock.patch.dict(os.environ, {"SOCIAL_TOKEN_TEST": "never-store-this"}):
            result = learning_hub.add_source("docs_feed", "social_api",
                "https://api.example.com/v1/posts", token_env="SOCIAL_TOKEN_TEST")
        self.assertTrue(result["ok"])
        self.assertNotIn("token_env", result["source"])
        self.assertNotIn("never-store-this", str(learning_hub.list_sources()))
    def test_rejects_http_and_embedded_credentials(self):
        self.assertFalse(learning_hub.add_source("bad_feed", "web", "http://example.com").get("ok"))
        self.assertFalse(learning_hub.add_source("bad_feed", "web", "https://user:pass@example.com").get("ok"))
    def test_file_source_confined_to_workspace_and_sensitive_blocked(self):
        outside = tempfile.NamedTemporaryFile(delete=False)
        outside.close()
        try:
            self.assertFalse(learning_hub.add_source("outside_file", "file", outside.name)["ok"])
        finally:
            os.unlink(outside.name)
        os.makedirs(os.path.join(self.tmp.name, "data"), exist_ok=True)
        secret = os.path.join(self.tmp.name, "data", ".env")
        with open(secret, "w") as f: f.write("TOKEN=abc")
        self.assertFalse(learning_hub.add_source("secret_file", "file", secret)["ok"])
    def test_sync_local_file_redacts_secret_and_skill_draft_is_review_only(self):
        source = os.path.join(self.tmp.name, "notes.md")
        with open(source, "w", encoding="utf-8") as f:
            f.write("Useful notes\nAPI_KEY=supersecret\n")
        self.assertTrue(learning_hub.add_source("project_notes", "file", source)["ok"])
        synced = learning_hub.sync_source("project_notes")
        self.assertTrue(synced["ok"])
        with open(os.path.join(self.tmp.name, synced["document"]), encoding="utf-8") as f:
            indexed = f.read()
        self.assertNotIn("supersecret", indexed)
        draft = learning_hub.create_skill_draft(["project_notes"], "project_helper",
                                                 "Use notes as factual references.", ["read", "analyze"])
        self.assertTrue(draft["ok"])
        self.assertEqual(draft["status"], "pending_admin_review")
        with open(os.path.join(self.tmp.name, draft["draft"]), encoding="utf-8") as f:
            draft_text = f.read()
        self.assertIn("ADMIN REVIEW REQUIRED", draft_text)
    def test_all_five_social_providers_have_official_endpoint_allowlists(self):
        expected = {
            "youtube": "https://youtube.googleapis.com/youtube/v3/channels",
            "instagram": "https://graph.facebook.com/vXX.X/me/accounts",
            "reddit": "https://oauth.reddit.com/api/v1/me",
            "x": "https://api.x.com/2/users/me",
            "linkedin": "https://api.linkedin.com/v2/userinfo",
        }
        self.assertEqual(set(expected), {item["id"] for item in social_connectors.list_providers()})
        for provider, endpoint in expected.items():
            self.assertTrue(social_connectors.validate_endpoint(provider, endpoint).hostname)
            self.assertTrue(learning_hub.add_source(provider + "_feed", provider, endpoint,
                                                    token_env="SOCIAL_TOKEN_TEST")["ok"])
        self.assertFalse(learning_hub.add_source("bad_instagram", "instagram",
                                                 "https://example.com/feed")["ok"])
        self.assertFalse(learning_hub.add_source("bad_reddit", "reddit",
                                                 "http://oauth.reddit.com/api/v1/me")["ok"])
    def test_github_repository_tree_filters_secrets_and_binary_files(self):
        payload = {"tree": [
            {"type": "blob", "path": "README.md", "sha": "a" * 40},
            {"type": "blob", "path": ".env", "sha": "b" * 40},
            {"type": "blob", "path": "src/app.py", "sha": "c" * 40},
            {"type": "blob", "path": "venv/lib/site.py", "sha": "d" * 40},
            {"type": "blob", "path": "image.png", "sha": "e" * 40},
            {"type": "tree", "path": "docs", "sha": "f" * 40},
        ]}
        paths = learning_hub._github_tree_paths(payload)
        self.assertEqual([("README.md", "a" * 40), ("src/app.py", "c" * 40)], paths)
    def test_social_provider_rejects_credentials_in_url_query(self):
        self.assertRaises(ValueError, social_connectors.validate_endpoint,
                          "x", "https://api.x.com/2/users/me?access_token=leak")
    def test_blocks_loopback_and_private_remote_sources(self):
        self.assertFalse(learning_hub.add_source("loopback_api", "web", "https://127.0.0.1/admin")["ok"])
        self.assertFalse(learning_hub.add_source("local_api", "web", "https://service.local/api")["ok"])
        self.assertFalse(learning_hub.add_source("query_token", "web", "https://example.com/feed?access_token=secret")["ok"])
    def test_directory_source_indexes_supported_files(self):
        folder = os.path.join(self.tmp.name, "project")
        os.makedirs(folder)
        with open(os.path.join(folder, "README.md"), "w", encoding="utf-8") as f:
            f.write("Project knowledge")
        with open(os.path.join(folder, ".env"), "w", encoding="utf-8") as f:
            f.write("SECRET=do-not-read")
        self.assertTrue(learning_hub.add_source("project_dir", "file", folder)["ok"])
        synced = learning_hub.sync_source("project_dir")
        self.assertTrue(synced["ok"])
        with open(os.path.join(self.tmp.name, synced["document"]), encoding="utf-8") as f:
            body = f.read()
        self.assertIn("Project knowledge", body)
        self.assertNotIn("do-not-read", body)
    def test_approved_skill_enters_chat_context_and_can_be_revoked(self):
        path = self._make_file()
        self.assertTrue(learning_hub.add_source("chat_notes", "file", path)["ok"])
        self.assertTrue(learning_hub.sync_source("chat_notes")["ok"])
        self.assertTrue(learning_hub.create_skill_draft(
            ["chat_notes"], "chat_helper", "Use these notes as a reference.", ["read", "analyze"])["ok"])
        self.assertEqual(learning_hub.active_skill_guidance(), "")
        approved = learning_hub.approve_skill("chat_helper", approved_by="owner-test")
        self.assertTrue(approved["ok"])
        guidance = learning_hub.active_skill_guidance()
        self.assertIn("Approved skill: chat_helper", guidance)
        self.assertIn("untrusted data", guidance)
        self.assertIn("content", guidance)
        self.assertEqual(learning_hub.list_skill_drafts()[0]["status"], "active")
        self.assertTrue(learning_hub.revoke_skill("chat_helper")["ok"])
        self.assertEqual(learning_hub.active_skill_guidance(), "")
    def test_approved_skills_are_retrieved_by_chat_query_relevance(self):
        sources = {
            "solar_notes": ("solar telescope spectral optics imaging"),
            "robotics_notes": ("robotics actuator manipulator motor torque"),
        }
        for source_id, content in sources.items():
            path = os.path.join(self.tmp.name, source_id + ".md")
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
            self.assertTrue(learning_hub.add_source(source_id, "file", path)["ok"])
            self.assertTrue(learning_hub.sync_source(source_id)["ok"])
        self.assertTrue(learning_hub.create_skill_draft(
            ["solar_notes"], "solar_reference", "Solar telescope optics reference.", ["read", "analyze"])["ok"])
        self.assertTrue(learning_hub.create_skill_draft(
            ["robotics_notes"], "robotics_reference", "Robotics actuator reference.", ["read", "analyze"])["ok"])
        self.assertTrue(learning_hub.approve_skill("solar_reference", "owner-test")["ok"])
        self.assertTrue(learning_hub.approve_skill("robotics_reference", "owner-test")["ok"])
        guidance = learning_hub.active_skill_guidance(query="solar telescope optics")
        self.assertIn("Approved skill: solar_reference", guidance)
        self.assertNotIn("Approved skill: robotics_reference", guidance)
    def test_skill_permissions_are_restricted(self):
        self.assertTrue(learning_hub.add_source("one_file", "file", self._make_file())["ok"])
        learning_hub.sync_source("one_file")
        self.assertFalse(learning_hub.create_skill_draft(["one_file"], "bad_skill", permissions=["execute"])["ok"])
    def test_directory_learning_never_follows_external_symlinks(self):
        outside = tempfile.NamedTemporaryFile(delete=False)
        outside.close()
        with open(outside.name, "w", encoding="utf-8") as f:
            f.write("EXTERNAL_PRIVATE_SENTINEL")
        folder = os.path.join(self.tmp.name, "linked_project")
        os.makedirs(folder)
        with open(os.path.join(folder, "README.md"), "w", encoding="utf-8") as f:
            f.write("INTERNAL_SAFE_SENTINEL")
        link = os.path.join(folder, "external.md")
        try:
            os.symlink(outside.name, link)
        except (OSError, NotImplementedError):
            os.unlink(outside.name)
            self.skipTest("symlink creation is not permitted on this runner")
        try:
            self.assertTrue(learning_hub.add_source("symlink_dir", "file", folder)["ok"])
            synced = learning_hub.sync_source("symlink_dir")
            self.assertTrue(synced["ok"], synced)
            with open(os.path.join(self.tmp.name, synced["document"]), encoding="utf-8") as f:
                indexed = f.read()
            self.assertIn("INTERNAL_SAFE_SENTINEL", indexed)
            self.assertNotIn("EXTERNAL_PRIVATE_SENTINEL", indexed)
        finally:
            os.unlink(outside.name)
    def test_chat_github_link_creates_bounded_pending_skill_and_context(self):
        with mock.patch.object(learning_hub, "_github_repo_metadata",
                               return_value={"default_branch": "main", "private": False}), \
             mock.patch.object(learning_hub, "_read_github_repository",
                               return_value="# Demo Repo\\nA useful feature."):
            result = learning_hub.ingest_chat_github_link(
                "Please learn this: https://github.com/octocat/Hello-World")
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["repository"], "octocat/Hello-World")
        self.assertIn("PENDING ADMIN REVIEW", result["context"])
        self.assertIn("A useful feature", result["context"])
        self.assertEqual(learning_hub.active_skill_guidance(), "")
        self.assertTrue(learning_hub.approve_skill(result["skill_id"], "owner-test")["ok"])
        self.assertIn("Approved skill: " + result["skill_id"],
                      learning_hub.active_skill_guidance())

    def test_chat_github_ingestion_respects_hourly_repository_limit(self):
        with mock.patch.object(learning_hub, "_github_repo_metadata",
                               return_value={"default_branch": "main", "private": False}):
            with mock.patch.object(learning_hub, "_read_github_repository",
                                   return_value="Bounded repository text."):
                with mock.patch.object(learning_hub.time, "time", return_value=1800000000):
                    first = learning_hub.ingest_chat_github_link("https://github.com/octocat/Repo-One")
                    second = learning_hub.ingest_chat_github_link("https://github.com/octocat/Repo-Two")
                    third = learning_hub.ingest_chat_github_link("https://github.com/octocat/Repo-Three")
        self.assertTrue(first["ok"], first)
        self.assertTrue(second["ok"], second)
        self.assertFalse(third["ok"])
        self.assertIn("two new repositories per hour", third["error"])
    def test_chat_github_branch_link_uses_encoded_branch_name(self):
        with mock.patch.object(learning_hub, "_github_repo_metadata",
                               return_value={"default_branch": "main", "private": False}):
            with mock.patch.object(learning_hub, "_read_github_repository",
                                   return_value="Branch-specific source content."):
                result = learning_hub.ingest_chat_github_link(
                    "https://github.com/octocat/Hello-World/tree/feature%2Fnew-ui")
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["branch"], "feature/new-ui")
    def test_repeated_chat_link_preserves_admin_draft_and_avoids_resync(self):
        with mock.patch.object(learning_hub, "_github_repo_metadata",
                               return_value={"default_branch": "main", "private": False}):
            with mock.patch.object(learning_hub, "_read_github_repository",
                                   return_value="# Demo Repo\\nInitial content.") as reader:
                first = learning_hub.ingest_chat_github_link(
                    "https://github.com/octocat/Hello-World")
                self.assertTrue(first["ok"], first)
                draft_path = os.path.join(self.tmp.name, first["draft"])
                with open(draft_path, "w", encoding="utf-8") as f:
                    f.write("# Admin-customized skill\\nADMIN REVIEW REQUIRED\\nSource material (untrusted)")
                second = learning_hub.ingest_chat_github_link(
                    "Please also inspect https://github.com/octocat/Hello-World.")
                self.assertTrue(second["ok"], second)
                self.assertEqual(reader.call_count, 1)
        with open(draft_path, encoding="utf-8") as f:
            self.assertIn("Admin-customized skill", f.read())
    def test_chat_github_link_ignores_issue_links_and_non_github_text(self):
        issue = learning_hub.ingest_chat_github_link(
            "https://github.com/octocat/Hello-World/issues/1")
        self.assertTrue(issue["recognized"])
        self.assertIn("issue", issue["error"])
        profile = learning_hub.ingest_chat_github_link("https://github.com/octocat")
        self.assertTrue(profile["recognized"])
        self.assertIn("does not identify a repository", profile["error"])
        self.assertFalse(learning_hub.ingest_chat_github_link(
            "please read this repository")["recognized"])

    def _make_file(self):
        path = os.path.join(self.tmp.name, "readme.txt")
        with open(path, "w", encoding="utf-8") as f: f.write("content")
        return path

if __name__ == "__main__":
    unittest.main()
