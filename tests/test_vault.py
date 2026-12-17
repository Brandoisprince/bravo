"""The vault: encryption at rest, backups, recovery, rotation, least privilege."""
import json
import sqlite3
from pathlib import Path

import pytest

from bravo import fleet, persona, store as store_mod, vault
from bravo.config import Settings, set_env_value
from bravo.store import Store
from bravo.tools import ToolContext, read_file
from bravo.web import private_channel

ABOUT = "I like straight talk and building things. (test fixture, not a real person)"


def make_pc(tmp_path, name="pc"):
    s = Settings(home=tmp_path / name / "data", sandbox="subprocess")
    s.ensure_dirs()
    s.env_path = tmp_path / name / ".env"
    s.env_path.write_text("BRAVO_BRAIN=auto\nANTHROPIC_API_KEY=sk-test-secret-123\n", encoding="utf-8")
    persona.save_owner_context(s, ABOUT)
    persona.save_owner_context(s, ABOUT + " v2")  # leaves a backup of v1
    (s.home / "fleet.json").write_text(json.dumps([{"name": "lap", "url": "http://10.0.0.2:8765", "key": "FLEETKEY"}]))
    st = Store(s.db_path)
    st.remember("fact", "Favourite tool", "a soldering iron and patience")
    st.db.close()
    return s


def restart(s):
    """What a BRAVO restart does: forget everything in memory, unlock from the keyring."""
    vault._ACTIVE[0] = None
    store_mod.DB_KEYS.clear()
    return vault.unlock(s)


def test_primitives_detect_tampering():
    k, kid = b"k" * 32, b"\x01\x02\x03\x04"
    for alg in (vault.ALG_XCHACHA, vault.ALG_AESGCM):
        blob = vault.seal(k, b"hello", b"file:a", alg, kid)
        assert vault.unseal(k, blob, b"file:a") == b"hello" and b"hello" not in blob
        with pytest.raises(vault.VaultError):
            vault.unseal(k, blob, b"file:b")  # moved to another file name
        with pytest.raises(vault.VaultError):
            vault.unseal(b"x" * 32, blob, b"file:a")  # wrong key
        bad = bytearray(blob)
        bad[-1] ^= 1
        with pytest.raises(vault.VaultError):
            vault.unseal(k, bytes(bad), b"file:a")
        bad = bytearray(blob)
        bad[5] ^= 1  # header (key id) is authenticated too
        with pytest.raises(vault.VaultError):
            vault.unseal(k, bytes(bad), b"file:a")
    assert vault.subkey(k, "files") != vault.subkey(k, "sqlcipher")


def test_recovery_codes():
    c = vault.new_code()
    assert len(vault.normalize(c)) == 24 and all(ch in vault.ALPHABET for ch in vault.normalize(c))
    assert vault.normalize(c.lower().replace("-", " ")) == vault.normalize(c)
    assert vault.new_code() != c


def test_setup_encrypts_everything_private_and_keeps_it_working(tmp_path):
    s = make_pc(tmp_path)
    r = vault.setup(s, s.env_path)
    code = r["code"]
    assert r["pq"] and r["backup_files"] >= 3 and "ANTHROPIC_API_KEY" in r["secrets"]
    assert set(r["files"]) >= {"owner_context.md", "fleet.json"}
    # plaintext is gone, encrypted twins exist, nothing readable on disk
    home = s.home
    assert not (home / "owner_context.md").exists() and (home / "owner_context.md.enc").exists()
    assert not list((home / "persona-backups").glob("owner-*.md"))
    for f in home.rglob("*.enc"):
        raw = f.read_bytes()
        assert b"straight talk" not in raw and b"FLEETKEY" not in raw and b"sk-test" not in raw
    assert "sk-test" not in s.env_path.read_text() and "BRAVO_BRAIN=auto" in s.env_path.read_text()
    # keys live outside the data folder, and never contain the recovery code
    kr = vault.keyring_path()
    assert home not in kr.parents and vault.normalize(code) not in kr.read_text()
    assert repr(vault.active()).startswith("<Vault ") and "dek" not in repr(vault.active())
    # still works
    assert persona.owner_context(s).endswith("v2")
    assert fleet.nodes(s)[0]["key"] == "FLEETKEY"
    set_env_value(s.env_path, "ANTHROPIC_API_KEY", "sk-test-new-456")
    assert "sk-test-new" not in s.env_path.read_text()
    # the database is converted at the next start
    assert vault.status()["db"] == "pending"
    assert sqlite3.connect(str(s.db_path)).execute("select count(*) from memory").fetchone()[0] >= 1
    restart(s)
    assert vault.status()["db"] == "encrypted"
    assert not s.db_path.read_bytes().startswith(b"SQLite format 3")
    with pytest.raises(sqlite3.DatabaseError):
        sqlite3.connect(str(s.db_path)).execute("select count(*) from memory").fetchone()
    st = Store(s.db_path)
    assert st.recall("soldering")[0]["title"] == "Favourite tool"  # full-text search still works
    st.remember("fact", "after", "written encrypted")
    import os
    assert os.environ["ANTHROPIC_API_KEY"] == "sk-test-new-456"
    assert vault.mark_recovery_tested(code) and vault.status()["recovery_tested"]
    with pytest.raises(vault.VaultError):
        vault.mark_recovery_tested("AAAA-BBBB-CCCC-DDDD-EEEE-FFFF")
    with pytest.raises(vault.VaultError):
        vault.setup(s, s.env_path)  # never twice


def test_backup_drill_tamper_and_truncation(tmp_path):
    s = make_pc(tmp_path)
    code = vault.setup(s, s.env_path)["code"]
    restart(s)
    b = vault.backup(s)
    info = vault.verify_backup(b, code)
    assert info["pq"] and any(n.endswith("bravo.db") for n in info["names"])
    assert b"straight talk" not in b.read_bytes() and b"soldering" not in b.read_bytes()
    with pytest.raises(vault.VaultError):
        vault.verify_backup(b, vault.new_code())
    raw = b.read_bytes()
    bad = bytearray(raw)
    bad[-20] ^= 1
    (tmp_path / "bad.bravo").write_bytes(bytes(bad))
    with pytest.raises(vault.VaultError):
        vault.verify_backup(tmp_path / "bad.bravo", code)
    (tmp_path / "cut.bravo").write_bytes(raw[:-30])
    with pytest.raises(Exception):
        vault.verify_backup(tmp_path / "cut.bravo", code)


def test_disaster_recovery_on_a_new_pc(tmp_path, monkeypatch):
    s = make_pc(tmp_path, "old")
    code = vault.setup(s, s.env_path)["code"]
    restart(s)
    Store(s.db_path).remember("fact", "Before the disaster", "the laptop fell in a lake")
    b = vault.backup(s)
    # a brand-new PC: other keyring, empty BRAVO folder, only the file and the paper code
    monkeypatch.setenv("BRAVO_KEYRING_DIR", str(tmp_path / "new-keys"))
    vault._ACTIVE[0] = None
    store_mod.DB_KEYS.clear()
    new = Settings(home=tmp_path / "new" / "data", sandbox="subprocess")
    new.ensure_dirs()
    (new.home / "leftover.txt").write_text("keep me")
    assert "Restored" in vault.restore(b, code, new)
    assert persona.owner_context(new).endswith("v2")
    assert fleet.nodes(new)[0]["key"] == "FLEETKEY"
    assert Store(new.db_path).recall("lake")[0]["title"] == "Before the disaster"
    aside = [p for p in (tmp_path / "new").iterdir() if p.name.startswith("data-before-restore")]
    assert aside and (aside[0] / "leftover.txt").read_text() == "keep me"  # moved, never deleted
    restart(new)  # and it keeps working after a restart on the new PC
    assert Store(new.db_path).recall("lake")


def test_key_rotation(tmp_path):
    s = make_pc(tmp_path)
    old_code = vault.setup(s, s.env_path)["code"]
    restart(s)
    old_backup = vault.backup(s)
    r = vault.rotate(s)
    new_code = r["code"]
    assert new_code != old_code and Path(r["backup_before"]).exists()
    with pytest.raises(vault.VaultError):
        vault.mark_recovery_tested(old_code)
    assert vault.mark_recovery_tested(new_code)
    assert persona.owner_context(s).endswith("v2") and fleet.nodes(s)[0]["key"] == "FLEETKEY"
    with pytest.raises(vault.VaultError):
        vault.backup(s)  # must restart first: the database still has the old key
    restart(s)  # the database is re-keyed on start
    assert vault.status()["db"] == "encrypted"
    assert Store(s.db_path).recall("soldering")
    assert vault.verify_backup(vault.backup(s), new_code)["files"] >= 3
    assert vault.verify_backup(old_backup, old_code)["files"] >= 3  # old backups need the old code


def test_device_protection_is_pluggable(tmp_path, monkeypatch):
    """Windows uses DPAPI; here a stand-in proves the wrapped key is what's stored, not the key."""
    monkeypatch.setitem(vault.DEVICE, "fake", (lambda b: b"W" + b[::-1], lambda b: b[1:][::-1], "test wrap"))
    monkeypatch.setenv("BRAVO_VAULT_DEVICE", "fake")
    s = make_pc(tmp_path)
    vault.setup(s, s.env_path)
    ring = vault.load_keyring()
    assert ring["device"]["method"] == "fake"
    assert vault.unb64(ring["device"]["blob"])[:1] == b"W"
    assert persona.owner_context(restart(s) and s).endswith("v2")


def test_vault_off_means_nothing_changes(tmp_path):
    s = make_pc(tmp_path)
    assert vault.status()["enabled"] is False and vault.unlock(s) is None
    assert (s.home / "owner_context.md").exists() and "sk-test" in s.env_path.read_text()


def test_agents_cannot_reach_the_keys(tmp_path, settings, store):
    s = make_pc(tmp_path)
    vault.setup(s, s.env_path)
    ctx = ToolContext(settings, store, None, "engineer", lambda *a: True)
    for target in (str(vault.keyring_path()), "../../keyring/keyring.json", str(s.home / "secrets.enc")):
        try:
            out = read_file(ctx, {"path": target})
        except Exception:  # noqa: BLE001 - refused outright is fine too
            continue
        assert "recovery" not in out and "device" not in out


def test_codes_only_travel_privately():
    assert private_channel("127.0.0.1") and private_channel("::1")
    assert private_channel("100.101.102.103") and private_channel("::ffff:127.0.0.1")
    assert not private_channel("192.168.1.50") and not private_channel("10.0.0.7")


def test_phone_flow(tmp_path, monkeypatch):
    from bravo import web
    from tests.test_fleet import _pc
    restarts = []
    monkeypatch.setattr(web, "restart_bravo", lambda ref, popen=None: restarts.append(1))
    srv, base, key, call, s = _pc(tmp_path, "phone")
    try:
        assert call("/api/vault")["enabled"] is False and call("/api/vault")["private_channel"]
        r = call("/api/vault/setup", {})
        assert r["code"] and r["pq"]
        assert "doesn't match" in call("/api/vault/confirm", {"code": "WRONG"})["message"]
        assert call("/api/vault/confirm", {"code": r["code"]})["message"].startswith("✓") and restarts
        assert call("/api/vault/backup", {})["message"].startswith("✓")
        assert "drill passed" in call("/api/vault/verify", {"code": r["code"]})["message"]
        v = call("/api/vault")
        assert v["enabled"] and v["backups"] and v["recovery_tested"]
        checks = call("/api/security")["checks"]
        assert any(c["name"] == "BRAVO encryption" and c["level"] == "ok" for c in checks)
    finally:
        srv.shutdown()
