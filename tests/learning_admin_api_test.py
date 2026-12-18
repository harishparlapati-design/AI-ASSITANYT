"""HTTP authorization and lifecycle tests for the Learning Hub admin API."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_tmp = tempfile.TemporaryDirectory(prefix="harry-learning-api-", ignore_cleanup_errors=True)
os.environ.update({
    "HARRY_HOSTED": "1",
    "HARRY_SESSION_SECRET": "c" * 64,
    "HARRY_ACCOUNTS_DB": os.path.join(_tmp.name, "accounts.db"),
    "HARRY_DOCUMENTS_DIR": os.path.join(_tmp.name, "documents"),
    "HARRY_MEDIA_DIR": os.path.join(_tmp.name, "media"),
    "HARRY_PLUGINS_DIR": os.path.join(_tmp.name, "plugins"),
    "HARRY_UPGRADES_DIR": os.path.join(_tmp.name, "upgrades"),
    "HARRY_CAPABILITIES_JSON": os.path.join(_tmp.name, "capabilities.json"),
    "HARRY_SELFHEAL_JSON": os.path.join(_tmp.name, "selfheal.json"),
    "HARRY_ALERTS_JSON": os.path.join(_tmp.name, "alerts.json"),
    "HARRY_HTTPS": "0",
})
PASS = FAIL = 0

def check(label, condition, detail=""):
    global PASS, FAIL
    if condition:
        PASS += 1
        print("ok   " + label)
    else:
        FAIL += 1
        print("FAIL " + label + " :: " + str(detail)[:300])

def client():
    from harry_core.ui import create_app
    app = create_app()
    app.config.update(TESTING=True)
    return app.test_client()

def csrf(c):
    with c.session_transaction() as state:
        return state.get("csrf") or ""

def login(c, email, password):
    c.get("/login")
    return c.post("/login", data={"email": email, "password": password, "csrf": csrf(c)})

def headers(c):
    token = csrf(c)
    return {"X-CSRF-Token": token, "X-Admin-CSRF": token}

if __name__ == "__main__":
    from harry_core import accounts, admin, learning_hub, runtime_paths
    original_root = runtime_paths.workspace_root
    runtime_paths.workspace_root = lambda: _tmp.name
    try:
        store = accounts.get_store()
        store.create("admin@example.com", "correct horse battery staple", "Admin")
        store.create("user@example.com", "another long password 123", "User")
        admin_client = client()
        check("admin login", login(admin_client, "admin@example.com",
                                   "correct horse battery staple").status_code == 302)
        elevated = admin_client.post("/api/admin/enter", json={
            "password": "correct horse battery staple", "code": ""}, headers=headers(admin_client))
        check("admin step-up elevation", elevated.status_code == 200, elevated.get_json())
        user_client = client()
        login(user_client, "user@example.com", "another long password 123")
        anon = client()
        check("anonymous source listing is refused",
              anon.get("/api/admin/learning/sources").status_code == 401)
        check("ordinary user source listing is refused",
              user_client.get("/api/admin/learning/sources").status_code == 403)
        check("ordinary user cannot add a source",
              user_client.post("/api/admin/learning/sources", json={},
                               headers=headers(user_client)).status_code == 403)
        check("admin write without CSRF is refused",
              admin_client.post("/api/admin/learning/sources", json={}).status_code == 403)
        providers = admin_client.get("/api/admin/learning/providers")
        provider_items = (providers.get_json() or {}).get("providers", [])
        check("admin can read five provider policies",
              providers.status_code == 200 and len(provider_items) == 5, provider_items)
        source_path = os.path.join(_tmp.name, "project-notes.md")
        with open(source_path, "w", encoding="utf-8") as f:
            f.write("Project architecture notes\\nAPI_KEY=should-be-redacted\\n")
        added = admin_client.post("/api/admin/learning/sources", json={
            "id": "api_notes", "kind": "file", "locator": source_path,
            "title": "API test notes"}, headers=headers(admin_client))
        check("elevated admin can register a workspace file",
              added.status_code == 200 and (added.get_json() or {}).get("ok") is True, added.get_json())
        synced = admin_client.post("/api/admin/learning/sources/api_notes/sync",
                                   json={}, headers=headers(admin_client))
        check("admin can sync the source",
              synced.status_code == 200 and (synced.get_json() or {}).get("ok") is True, synced.get_json())
        listed = admin_client.get("/api/admin/learning/sources").get_json() or {}
        check("source listing omits credential variable names",
              all("token_env" not in item for item in listed.get("sources", [])), listed)
        draft = admin_client.post("/api/admin/learning/skills/draft", json={
            "source_ids": ["api_notes"], "skill_id": "api_helper",
            "instructions": "Use these notes as factual references.",
            "permissions": ["read", "analyze"]}, headers=headers(admin_client))
        check("admin can create a customized pending skill",
              draft.status_code == 200 and (draft.get_json() or {}).get("status") == "pending_admin_review", draft.get_json())
        check("pending skill is not active in chat", learning_hub.active_skill_guidance() == "")
        approved = admin_client.post("/api/admin/learning/skills/api_helper/approve",
                                     json={}, headers=headers(admin_client))
        check("admin can approve a skill",
              approved.status_code == 200 and (approved.get_json() or {}).get("status") == "active", approved.get_json())
        check("approved skill enters ordinary chat reference context",
              "Approved skill: api_helper" in learning_hub.active_skill_guidance())
        revoked = admin_client.post("/api/admin/learning/skills/api_helper/revoke",
                                    json={}, headers=headers(admin_client))
        check("admin can revoke a skill",
              revoked.status_code == 200 and learning_hub.active_skill_guidance() == "", revoked.get_json())
        removed = admin_client.delete("/api/admin/learning/sources/api_notes",
                                      json={}, headers=headers(admin_client))
        check("admin can remove a source", removed.status_code == 200, removed.get_json())
        page = admin_client.get("/admin").get_data(as_text=True)
        check("admin panel exposes the Learning Hub tab",
              "Learning Hub" in page and "draftLearningSkill" in page)
        actions = [x.get("action") for x in admin.get_admin_store().audit_entries(100)]
        check("Learning Hub mutations are audited",
              all(x in actions for x in ("learning_source_added", "learning_source_sync",
                                         "learning_skill_drafted", "learning_skill_approved",
                                         "learning_skill_revoked", "learning_source_removed")), actions)
    finally:
        runtime_paths.workspace_root = original_root
        _tmp.cleanup()
    print("\\n===== RESULT: {} passed, {} failed =====".format(PASS, FAIL))
    sys.exit(1 if FAIL else 0)