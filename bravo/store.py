"""Persistent state: objectives, tasks, agent messages, memory, approvals, audit.

One SQLite file (WAL mode) so every agent, the CLI and background workers share
the same state. Memory uses FTS5 full-text search (BM25 ranking); a vector index
can be layered on later without changing callers (see docs/ROADMAP.md).
"""
from __future__ import annotations

import json
import sqlite3
import time
from pathlib import Path
from typing import Any

SCHEMA = """
CREATE TABLE IF NOT EXISTS objectives (
  id INTEGER PRIMARY KEY, text TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'open',
  plan TEXT, result TEXT, cost_usd REAL NOT NULL DEFAULT 0,
  created REAL NOT NULL, updated REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS tasks (
  id INTEGER PRIMARY KEY, objective_id INTEGER NOT NULL REFERENCES objectives(id),
  seq INTEGER NOT NULL, agent TEXT NOT NULL, title TEXT NOT NULL, detail TEXT NOT NULL,
  depends_on TEXT NOT NULL DEFAULT '[]', status TEXT NOT NULL DEFAULT 'queued',
  output TEXT, review TEXT, attempts INTEGER NOT NULL DEFAULT 0,
  created REAL NOT NULL, updated REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS messages (
  id INTEGER PRIMARY KEY, objective_id INTEGER, sender TEXT NOT NULL,
  recipient TEXT NOT NULL, body TEXT NOT NULL, read INTEGER NOT NULL DEFAULT 0,
  created REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS memory (
  id INTEGER PRIMARY KEY, kind TEXT NOT NULL, title TEXT NOT NULL, body TEXT NOT NULL,
  tags TEXT NOT NULL DEFAULT '', source TEXT, objective_id INTEGER, created REAL NOT NULL
);
CREATE VIRTUAL TABLE IF NOT EXISTS memory_fts USING fts5(
  title, body, tags, content='memory', content_rowid='id'
);
CREATE TRIGGER IF NOT EXISTS memory_ai AFTER INSERT ON memory BEGIN
  INSERT INTO memory_fts(rowid, title, body, tags) VALUES (new.id, new.title, new.body, new.tags);
END;
CREATE TRIGGER IF NOT EXISTS memory_ad AFTER DELETE ON memory BEGIN
  INSERT INTO memory_fts(memory_fts, rowid, title, body, tags)
  VALUES ('delete', old.id, old.title, old.body, old.tags);
END;
CREATE TABLE IF NOT EXISTS approvals (
  id INTEGER PRIMARY KEY, objective_id INTEGER, agent TEXT NOT NULL, action TEXT NOT NULL,
  payload TEXT NOT NULL, reason TEXT, status TEXT NOT NULL DEFAULT 'pending',
  created REAL NOT NULL, decided REAL
);
CREATE TABLE IF NOT EXISTS audit (
  id INTEGER PRIMARY KEY, objective_id INTEGER, actor TEXT NOT NULL, event TEXT NOT NULL,
  detail TEXT, created REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS usage (
  id INTEGER PRIMARY KEY, objective_id INTEGER, agent TEXT NOT NULL, model TEXT NOT NULL,
  input_tokens INTEGER NOT NULL, output_tokens INTEGER NOT NULL,
  cache_read_tokens INTEGER NOT NULL DEFAULT 0, cost_usd REAL NOT NULL, created REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS schedules (
  id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL, objective TEXT NOT NULL,
  every_minutes INTEGER NOT NULL, next_run REAL NOT NULL, enabled INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS chat (
  id INTEGER PRIMARY KEY, role TEXT NOT NULL, content TEXT NOT NULL, created REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS todos (
  id INTEGER PRIMARY KEY, text TEXT NOT NULL, done INTEGER NOT NULL DEFAULT 0,
  created REAL NOT NULL, done_at REAL
);
CREATE TABLE IF NOT EXISTS settings (
  key TEXT PRIMARY KEY, value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS expenses (
  id INTEGER PRIMARY KEY, amount REAL NOT NULL, what TEXT NOT NULL DEFAULT '', created REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS trips (
  id INTEGER PRIMARY KEY, miles REAL NOT NULL, note TEXT NOT NULL DEFAULT '', created REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS services (
  id INTEGER PRIMARY KEY, what TEXT NOT NULL, miles REAL, created REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS leads (
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, note TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'new', created REAL NOT NULL, updated REAL NOT NULL
);
"""

LEAD_STATUSES = ("new", "contacted", "replied", "won", "lost")


def _now() -> float:
    return time.time()


# Database keys registered by the vault at start (resolved path -> hex key). Kept only in
# this process's memory, never written anywhere. A path listed here opens with SQLCipher.
DB_KEYS: dict[str, str] = {}


class Store:
    def __init__(self, path: Path | str):
        self.path = str(path)
        key = DB_KEYS.get(str(Path(path).resolve()))
        if key:
            from sqlcipher3 import dbapi2 as cipher
            self.db = cipher.connect(self.path, check_same_thread=False, isolation_level=None)
            self.db.execute(f"PRAGMA key=\"x'{key}'\"")
            self.db.row_factory = cipher.Row
        else:
            self.db = sqlite3.connect(self.path, check_same_thread=False, isolation_level=None)
            self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript(SCHEMA)
        tcols = {r[1] for r in self.db.execute("PRAGMA table_info(todos)").fetchall()}
        if "due" not in tcols:  # build 156: optional due time ("tomorrow at 3pm")
            self.db.execute("ALTER TABLE todos ADD COLUMN due REAL")
        if "repeat" not in tcols:  # build 310: "every Monday" — the next one appears when this one is ticked off
            self.db.execute("ALTER TABLE todos ADD COLUMN repeat TEXT")
        cols = {r[1] for r in self.db.execute("PRAGMA table_info(leads)").fetchall()}
        if "value" not in cols:  # build 144: what the job is worth (older databases get the column added)
            self.db.execute("ALTER TABLE leads ADD COLUMN value REAL NOT NULL DEFAULT 0")
        ecols = {r[1] for r in self.db.execute("PRAGMA table_info(expenses)").fetchall()}
        if "lead_id" not in ecols:  # build 340: an expense can belong to a job ("lumber for the Smith job")
            self.db.execute("ALTER TABLE expenses ADD COLUMN lead_id INTEGER")

    # ---- generic helpers -------------------------------------------------------
    def _one(self, sql: str, *args: Any) -> dict | None:
        row = self.db.execute(sql, args).fetchone()
        return dict(row) if row else None

    def _all(self, sql: str, *args: Any) -> list[dict]:
        return [dict(r) for r in self.db.execute(sql, args).fetchall()]

    def _insert(self, sql: str, *args: Any) -> int:
        return int(self.db.execute(sql, args).lastrowid)

    def _insert_fresh(self, table: str, cols: list[str], vals: list[Any]) -> int:
        """Insert with an id never used before in this table (build 343). SQLite hands a deleted row's id to the
        next new row, so things remembered by id (a job's costs, a part-payment, an Undo) could land on the wrong
        to-do or lead. A high-water mark in settings keeps ids moving forward."""
        key = f"_id_high:{table}"
        self.db.execute("BEGIN IMMEDIATE")
        try:
            row = self.db.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
            high = int(row[0]) if row and str(row[0]).isdigit() else 0
            cur = self.db.execute(f"SELECT COALESCE(MAX(id), 0) FROM {table}").fetchone()[0] or 0
            nid = max(high, int(cur)) + 1
            self.db.execute(f"INSERT INTO {table}(id, {', '.join(cols)}) VALUES ({', '.join('?' * (len(cols) + 1))})",
                            (nid, *vals))
            self.db.execute("INSERT INTO settings(key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                            (key, str(nid)))
            self.db.execute("COMMIT")
        except Exception:
            self.db.execute("ROLLBACK")
            raise
        return nid

    # ---- objectives ------------------------------------------------------------
    def create_objective(self, text: str) -> int:
        t = _now()
        oid = self._insert(
            "INSERT INTO objectives(text, created, updated) VALUES (?,?,?)", text, t, t)
        self.audit(oid, "director", "objective.created", text)
        return oid

    def objective(self, oid: int) -> dict | None:
        return self._one("SELECT * FROM objectives WHERE id=?", oid)

    def objectives(self, limit: int = 20) -> list[dict]:
        return self._all("SELECT * FROM objectives ORDER BY id DESC LIMIT ?", limit)

    def update_objective(self, oid: int, **fields: Any) -> None:
        fields["updated"] = _now()
        cols = ", ".join(f"{k}=?" for k in fields)
        self.db.execute(f"UPDATE objectives SET {cols} WHERE id=?", (*fields.values(), oid))

    # ---- tasks -----------------------------------------------------------------
    def add_task(self, oid: int, seq: int, agent: str, title: str, detail: str,
                 depends_on: list[int] | None = None) -> int:
        t = _now()
        return self._insert(
            "INSERT INTO tasks(objective_id, seq, agent, title, detail, depends_on, created, updated)"
            " VALUES (?,?,?,?,?,?,?,?)",
            oid, seq, agent, title, detail, json.dumps(depends_on or []), t, t)

    def tasks(self, oid: int) -> list[dict]:
        rows = self._all("SELECT * FROM tasks WHERE objective_id=? ORDER BY seq", oid)
        for r in rows:
            r["depends_on"] = json.loads(r["depends_on"])
        return rows

    def update_task(self, tid: int, **fields: Any) -> None:
        fields["updated"] = _now()
        cols = ", ".join(f"{k}=?" for k in fields)
        self.db.execute(f"UPDATE tasks SET {cols} WHERE id=?", (*fields.values(), tid))

    # ---- agent-to-agent messages ------------------------------------------------
    def send(self, oid: int | None, sender: str, recipient: str, body: str) -> int:
        self.audit(oid, sender, "message.sent", f"-> {recipient}: {body[:200]}")
        return self._insert(
            "INSERT INTO messages(objective_id, sender, recipient, body, created) VALUES (?,?,?,?,?)",
            oid, sender, recipient, body, _now())

    def inbox(self, recipient: str, oid: int | None = None, mark_read: bool = True) -> list[dict]:
        if oid is None:
            rows = self._all("SELECT * FROM messages WHERE recipient=? AND read=0 ORDER BY id", recipient)
        else:
            rows = self._all(
                "SELECT * FROM messages WHERE recipient=? AND read=0 AND objective_id=? ORDER BY id",
                recipient, oid)
        if mark_read and rows:
            self.db.execute(
                f"UPDATE messages SET read=1 WHERE id IN ({','.join('?' * len(rows))})",
                [r["id"] for r in rows])
        return rows

    # ---- memory -----------------------------------------------------------------
    def remember(self, kind: str, title: str, body: str, tags: str = "",
                 source: str | None = None, oid: int | None = None) -> int:
        dup = self._one("SELECT id FROM memory WHERE title=? AND body=?", title, body)
        if dup:
            return dup["id"]
        mid = self._insert(
            "INSERT INTO memory(kind, title, body, tags, source, objective_id, created)"
            " VALUES (?,?,?,?,?,?,?)", kind, title, body, tags, source, oid, _now())
        self.audit(oid, source or "system", "memory.write", f"#{mid} [{kind}] {title}")
        return mid

    def recall(self, query: str, limit: int = 5, kind: str | None = None) -> list[dict]:
        terms = [w for w in "".join(c if c.isalnum() else " " for c in query).split() if len(w) > 1]
        if not terms:
            return []
        match = " OR ".join(f'"{w}"' for w in terms[:24])
        sql = ("SELECT m.*, bm25(memory_fts) AS score FROM memory_fts JOIN memory m"
               " ON m.id = memory_fts.rowid WHERE memory_fts MATCH ?")
        args: list[Any] = [match]
        if kind:
            sql += " AND m.kind=?"
            args.append(kind)
        sql += " ORDER BY score LIMIT ?"
        args.append(limit)
        return self._all(sql, *args)

    def prune_temporary(self, days: float = 14) -> int:
        """Memory policy: 'temporary' notes expire."""
        old = self._all("SELECT id FROM memory WHERE kind='temporary' AND created < ?", _now() - days * 86400)
        for r in old:
            self.db.execute("DELETE FROM memory WHERE id=?", (r["id"],))
        self.db.commit()
        return len(old)

    def memory_count(self) -> int:
        return self._one("SELECT COUNT(*) AS n FROM memory")["n"]

    # ---- approvals ---------------------------------------------------------------
    def request_approval(self, oid: int | None, agent: str, action: str,
                         payload: dict, reason: str = "") -> int:
        aid = self._insert(
            "INSERT INTO approvals(objective_id, agent, action, payload, reason, created)"
            " VALUES (?,?,?,?,?,?)", oid, agent, action, json.dumps(payload), reason, _now())
        self.audit(oid, agent, "approval.requested", f"#{aid} {action}")
        return aid

    def decide(self, aid: int, approved: bool) -> None:
        status = "approved" if approved else "denied"
        self.db.execute("UPDATE approvals SET status=?, decided=? WHERE id=?", (status, _now(), aid))
        a = self.approval(aid)
        self.audit(a["objective_id"] if a else None, "owner", f"approval.{status}", f"#{aid}")

    def approval(self, aid: int) -> dict | None:
        return self._one("SELECT * FROM approvals WHERE id=?", aid)

    def approvals(self, status: str = "pending") -> list[dict]:
        return self._all("SELECT * FROM approvals WHERE status=? ORDER BY id", status)

    # ---- audit & usage -------------------------------------------------------------
    def audit(self, oid: int | None, actor: str, event: str, detail: str = "", at: float | None = None) -> None:
        self.db.execute(
            "INSERT INTO audit(objective_id, actor, event, detail, created) VALUES (?,?,?,?,?)",
            (oid, actor, event, detail[:4000], _now() if at is None else at))

    def audit_log(self, since: float = 0, limit: int = 200) -> list[dict]:
        return self._all("SELECT * FROM audit WHERE created>=? ORDER BY id DESC LIMIT ?", since, limit)

    def record_usage(self, oid: int | None, agent: str, model: str, inp: int, out: int,
                     cache_read: int, cost: float) -> None:
        self.db.execute(
            "INSERT INTO usage(objective_id, agent, model, input_tokens, output_tokens,"
            " cache_read_tokens, cost_usd, created) VALUES (?,?,?,?,?,?,?,?)",
            (oid, agent, model, inp, out, cache_read, cost, _now()))
        if oid is not None:
            self.db.execute("UPDATE objectives SET cost_usd = cost_usd + ? WHERE id=?", (cost, oid))

    def spend(self, oid: int | None = None, since: float = 0) -> float:
        if oid is not None:
            r = self._one("SELECT COALESCE(SUM(cost_usd),0) AS c FROM usage WHERE objective_id=?", oid)
        else:
            r = self._one("SELECT COALESCE(SUM(cost_usd),0) AS c FROM usage WHERE created>=?", since)
        return float(r["c"])

    # ---- schedules -------------------------------------------------------------------
    def add_schedule(self, name: str, objective: str, every_minutes: int) -> None:
        self.db.execute(
            "INSERT INTO schedules(name, objective, every_minutes, next_run) VALUES (?,?,?,?)"
            " ON CONFLICT(name) DO UPDATE SET objective=excluded.objective,"
            " every_minutes=excluded.every_minutes, enabled=1",
            (name, objective, every_minutes, _now()))

    def due_schedules(self, now: float | None = None) -> list[dict]:
        return self._all("SELECT * FROM schedules WHERE enabled=1 AND next_run<=?", now or _now())

    def schedules(self) -> list[dict]:
        return self._all("SELECT * FROM schedules ORDER BY name")

    def bump_schedule(self, sid: int, every_minutes: int) -> None:
        self.db.execute("UPDATE schedules SET next_run=? WHERE id=?", (_now() + every_minutes * 60, sid))

    # ---- conversation with the Director -----------------------------------------------
    def chat_append(self, role: str, content: str) -> None:
        self.db.execute("INSERT INTO chat(role, content, created) VALUES (?,?,?)", (role, content, _now()))

    def chat_history(self, limit: int = 20) -> list[dict]:
        rows = self._all("SELECT role, content FROM chat ORDER BY id DESC LIMIT ?", limit)
        return list(reversed(rows))

    # ---- expenses (build 330): "spent 300 on lumber" ----
    def add_expense(self, amount: float, what: str, at: float | None = None, lead_id: int | None = None) -> int:
        return self._insert("INSERT INTO expenses(amount, what, created, lead_id) VALUES (?,?,?,?)",
                            round(float(amount), 2), what.strip()[:200], _now() if at is None else at, lead_id)

    def job_costs(self) -> dict[int, float]:
        """{lead id: total spent on that job} — one query for the whole Leads list (build 341)."""
        rows = self.db.execute("SELECT lead_id, SUM(amount) FROM expenses WHERE lead_id > 0 GROUP BY lead_id")
        return {int(r[0]): float(r[1]) for r in rows.fetchall()}

    def job_expenses(self, lead_id: int) -> list[dict]:
        rows = self.db.execute("SELECT * FROM expenses WHERE lead_id=? ORDER BY created DESC", (lead_id,)).fetchall()
        return [dict(r) for r in rows]

    def expenses(self, start: float = 0, end: float = 1e12, limit: int = 5000) -> list[dict]:
        rows = self.db.execute("SELECT * FROM expenses WHERE created >= ? AND created < ? ORDER BY created DESC, id DESC "
                               "LIMIT ?", (start, end, limit)).fetchall()
        return [dict(r) for r in rows]

    # ---- business mileage (build 407): "drove 45 miles to the Smith job" — for the accountant ----
    def add_trip(self, miles: float, note: str = "", at: float | None = None) -> int:
        return self._insert("INSERT INTO trips(miles, note, created) VALUES (?,?,?)",
                            round(float(miles), 1), note.strip()[:200], _now() if at is None else at)

    def trips(self, start: float = 0, end: float = 1e12, limit: int = 5000) -> list[dict]:
        rows = self.db.execute("SELECT * FROM trips WHERE created >= ? AND created < ? ORDER BY created DESC, id DESC "
                               "LIMIT ?", (start, end, limit)).fetchall()
        return [dict(r) for r in rows]

    def add_service(self, what: str, miles: float | None = None, at: float | None = None) -> int:
        """Build 450: a vehicle service the owner did ("oil change" at 45,000 mi) — typed by the owner, never read
        from the car."""
        return self._insert("INSERT INTO services(what, miles, created) VALUES (?,?,?)",
                            what.strip()[:60], None if miles is None else round(float(miles)), _now() if at is None else at)

    def services(self, what: str | None = None, limit: int = 200) -> list[dict]:
        if what:
            rows = self.db.execute("SELECT * FROM services WHERE what=? ORDER BY created DESC, id DESC LIMIT ?",
                                   (what, limit)).fetchall()
        else:
            rows = self.db.execute("SELECT * FROM services ORDER BY created DESC, id DESC LIMIT ?", (limit,)).fetchall()
        return [dict(r) for r in rows]

    def delete_service(self, sid: int) -> None:
        self.db.execute("DELETE FROM services WHERE id=?", (sid,))

    def delete_trip(self, tid: int) -> None:
        self.db.execute("DELETE FROM trips WHERE id=?", (tid,))

    def delete_expense(self, eid: int) -> None:
        self.db.execute("DELETE FROM expenses WHERE id=?", (eid,))

    # ---- to-do list (things to do; the owner can tick them off or hand one to the team) ----
    def add_todo(self, text: str, due: float | None = None, repeat: str | None = None) -> int:
        return self._insert_fresh("todos", ["text", "done", "created", "due", "repeat"],
                                  [text.strip()[:500], 0, _now(), due, repeat or None])

    def set_todo_text(self, tid: int, text: str) -> None:
        self.db.execute("UPDATE todos SET text=? WHERE id=?", (text.strip()[:500], tid))

    def set_todo_repeat(self, tid: int, repeat: str | None) -> None:
        self.db.execute("UPDATE todos SET repeat=? WHERE id=?", (repeat or None, tid))

    def set_todo_due(self, tid: int, due: float | None) -> None:
        self.db.execute("UPDATE todos SET due=? WHERE id=?", (due, tid))

    def roll_repeats(self, now: float | None = None) -> int:
        """A repeating to-do that was never ticked moves to its latest time that has come round — "check the job board,
        every day" is due TODAY, not "6 days overdue" (and it no longer drops out of the brief after a week). Build 319."""
        n = _now() if now is None else now
        rows = self._all("SELECT id, due, repeat FROM todos WHERE done=0 AND repeat IS NOT NULL AND due IS NOT NULL "
                         "AND due<?", n)
        if not rows:
            return 0
        from . import when
        moved = 0
        for r in rows:
            lt = time.localtime(r["due"])
            due, nxt = r["due"], when.next_due(r["repeat"], r["due"], lt.tm_hour, lt.tm_min)
            for _ in range(400):  # a year of days at most
                if nxt > n and time.localtime(nxt)[:3] != time.localtime(n)[:3]:
                    break  # the next one isn't today — keep the missed one showing (e.g. Monday's invoices)
                due, nxt = nxt, when.next_due(r["repeat"], nxt, lt.tm_hour, lt.tm_min)
            if due != r["due"]:
                self.db.execute("UPDATE todos SET due=? WHERE id=?", (due, r["id"]))
                moved += 1
        return moved

    def due_todos(self, now: float | None = None, within: float = 0, back: float = 7 * 86400) -> list[dict]:
        """Open to-dos due by now+within (and not more than a week overdue), soonest first."""
        n = _now() if now is None else now
        self.roll_repeats(n)
        return self._all("SELECT * FROM todos WHERE done=0 AND due IS NOT NULL AND due<=? AND due>=? "
                         "ORDER BY due", n + within, n - back)

    def todos(self, include_done: bool = False, limit: int = 5000) -> list[dict]:
        # build 324: the default was 100 — with 120 open invoices "who owes me" saw only 70 and under-counted
        self.roll_repeats()
        where = "" if include_done else " WHERE done=0"
        return self._all(f"SELECT * FROM todos{where} ORDER BY done, id DESC LIMIT ?", limit)

    def todo(self, tid: int) -> dict | None:
        return self._one("SELECT * FROM todos WHERE id=?", tid)

    def complete_todo(self, tid: int, done: bool = True, at: float | None = None) -> None:
        row = self.todo(tid)
        self.db.execute("UPDATE todos SET done=?, done_at=? WHERE id=?",
                        (1 if done else 0, ((_now() if at is None else at) if done else None), tid))
        if not row or not row.get("repeat"):
            return
        from . import when
        lt = time.localtime(row["due"]) if row.get("due") else None
        nxt = when.next_after(row["repeat"], row.get("due"), _now(),
                              lt.tm_hour if lt else when.DEFAULT_HOUR, lt.tm_min if lt else 0)
        if done and not row["done"]:  # ticked off: the next one appears (build 310)
            self.add_todo(row["text"], nxt, row["repeat"])
        elif not done and row["done"]:  # unticked a mis-tap: take back the copy it made, if it's untouched
            self.db.execute("DELETE FROM todos WHERE done=0 AND text=? AND repeat=? AND due=? AND id>?",
                            (row["text"], row["repeat"], nxt, tid))

    def delete_todo(self, tid: int) -> None:
        self.db.execute("DELETE FROM todos WHERE id=?", (tid,))

    def restore_todo(self, row: dict) -> int:
        """Put a just-deleted to-do back exactly as it was — same id, dates and tick (Undo, build 256)."""
        text = str(row.get("text", "")).strip()[:500]
        if not text:
            raise ValueError("empty")
        num = lambda k: float(row[k]) if row.get(k) not in (None, "") else None  # noqa: E731
        tid = int(row["id"]) if str(row.get("id", "")).isdigit() and not self.todo(int(row["id"])) else None
        return self._insert("INSERT INTO todos(id, text, done, created, done_at, due, repeat) VALUES (?,?,?,?,?,?,?)",
                            tid, text, 1 if row.get("done") else 0, num("created") or _now(),
                            num("done_at"), num("due"), row.get("repeat") or None)

    # ---- leads / sales pipeline (businesses the owner wants to pitch) ----
    def add_lead(self, name: str, note: str = "") -> int:
        t = _now()
        lid = self._insert_fresh("leads", ["name", "note", "status", "created", "updated"],
                                 [name.strip()[:200], note.strip()[:1000], "new", t, t])
        self.db.execute("UPDATE expenses SET lead_id=NULL WHERE lead_id=?", (-lid,))  # an old deleted job's costs
        return lid

    def find_open_lead(self, name: str) -> dict | None:
        """An open (not won/lost) lead with this name, ignoring case and extra spaces."""
        key = " ".join(name.split()).lower()
        for r in self._all("SELECT * FROM leads WHERE status NOT IN ('won','lost')"):
            if " ".join(str(r["name"]).split()).lower() == key:
                return r
        return None

    def leads(self, limit: int = 5000) -> list[dict]:  # build 324: was 200 — older leads stopped matching in chat
        # open leads first (not won/lost), then newest first
        return self._all(
            "SELECT * FROM leads ORDER BY (status IN ('won','lost')), id DESC LIMIT ?", limit)

    def lead(self, lid: int) -> dict | None:
        return self._one("SELECT * FROM leads WHERE id=?", lid)

    def set_lead_status(self, lid: int, status: str) -> None:
        if status not in LEAD_STATUSES:
            raise ValueError(f"status must be one of {LEAD_STATUSES}")
        if status in ("won", "lost"):  # re-marking a closed deal must not re-date it (it'd count as "won this week" again)
            cur = self._one("SELECT status FROM leads WHERE id=?", lid)
            if cur and cur["status"] == status:
                return
        self.db.execute("UPDATE leads SET status=?, updated=? WHERE id=?", (status, _now(), lid))

    def set_lead_value(self, lid: int, value: float) -> None:
        """What the job is worth in dollars (0 = not known). Doesn't count as moving the lead."""
        v = float(value)
        if not (0 <= v < 1e9):
            raise ValueError("value must be between 0 and a billion")
        self.db.execute("UPDATE leads SET value=? WHERE id=?", (round(v, 2), lid))

    def set_lead_note(self, lid: int, note: str) -> None:
        """Put a lead's whole note back as it was (build 441: "undo" after a chat note)."""
        self.db.execute("UPDATE leads SET note=? WHERE id=?", (note, lid))

    def add_lead_note(self, lid: int, note: str) -> None:
        """Append a dated line to a lead's note (build 233): 'Dec 24: wants the deck done by Friday'."""
        row = self.lead(lid)
        if not row:
            return
        lt = time.localtime()  # build 330: not "%-d" — Windows' strftime rejects it ("Invalid format string")
        line = f"{time.strftime('%b', lt)} {lt.tm_mday}: " + note.strip()[:300]
        old = (row.get("note") or "").strip()
        self.db.execute("UPDATE leads SET note=? WHERE id=?", ((old + "\n" if old else "") + line, lid))

    def delete_lead(self, lid: int) -> None:
        self.db.execute("DELETE FROM leads WHERE id=?", (lid,))
        # build 342: the database reuses a deleted lead's id for the next new one — park the job's costs (-id) so a
        # brand-new lead doesn't inherit them; Undo (restore_lead) links them back
        self.db.execute("UPDATE expenses SET lead_id=? WHERE lead_id=?", (-lid, lid))

    def restore_lead(self, row: dict) -> int:
        """Put a just-deleted lead back as it was — id, status, notes, value, dates (Undo, build 257)."""
        name = str(row.get("name", "")).strip()[:200]
        if not name:
            raise ValueError("empty")
        cols = [r[1] for r in self.db.execute("PRAGMA table_info(leads)").fetchall()]
        vals = {c: row.get(c) for c in cols if c in row}
        vals["name"] = name
        vals["status"] = vals.get("status") if vals.get("status") in ("new", "contacted", "replied", "won", "lost") \
            else "new"
        vals["created"] = float(vals.get("created") or _now())
        vals["updated"] = float(vals.get("updated") or _now())
        vals["note"] = str(vals.get("note") or "")[:5000]
        if not (str(vals.get("id", "")).isdigit() and not self.lead(int(vals["id"]))):
            vals.pop("id", None)
        keys = list(vals)
        new_id = self._insert(f"INSERT INTO leads({', '.join(keys)}) VALUES ({', '.join('?' * len(keys))})",
                            *[vals[k] for k in keys])
        if "id" in vals:  # Undo brings the job's costs back with it (build 342)
            self.db.execute("UPDATE expenses SET lead_id=? WHERE lead_id=?", (new_id, -int(vals["id"])))
        else:
            self.db.execute("UPDATE expenses SET lead_id=NULL WHERE lead_id=?", (-new_id,))
        return new_id

    def lead_counts(self) -> dict[str, int]:
        """How many leads sit at each stage — for the pipeline summary."""
        rows = self._all("SELECT status, COUNT(*) AS n FROM leads GROUP BY status")
        counts = {s: 0 for s in LEAD_STATUSES}
        for r in rows:
            if r["status"] in counts:
                counts[r["status"]] = r["n"]
        return counts

    # ---- settings (small key/value, e.g. the owner's business profile) ----
    def set_setting(self, key: str, value: str) -> None:
        self.db.execute("INSERT INTO settings(key, value) VALUES (?,?) "
                        "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))

    def get_setting(self, key: str, default: str = "") -> str:
        row = self._one("SELECT value FROM settings WHERE key=?", key)
        return row["value"] if row else default
