"""Hosted multi-account isolation tests for memory, tasks and request state.

Run:  python tests/tenant_isolation_test.py

Before this change every signed-in account on a hosted Harry shared one
longterm.json, one conversation log, one tasks.json and one brain run log, and
the chat background thread lost the account scope. These checks drive the real
Flask app in hosted mode and prove that two accounts no longer share that data.
They do not prove a public deployment exists.
"""

import os
import re
import shutil
import sys
import tempfile
import time
import uuid

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

_tmp = tempfile.mkdtemp(prefix="harry-tenant-")
os.environ.update({
    "HARRY_HOSTED": "1",
    "HARRY_SESSION_SECRET": "t" * 64,
    "HARRY_ACCOUNTS_DB": os.path.join(_tmp, "accounts.db"),
    "HARRY_DOCUMENTS_DIR": os.path.join(_tmp, "documents"),
    "HARRY_MEDIA_DIR": os.path.join(_tmp, "media"),
    "HARRY_CONVERSATIONS_DB": os.path.join(_tmp, "conversations.db"),
    "HARRY_HTTPS": "0",
})
os.environ.pop("HARRY_BRAIN_RUNS_JSON", None)

from harry_core import config  # noqa: E402

# Keep every test file inside the temporary folder, never the real data dir.
config.CONFIG["data_dir"] = os.path.join(_tmp, "data")
DATA = config.CONFIG["data_dir"]

from harry_core import intelligence, tenant  # noqa: E402
from harry_core.brain import get_brain  # noqa: E402
from harry_core.memory import get_memory  # noqa: E402
from harry_core.task_engine import get_engine  # noqa: E402

PASS, FAIL = 0, 0


def check(label, cond, detail=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"ok   {label}")
    else:
        FAIL += 1
        print(f"FAIL {label} {detail}")


def _read(path):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            return handle.read()
    except OSError:
        return ""


def test_unit_isolation():
    # Local desktop mode keeps the flat data folder it always used.
    token = tenant.set_tenant(tenant.LOCAL)
    local_mem = get_memory()
    local_mem.store("local note about apples")
    tenant.reset(token)
    check("local memory keeps the flat file",
          os.path.isfile(os.path.join(DATA, "longterm.json")),
          os.listdir(DATA) if os.path.isdir(DATA) else "missing")
    check("local mode does not create a 'local' tenant folder",
          not os.path.isdir(os.path.join(DATA, "tenants", "local")))

    token = tenant.set_tenant("u_alice")
    alice_mem = get_memory()
    alice_mem.store("Alice private project is FALCON")
    alice_engine = get_engine()
    alice_task = alice_engine.create_task("Alice private task")
    alice_brain = get_brain()
    alice_run_path = intelligence._runs_path()
    tenant.reset(token)

    check("tenant memory is stored under the account folder",
          os.path.isfile(os.path.join(DATA, "tenants", "u_alice", "longterm.json")))
    check("tenant tasks are stored under the account folder",
          os.path.isfile(os.path.join(DATA, "tenants", "u_alice", "tasks.json")))
    check("brain run log path is per account",
          "tenants" in alice_run_path and "u_alice" in alice_run_path, alice_run_path)
    check("account brain uses the account's memory and engine",
          alice_brain.memory is alice_mem and alice_brain.engine is alice_engine)

    token = tenant.set_tenant("u_bob")
    bob_mem = get_memory()
    bob_engine = get_engine()
    bob_brain = get_brain()
    tenant.reset(token)

    check("second account sees no first-account memory",
          bob_mem.search("FALCON") == []
          and all("FALCON" not in i["text"] for i in bob_mem.longterm.all()))
    check("second account sees no first-account task",
          bob_engine.list_tasks() == [] and bob_engine.get(alice_task["id"]) is None)
    check("each account gets separate memory, engine and brain objects",
          bob_mem is not alice_mem and bob_engine is not alice_engine
          and bob_brain is not alice_brain)


def test_http_isolation():
    from harry_core.accounts import get_store
    from harry_core.speech import get_speaker
    from harry_core.ui import create_app

    # No real audio in an automated test.
    get_speaker().enabled = False

    store = get_store()
    store.create("alice@example.com", "alice long password", "Alice")
    store.create("bob@example.com", "bob long password", "Bob")
    alice_id = store.by_email("alice@example.com")["id"]
    bob_id = store.by_email("bob@example.com")["id"]

    app = create_app()
    app.config.update(TESTING=True)
    alice = app.test_client()
    bob = app.test_client()

    def login(client, email, password):
        html = client.get("/login").get_data(as_text=True)
        match = re.search(r'name="csrf" value="([^"]+)"', html)
        token = match.group(1) if match else ""
        return client.post("/login", data={"email": email, "password": password,
                                           "csrf": token})

    check("first account signs in", login(alice, "alice@example.com",
                                          "alice long password").status_code == 302)
    check("second account signs in", login(bob, "bob@example.com",
                                           "bob long password").status_code == 302)
    a_csrf = alice.get("/api/session").get_json().get("csrf")
    b_csrf = bob.get("/api/session").get_json().get("csrf")
    check("both accounts have CSRF tokens", bool(a_csrf and b_csrf))

    # Async chat runs on a background thread: this proves the account scope is
    # restored there and the memory lands in the right folder.
    rid = "tenant-" + uuid.uuid4().hex
    secret_text = "my private code is FALCON-ALPHA-77"
    started = alice.post("/api/chat",
                         json={"text": "remember that " + secret_text,
                               "request_id": rid},
                         headers={"X-CSRF-Token": a_csrf})
    check("hosted chat is accepted", started.status_code == 202, started.status_code)
    state = {}
    for _ in range(100):
        state = alice.get(f"/api/request/{rid}").get_json() or {}
        if state.get("status") in ("done", "error", "cancelled"):
            break
        time.sleep(0.05)
    check("async memory command finished", state.get("status") == "done", state)

    a_state = alice.get("/api/state").get_json()
    b_state = bob.get("/api/state").get_json()
    check("owner state counts the new memory",
          a_state["memory"]["longterm_items"] == 1, a_state["memory"])
    check("second account state shows no memory",
          b_state["memory"]["longterm_items"] == 0, b_state["memory"])

    alice_file = os.path.join(DATA, "tenants", alice_id, "longterm.json")
    bob_file = os.path.join(DATA, "tenants", bob_id, "longterm.json")
    check("memory file is in the owner's account folder",
          secret_text in _read(alice_file), alice_file)
    check("second account has no memory file",
          "FALCON-ALPHA-77" not in _read(bob_file))
    check("shared local memory file was not written by hosted chat",
          "FALCON-ALPHA-77" not in _read(os.path.join(DATA, "longterm.json")))

    stolen = bob.get(f"/api/request/{rid}")
    check("second account cannot read another request id",
          stolen.status_code == 404, stolen.status_code)
    check("second account response holds no first-account answer",
          "FALCON-ALPHA-77" not in stolen.get_data(as_text=True))

    reply = bob.post("/api/chat",
                     json={"text": "what do you remember",
                           "request_id": "tenant-" + uuid.uuid4().hex,
                           "wait": True},
                     headers={"X-CSRF-Token": b_csrf}).get_json() or {}
    check("second account answer does not include first-account memory",
          "FALCON-ALPHA-77" not in str(reply.get("response", "")),
          reply.get("response"))

    # Task history: seed one task for the first account and read both states.
    token = tenant.set_tenant(alice_id)
    seeded = get_engine().create_task("Alice private task")
    tenant.reset(token)
    a_ids = [t["id"] for t in alice.get("/api/state").get_json()["tasks"]]
    b_ids = [t["id"] for t in bob.get("/api/state").get_json()["tasks"]]
    check("owner sees own task in state", seeded["id"] in a_ids)
    check("second account sees no first-account task", seeded["id"] not in b_ids)
    rerun = bob.post(f"/api/task/{seeded['id']}/rerun",
                     headers={"X-CSRF-Token": b_csrf})
    check("second account cannot rerun another account's task",
          rerun.status_code == 404, rerun.status_code)


def main():
    try:
        test_unit_isolation()
        test_http_isolation()
    finally:
        tenant.set_tenant(tenant.LOCAL)
        shutil.rmtree(_tmp, ignore_errors=True)
    print(f"\n{PASS} passed, {FAIL} failed")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
