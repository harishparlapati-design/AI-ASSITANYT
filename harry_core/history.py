"""Conversation history store.

The old memory layer keeps one flat rolling log, which is enough for context but
cannot support a sidebar: there are no conversation ids, no titles, no rename,
pin, archive or search, and no per-user ownership. This module adds exactly
that, as a small SQLite database next to the accounts database.

Every method takes an ``owner`` (the signed-in account, or ``local`` on a
desktop install) and filters on it in SQL. A conversation id alone is never
enough to read or change a row, so one user cannot reach another user's
history even if they guess an id.
"""

import json
import logging
import os
import sqlite3
import threading
import time
import uuid

from . import runtime_paths

log = logging.getLogger("harry.history")

MAX_TITLE = 80
MAX_MESSAGE_CHARS = 40000


def db_path():
    override = os.environ.get("HARRY_CONVERSATIONS_DB", "").strip()
    if override:
        return os.path.abspath(override)
    folder = os.path.join(runtime_paths.workspace_root(), "data")
    os.makedirs(folder, exist_ok=True)
    return os.path.join(folder, "conversations.db")


def _clean_title(value):
    text = " ".join(str(value or "").split())
    return text[:MAX_TITLE] or "New conversation"


def _derive_title(text):
    """A short title from the first user message."""
    line = " ".join(str(text or "").split())
    if len(line) > 60:
        line = line[:57].rstrip() + "…"
    return _clean_title(line)


class ConversationStore:
    def __init__(self, path=None):
        self.path = path or db_path()
        self._lock = threading.RLock()
        os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
        self._init()

    def _connect(self):
        connection = sqlite3.connect(self.path, timeout=10)
        connection.row_factory = sqlite3.Row
        return connection

    def _init(self):
        with self._lock, self._connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY, owner TEXT NOT NULL, title TEXT NOT NULL,
                created REAL NOT NULL, updated REAL NOT NULL,
                pinned INTEGER NOT NULL DEFAULT 0,
                archived INTEGER NOT NULL DEFAULT 0,
                folder TEXT, meta TEXT)""")
            db.execute("""CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL, owner TEXT NOT NULL,
                role TEXT NOT NULL, text TEXT NOT NULL, ts REAL NOT NULL,
                meta TEXT)""")
            db.execute("CREATE INDEX IF NOT EXISTS ix_conv_owner "
                       "ON conversations(owner, updated DESC)")
            db.execute("CREATE INDEX IF NOT EXISTS ix_msg_conv "
                       "ON messages(conversation_id, id)")

    # -- conversations -----------------------------------------------------

    def create(self, owner, title=None, folder=None):
        owner = str(owner or "local")
        now = time.time()
        conversation = {
            "id": "cv_" + uuid.uuid4().hex[:12],
            "owner": owner,
            "title": _clean_title(title),
            "created": now,
            "updated": now,
            "pinned": False,
            "archived": False,
            "folder": str(folder)[:60] if folder else None,
        }
        with self._lock, self._connect() as db:
            db.execute("""INSERT INTO conversations
                (id, owner, title, created, updated, pinned, archived, folder, meta)
                VALUES (?,?,?,?,?,0,0,?,?)""",
                       (conversation["id"], owner, conversation["title"], now, now,
                        conversation["folder"], json.dumps({})))
        return conversation

    def list(self, owner, query=None, folder=None, include_archived=False,
             limit=100):
        owner = str(owner or "local")
        clauses = ["owner=?"]
        params = [owner]
        if not include_archived:
            clauses.append("archived=0")
        if folder is not None:
            clauses.append("folder IS ?")
            params.append(folder or None)
        if query:
            clauses.append("(LOWER(title) LIKE ? OR id IN (SELECT conversation_id "
                           "FROM messages WHERE owner=? AND LOWER(text) LIKE ?))")
            like = f"%{str(query).lower()}%"
            params.extend([like, owner, like])
        sql = ("SELECT * FROM conversations WHERE " + " AND ".join(clauses) +
               " ORDER BY pinned DESC, updated DESC LIMIT ?")
        params.append(int(limit))
        with self._lock, self._connect() as db:
            rows = db.execute(sql, params).fetchall()
            return [self._summary(db, row) for row in rows]

    def _summary(self, db, row):
        count = db.execute("SELECT COUNT(*) AS n FROM messages "
                           "WHERE conversation_id=?", (row["id"],)).fetchone()["n"]
        last = db.execute("SELECT role, text FROM messages "
                          "WHERE conversation_id=? ORDER BY id DESC LIMIT 1",
                          (row["id"],)).fetchone()
        return {
            "id": row["id"], "title": row["title"], "created": row["created"],
            "updated": row["updated"], "pinned": bool(row["pinned"]),
            "archived": bool(row["archived"]), "folder": row["folder"],
            "messages": count,
            "preview": (str(last["text"])[:120] if last else ""),
        }

    def get(self, owner, conversation_id):
        owner = str(owner or "local")
        with self._lock, self._connect() as db:
            row = db.execute("SELECT * FROM conversations WHERE id=? AND owner=?",
                             (str(conversation_id), owner)).fetchone()
            if not row:
                return None
            messages = db.execute(
                "SELECT id, role, text, ts, meta FROM messages "
                "WHERE conversation_id=? AND owner=? ORDER BY id",
                (row["id"], owner)).fetchall()
        out = {"id": row["id"], "title": row["title"], "created": row["created"],
               "updated": row["updated"], "pinned": bool(row["pinned"]),
               "archived": bool(row["archived"]), "folder": row["folder"],
               "messages": []}
        for message in messages:
            try:
                meta = json.loads(message["meta"] or "{}")
            except ValueError:
                meta = {}
            out["messages"].append({"id": message["id"], "role": message["role"],
                                    "text": message["text"], "ts": message["ts"],
                                    "meta": meta})
        return out

    def rename(self, owner, conversation_id, title):
        return self.update(owner, conversation_id, title=_clean_title(title))

    def update(self, owner, conversation_id, title=None, pinned=None,
               archived=None, folder=Ellipsis):
        owner = str(owner or "local")
        sets, params = [], []
        if title is not None:
            sets.append("title=?")
            params.append(_clean_title(title))
        if pinned is not None:
            sets.append("pinned=?")
            params.append(1 if pinned else 0)
        if archived is not None:
            sets.append("archived=?")
            params.append(1 if archived else 0)
        if folder is not Ellipsis:
            sets.append("folder=?")
            params.append(str(folder)[:60] if folder else None)
        if not sets:
            return self.get(owner, conversation_id)
        sets.append("updated=?")
        params.append(time.time())
        params.extend([str(conversation_id), owner])
        with self._lock, self._connect() as db:
            cursor = db.execute(
                "UPDATE conversations SET " + ", ".join(sets) +
                " WHERE id=? AND owner=?", params)
            if not cursor.rowcount:
                return None
        return self.get(owner, conversation_id)

    def append(self, owner, conversation_id, role, text, meta=None):
        owner = str(owner or "local")
        role = str(role or "user")
        if role not in ("user", "assistant", "system"):
            return None
        text = str(text or "")[:MAX_MESSAGE_CHARS]
        if not text.strip():
            return None
        now = time.time()
        with self._lock, self._connect() as db:
            row = db.execute("SELECT title, created FROM conversations "
                             "WHERE id=? AND owner=?",
                             (str(conversation_id), owner)).fetchone()
            if not row:
                return None
            cursor = db.execute("""INSERT INTO messages
                (conversation_id, owner, role, text, ts, meta)
                VALUES (?,?,?,?,?,?)""",
                                (str(conversation_id), owner, role, text, now,
                                 json.dumps(meta or {}, ensure_ascii=False)[:4000]))
            # The first user turn names an untitled conversation.
            if role == "user" and row["title"] in ("New conversation", ""):
                db.execute("UPDATE conversations SET title=?, updated=? "
                           "WHERE id=? AND owner=?",
                           (_derive_title(text), now, str(conversation_id), owner))
            else:
                db.execute("UPDATE conversations SET updated=? "
                           "WHERE id=? AND owner=?",
                           (now, str(conversation_id), owner))
            message_id = cursor.lastrowid
        return {"id": message_id, "role": role, "text": text, "ts": now}

    def delete(self, owner, conversation_id):
        owner = str(owner or "local")
        with self._lock, self._connect() as db:
            cursor = db.execute("DELETE FROM conversations WHERE id=? AND owner=?",
                                (str(conversation_id), owner))
            if not cursor.rowcount:
                return False
            db.execute("DELETE FROM messages WHERE conversation_id=? AND owner=?",
                       (str(conversation_id), owner))
        return True

    def folders(self, owner):
        owner = str(owner or "local")
        with self._lock, self._connect() as db:
            rows = db.execute(
                "SELECT folder, COUNT(*) AS n FROM conversations "
                "WHERE owner=? AND folder IS NOT NULL AND folder<>'' "
                "GROUP BY folder ORDER BY folder", (owner,)).fetchall()
        return [{"name": row["folder"], "conversations": row["n"]} for row in rows]

    def stats(self, owner):
        owner = str(owner or "local")
        with self._lock, self._connect() as db:
            conversations = db.execute("SELECT COUNT(*) AS n FROM conversations "
                                       "WHERE owner=?", (owner,)).fetchone()["n"]
            messages = db.execute("SELECT COUNT(*) AS n FROM messages "
                                  "WHERE owner=?", (owner,)).fetchone()["n"]
        return {"conversations": conversations, "messages": messages}


_store = None
_store_lock = threading.Lock()


def get_store(path=None):
    global _store
    with _store_lock:
        if _store is None or (path and path != _store.path):
            _store = ConversationStore(path)
        return _store
