"""BRAVO's vault: encryption at rest, encrypted backups, key rotation and recovery.

Design (full threat model: docs/BRAVO_CRYPTO_ARCHITECTURE.md). No home-made cryptography:
every primitive comes from libsodium (PyNaCl) or pyca/cryptography.

Keys
- One random 256-bit data key (DEK). Purpose subkeys come from HKDF-SHA256(DEK, purpose), so
  files, app secrets and the database never share a key.
- The DEK lives in a *keyring* outside BRAVO's data folder (%LOCALAPPDATA%/BRAVO-keys), never
  in the data it protects, never in prompts, logs or memory rows.
- Device slot: the DEK wrapped by Windows DPAPI (tied to the owner's Windows login). On other
  systems: a 0600 key file (weaker; said so in the status).
- Recovery slot: the root secret (DEK + backup secret keys) wrapped with AES-256-GCM under a key
  from Argon2id(recovery code). The code (~118 bits, shown once, written on paper) is never stored.

Data
- Files (About me, fleet keys, persona backups): XChaCha20-Poly1305 (192-bit random nonces),
  bound to their file name as associated data.
- App secrets (API keys, the borrowed-brain key): AES-256-GCM.
- Memory database: SQLCipher (AES-256, per-page HMAC), keyed with a DEK subkey.
- Backups: libsodium secretstream (XChaCha20-Poly1305, chunked, truncation-proof) under a fresh
  random key per backup. That key is wrapped with a *hybrid* KEM: X25519 + ML-KEM-768, both
  shared secrets fed through HKDF, so a backup stays safe unless BOTH are broken. Each backup
  carries the recovery slot, so a new PC needs only the backup file and the recovery code.
"""
from __future__ import annotations

import base64
import io
import json
import os
import secrets
import shutil
import sqlite3
import stat
import struct
import tarfile
import time
from pathlib import Path
from typing import Any, Callable

MAGIC = b"BRV1"
ALG_XCHACHA, ALG_AESGCM = 1, 2
BACKUP_MAGIC = b"BRVBAK1\n"
CHUNK = 1 << 20
ALPHABET = "ABCDEFGHJKMNPQRSTVWXYZ23456789"  # no 0/O, 1/I/L, U: easy to write and read back
CODE_LEN = 24  # 24 × log2(30) ≈ 118 bits
SECRET_NAMES = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "BRAVO_OLLAMA_KEY", "BRAVO_HA_TOKEN",
                "BRAVO_GOOGLE_PLACES_KEY")
PRIVATE_FILES = ("owner_context.md", "fleet.json")  # migrated into .enc on setup
SKIP_IN_BACKUP = {"backups", "__pycache__"}


class VaultError(Exception):
    pass


def b64(b: bytes) -> str:
    return base64.b64encode(b).decode()


def unb64(s: str) -> bytes:
    return base64.b64decode(s)


# ------------------------------------------------------------------ where keys live ----
def keyring_dir() -> Path:
    if os.environ.get("BRAVO_KEYRING_DIR"):
        return Path(os.environ["BRAVO_KEYRING_DIR"])
    if os.name == "nt":
        return Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")) / "BRAVO-keys"
    return Path.home() / ".local" / "share" / "bravo-keys"


def keyring_path() -> Path:
    return keyring_dir() / "keyring.json"


def backups_dir(settings: Any) -> Path:
    d = os.environ.get("BRAVO_BACKUP_DIR")
    return Path(d) if d else Path(settings.home).parent / "BRAVO-backups"


def _write_private(path: Path, data: bytes) -> None:
    """Atomic write, owner-only permissions where the OS supports them."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(data)
    try:
        os.chmod(tmp, stat.S_IRUSR | stat.S_IWUSR)
    except OSError:
        pass
    os.replace(tmp, path)


# ------------------------------------------------------------------ device protection ----
def _dpapi(data: bytes, protect: bool) -> bytes:
    """Windows DPAPI (CryptProtectData), user scope, no UI. Tied to the owner's Windows login."""
    import ctypes
    from ctypes import wintypes

    class BLOB(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    keep: list = []  # the buffers must outlive the call: BLOB only holds a pointer

    def blob(b: bytes) -> BLOB:
        buf = ctypes.create_string_buffer(b, len(b))
        keep.append(buf)
        return BLOB(len(b), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char)))
    crypt32, kernel32 = ctypes.windll.crypt32, ctypes.windll.kernel32  # type: ignore[attr-defined]
    entropy, inp, out = blob(b"BRAVO vault v1"), blob(data), BLOB()
    kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    fn = crypt32.CryptProtectData if protect else crypt32.CryptUnprotectData
    desc = ctypes.c_wchar_p("BRAVO vault") if protect else None
    if not fn(ctypes.byref(inp), desc, ctypes.byref(entropy), None, None, 0x1, ctypes.byref(out)):
        raise VaultError(f"Windows DPAPI failed (error {ctypes.GetLastError()})")
    try:
        return ctypes.string_at(out.pbData, out.cbData)
    finally:
        kernel32.LocalFree(ctypes.cast(out.pbData, ctypes.c_void_p))


DEVICE: dict[str, tuple[Callable[[bytes], bytes], Callable[[bytes], bytes], str]] = {
    "dpapi": (lambda b: _dpapi(b, True), lambda b: _dpapi(b, False),
              "Windows DPAPI: only your Windows account on this PC can unlock it"),
    "file": (lambda b: b, lambda b: b,
             "key file with owner-only permissions (no OS protection on this system)"),
}


def device_method() -> str:
    return os.environ.get("BRAVO_VAULT_DEVICE") or ("dpapi" if os.name == "nt" else "file")


# ------------------------------------------------------------------ primitives ----
def subkey(dek: bytes, purpose: str) -> bytes:
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=None,
                info=b"BRAVO v1 " + purpose.encode()).derive(dek)


def _aesgcm(key: bytes) -> Any:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    return AESGCM(key)


def seal(key: bytes, data: bytes, aad: bytes, alg: int, key_id: bytes) -> bytes:
    """MAGIC | alg | key_id(4) | nonce | ciphertext+tag. The header is authenticated too."""
    from nacl import bindings as nb
    if alg == ALG_XCHACHA:
        nonce = secrets.token_bytes(24)
        head = MAGIC + bytes([alg]) + key_id + nonce
        return head + nb.crypto_aead_xchacha20poly1305_ietf_encrypt(data, head + aad, nonce, key)
    nonce = secrets.token_bytes(12)
    head = MAGIC + bytes([alg]) + key_id + nonce
    return head + _aesgcm(key).encrypt(nonce, data, head + aad)


def unseal(key: bytes, blob: bytes, aad: bytes) -> bytes:
    from nacl import bindings as nb
    if blob[:4] != MAGIC:
        raise VaultError("not a BRAVO-encrypted file")
    alg = blob[4]
    n = 24 if alg == ALG_XCHACHA else 12
    head, ct = blob[:9 + n], blob[9 + n:]
    try:
        if alg == ALG_XCHACHA:
            return nb.crypto_aead_xchacha20poly1305_ietf_decrypt(ct, head + aad, head[9:], key)
        return _aesgcm(key).decrypt(head[9:], ct, head + aad)
    except Exception as e:  # noqa: BLE001 - wrong key or tampered: same answer, no detail leak
        raise VaultError("can't decrypt: wrong key, or the file was changed") from e


def kdf_params() -> tuple[int, int]:
    import nacl.pwhash
    if os.environ.get("BRAVO_KDF_FAST"):  # tests only
        return nacl.pwhash.argon2id.OPSLIMIT_MIN, nacl.pwhash.argon2id.MEMLIMIT_MIN
    return nacl.pwhash.argon2id.OPSLIMIT_MODERATE, nacl.pwhash.argon2id.MEMLIMIT_MODERATE  # 3 passes, 256 MiB


def argon2id(code: str, salt: bytes, ops: int, mem: int) -> bytes:
    import nacl.pwhash
    return nacl.pwhash.argon2id.kdf(32, normalize(code).encode(), salt, opslimit=ops, memlimit=mem)


def new_code() -> str:
    raw = "".join(secrets.choice(ALPHABET) for _ in range(CODE_LEN))
    return "-".join(raw[i:i + 4] for i in range(0, CODE_LEN, 4))


def normalize(code: str) -> str:
    return "".join(c for c in code.upper() if c.isalnum())


def pq_available() -> bool:
    try:
        from cryptography.hazmat.primitives.asymmetric.mlkem import MLKEM768PrivateKey
        MLKEM768PrivateKey.generate()
        return True
    except Exception:  # noqa: BLE001
        return False


# ------------------------------------------------------------------ hybrid KEM (backups) ----
def _hybrid_encap(pub: dict) -> tuple[bytes, dict]:
    from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
    eph = X25519PrivateKey.generate()
    epk = eph.public_key().public_bytes_raw()
    ss1 = eph.exchange(X25519PublicKey.from_public_bytes(unb64(pub["x25519"])))
    ss2, kem_ct = b"", b""
    if pub.get("mlkem768"):
        from cryptography.hazmat.primitives.asymmetric.mlkem import MLKEM768PublicKey
        ss2, kem_ct = MLKEM768PublicKey.from_public_bytes(unb64(pub["mlkem768"])).encapsulate()
    return _combine(ss1, ss2, epk, kem_ct, pub), {"x25519_epk": b64(epk), "mlkem768_ct": b64(kem_ct) if kem_ct else None}


def _hybrid_decap(root: dict, pub: dict, kem: dict) -> bytes:
    from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
    epk = unb64(kem["x25519_epk"])
    ss1 = X25519PrivateKey.from_private_bytes(root["x25519_sk"]).exchange(X25519PublicKey.from_public_bytes(epk))
    ss2, kem_ct = b"", b""
    if kem.get("mlkem768_ct"):
        from cryptography.hazmat.primitives.asymmetric.mlkem import MLKEM768PrivateKey
        if not root.get("mlkem_seed"):
            raise VaultError("this backup needs the post-quantum key, which this recovery code doesn't have")
        kem_ct = unb64(kem["mlkem768_ct"])
        ss2 = MLKEM768PrivateKey.from_seed_bytes(root["mlkem_seed"]).decapsulate(kem_ct)
    return _combine(ss1, ss2, epk, kem_ct, pub)


def _combine(ss1: bytes, ss2: bytes, epk: bytes, kem_ct: bytes, pub: dict) -> bytes:
    """Hybrid combiner: HKDF over both shared secrets, bound to every public value used."""
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF
    ctx = b"|".join([b"BRAVO backup hybrid KEM v1 (X25519+ML-KEM-768)", epk, kem_ct,
                     unb64(pub["x25519"]), unb64(pub["mlkem768"]) if pub.get("mlkem768") else b""])
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=ctx).derive(ss1 + ss2)


# ------------------------------------------------------------------ the keyring ----
def _root_bytes(root: dict) -> bytes:
    return json.dumps({k: b64(v) if v else None for k, v in root.items()}).encode()


def _root_from(raw: bytes) -> dict:
    return {k: unb64(v) if v else None for k, v in json.loads(raw).items()}


def _recovery_slot(root: dict, code: str, key_id: bytes) -> dict:
    ops, mem = kdf_params()
    salt = secrets.token_bytes(16)
    kek = argon2id(code, salt, ops, mem)
    blob = seal(kek, _root_bytes(root), b"BRAVO recovery slot v1", ALG_AESGCM, key_id)
    return {"kdf": "argon2id13", "ops": ops, "mem": mem, "salt": b64(salt), "blob": b64(blob)}


def open_recovery_slot(slot: dict, code: str) -> dict:
    kek = argon2id(code, unb64(slot["salt"]), int(slot["ops"]), int(slot["mem"]))
    try:
        return _root_from(unseal(kek, unb64(slot["blob"]), b"BRAVO recovery slot v1"))
    except VaultError as e:
        raise VaultError("That recovery code doesn't match.") from e


def _new_root() -> tuple[dict, dict]:
    from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
    x = X25519PrivateKey.generate()
    root = {"dek": secrets.token_bytes(32), "x25519_sk": x.private_bytes_raw(), "mlkem_seed": None}
    pub = {"x25519": b64(x.public_key().public_bytes_raw()), "mlkem768": None}
    if pq_available():
        from cryptography.hazmat.primitives.asymmetric.mlkem import MLKEM768PrivateKey
        k = MLKEM768PrivateKey.generate()
        root["mlkem_seed"] = k.private_bytes_raw()
        pub["mlkem768"] = b64(k.public_key().public_bytes_raw())
    return root, pub


def _make_keyring(root: dict, pub: dict, code: str, method: str) -> dict:
    key_id = secrets.token_bytes(4)
    wrap, unwrap, _ = DEVICE[method]
    ring = {"v": 1, "key_id": key_id.hex(), "created": time.time(), "device": {"method": method, "blob": b64(wrap(root["dek"]))},
            "recovery": _recovery_slot(root, code, key_id), "backup_pub": pub, "db": "plain", "recovery_tested": 0}
    # prove both ways in work BEFORE anything is saved or encrypted
    if unwrap(unb64(ring["device"]["blob"])) != root["dek"] or open_recovery_slot(ring["recovery"], code)["dek"] != root["dek"]:
        raise VaultError("key self-test failed: nothing was changed")
    return ring


def load_keyring() -> dict | None:
    p = keyring_path()
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def save_keyring(ring: dict) -> None:
    _write_private(keyring_path(), json.dumps(ring, indent=1).encode())


# ------------------------------------------------------------------ the unlocked vault ----
class Vault:
    def __init__(self, dek: bytes, ring: dict, home: Path | None = None):
        self._dek, self.ring, self.home = dek, ring, home
        self.key_id = bytes.fromhex(ring["key_id"])

    def __repr__(self) -> str:  # never print a key, even by accident
        return f"<Vault {self.ring['key_id']}>"

    def file_seal(self, name: str, data: bytes) -> bytes:
        return seal(subkey(self._dek, "files"), data, b"file:" + name.encode(), ALG_XCHACHA, self.key_id)

    def file_open(self, name: str, blob: bytes) -> bytes:
        return unseal(subkey(self._dek, "files"), blob, b"file:" + name.encode())

    def app_seal(self, data: bytes) -> bytes:
        return seal(subkey(self._dek, "app secrets"), data, b"secrets", ALG_AESGCM, self.key_id)

    def app_open(self, blob: bytes) -> bytes:
        return unseal(subkey(self._dek, "app secrets"), blob, b"secrets")

    def db_key(self) -> str:
        return subkey(self._dek, "sqlcipher").hex()


_ACTIVE: list[Vault | None] = [None]


def active() -> Vault | None:
    return _ACTIVE[0]


def unlock(settings: Any = None) -> Vault | None:
    """At start: open the keyring with this PC's protection, load secrets, finish pending DB work."""
    ring = load_keyring()
    if not ring:
        _ACTIVE[0] = None
        return None
    _, unwrap, _ = DEVICE[ring["device"]["method"]]
    v = Vault(unwrap(unb64(ring["device"]["blob"])), ring, Path(settings.home) if settings is not None else None)
    _ACTIVE[0] = v
    if settings is not None:
        _load_secrets(v)
        _db_finish(settings, v)
    return v


def status() -> dict:
    ring = load_keyring()
    if not ring:
        return {"enabled": False, "pq": pq_available()}
    return {"enabled": True, "key_id": ring["key_id"], "created": ring["created"], "method": ring["device"]["method"],
            "method_text": DEVICE[ring["device"]["method"]][2], "db": ring.get("db"),
            "pq": bool(ring["backup_pub"].get("mlkem768")), "recovery_tested": ring.get("recovery_tested", 0),
            "keyring": str(keyring_path())}


# ------------------------------------------------------------------ private files ----
def read_private(path: Path) -> str | None:
    """A private file's text: from its .enc twin when encrypted, else the plain file."""
    enc = path.with_name(path.name + ".enc")
    v = active()
    if enc.exists():
        if not v:
            raise VaultError(f"{path.name} is encrypted and the vault is locked")
        return v.file_open(path.name, enc.read_bytes()).decode("utf-8")
    return path.read_text(encoding="utf-8") if path.exists() else None


def write_private(path: Path, text: str) -> None:
    v = active()
    if v:
        _write_private(path.with_name(path.name + ".enc"), v.file_seal(path.name, text.encode("utf-8")))
        path.unlink(missing_ok=True)
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def private_exists(path: Path) -> bool:
    return path.exists() or path.with_name(path.name + ".enc").exists()


# ------------------------------------------------------------------ app secrets ----
def _read_secrets(v: Vault) -> dict:
    p = v.home / "secrets.enc" if v.home else None
    return json.loads(v.app_open(p.read_bytes())) if p and p.exists() else {}


def _load_secrets(v: Vault) -> None:
    for k, val in _read_secrets(v).items():
        if val:
            os.environ[k] = val
        else:
            os.environ.pop(k, None)


def set_secret(name: str, value: str) -> bool:
    """Store an API key encrypted (True), or False when the vault is off (caller uses .env)."""
    v = active()
    if not v or not v.home or name not in SECRET_NAMES:
        return False
    data = _read_secrets(v)
    data[name] = value
    _write_private(v.home / "secrets.enc", v.app_seal(json.dumps(data).encode()))
    if value:
        os.environ[name] = value
    else:
        os.environ.pop(name, None)
    return True


def _strip_env(env_path: Path, names: tuple[str, ...]) -> dict:
    """Remove secret lines from .env; return what was there."""
    if not env_path or not env_path.exists():
        return {}
    found, keep = {}, []
    for line in env_path.read_text(encoding="utf-8-sig").splitlines():
        k = line.split("=", 1)[0].strip()
        if k in names and "=" in line:
            found[k] = line.split("=", 1)[1].strip().strip('"').strip("'")
        else:
            keep.append(line)
    env_path.write_text("\n".join(keep) + "\n", encoding="utf-8")
    return found


# ------------------------------------------------------------------ the database ----
def _db_finish(settings: Any, v: Vault) -> None:
    """Pending database work runs at start, before anything else opens the database."""
    from . import store as store_mod
    db = Path(settings.db_path)
    state = v.ring.get("db", "plain")
    if state in ("pending", "rekey") and db.exists():
        if state == "pending":
            try:
                _cipher()
            except ImportError:  # SQLCipher missing: keep running on the plain database, try next start
                return
            encrypt_db(db, v.db_key())
        else:
            old = DEVICE[v.ring["device"]["method"]][1](unb64(v.ring["db_old"]))
            rekey_db(db, subkey(old, "sqlcipher").hex(), v.db_key())
            v.ring.pop("db_old", None)
        v.ring["db"] = "encrypted"
        save_keyring(v.ring)
    elif state == "pending":  # no database yet: it will be created encrypted
        v.ring["db"] = "encrypted"
        save_keyring(v.ring)
    if v.ring.get("db") == "encrypted":
        store_mod.DB_KEYS[str(db.resolve())] = v.db_key()


def _cipher() -> Any:
    from sqlcipher3 import dbapi2
    return dbapi2


def encrypt_db(db: Path, hexkey: str) -> None:
    """Plain SQLite → SQLCipher (sqlcipher_export), keeping the plain copy only until it's verified."""
    sq = _cipher()
    src = sqlite3.connect(str(db))
    src.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    src.close()
    out = db.with_name(db.name + ".encrypting")
    out.unlink(missing_ok=True)
    c = sq.connect(str(db))
    safe = str(out).replace("'", "''")  # a Windows user folder can contain an apostrophe
    c.execute(f"ATTACH DATABASE '{safe}' AS enc KEY \"x'{hexkey}'\"")
    c.execute("SELECT sqlcipher_export('enc')")
    c.execute("DETACH DATABASE enc")
    c.close()
    t = sq.connect(str(out))
    t.execute(f"PRAGMA key=\"x'{hexkey}'\"")
    t.execute("SELECT count(*) FROM sqlite_master").fetchone()  # proves the key opens it
    t.close()
    for suffix in ("-wal", "-shm"):
        Path(str(db) + suffix).unlink(missing_ok=True)
    os.replace(out, db)


def rekey_db(db: Path, old_hex: str, new_hex: str) -> None:
    sq = _cipher()
    c = sq.connect(str(db))
    c.execute(f"PRAGMA key=\"x'{old_hex}'\"")
    c.execute("PRAGMA journal_mode=DELETE")
    c.execute(f"PRAGMA rekey=\"x'{new_hex}'\"")
    c.close()


def _db_snapshot(db: Path) -> bytes:
    """A consistent copy of the database file as stored (still encrypted when it's SQLCipher)."""
    from . import store as store_mod
    key = store_mod.DB_KEYS.get(str(db.resolve()))
    tmp = db.with_name(db.name + ".snapshot")
    tmp.unlink(missing_ok=True)
    mod = _cipher() if key else sqlite3
    src, dst = mod.connect(str(db)), mod.connect(str(tmp))
    if key:
        for c in (src, dst):
            c.execute(f"PRAGMA key=\"x'{key}'\"")
    src.backup(dst)
    src.close()
    dst.close()
    try:
        return tmp.read_bytes()
    finally:
        tmp.unlink(missing_ok=True)


# ------------------------------------------------------------------ backups ----
def backup(settings: Any, dest: Path | None = None) -> Path:
    """Encrypted backup of BRAVO's data folder. Restorable on any PC with the recovery code."""
    from nacl import bindings as nb
    ring = load_keyring()
    if not ring:
        raise VaultError("Turn on encryption first.")
    if ring.get("db") == "rekey":
        raise VaultError("Restart BRAVO first: it finishes the key change on start.")
    home, db = Path(settings.home), Path(settings.db_path)
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tar:
        for p in sorted(home.rglob("*")):
            rel = p.relative_to(home)
            if p.is_dir() or rel.parts[0] in SKIP_IN_BACKUP or p.name.endswith((".tmp", ".snapshot", "-wal", "-shm")):
                continue
            if p == db:
                data = _db_snapshot(db)
                info = tarfile.TarInfo(str(rel).replace("\\", "/"))
                info.size, info.mtime = len(data), int(time.time())
                tar.addfile(info, io.BytesIO(data))
            else:
                tar.add(str(p), arcname=str(rel).replace("\\", "/"))
    bk = secrets.token_bytes(32)
    kek, kem = _hybrid_encap(ring["backup_pub"])
    key_id = bytes.fromhex(ring["key_id"])
    header = json.dumps({"v": 1, "key_id": ring["key_id"], "created": time.time(), "db": ring.get("db"),
                         "cipher": "secretstream-xchacha20poly1305", "kem": kem, "pq": bool(kem["mlkem768_ct"]),
                         "wrapped": b64(seal(kek, bk, b"BRAVO backup key", ALG_AESGCM, key_id)),
                         "recovery": ring["recovery"]}).encode()
    dest = dest or backups_dir(settings)
    dest.mkdir(parents=True, exist_ok=True)
    stem = f"BRAVO-backup-{time.strftime('%Y%m%d-%H%M%S')}-{ring['key_id']}"
    out, n = dest / f"{stem}.bravo", 2
    while out.exists():  # never overwrite an existing backup
        out, n = dest / f"{stem}-{n}.bravo", n + 1
    state = nb.crypto_secretstream_xchacha20poly1305_state()
    sheader = nb.crypto_secretstream_xchacha20poly1305_init_push(state, bk)
    raw = buf.getvalue()
    tmp = out.with_name(out.name + ".tmp")
    with open(tmp, "wb") as f:
        f.write(BACKUP_MAGIC + struct.pack(">I", len(header)) + header + sheader)
        chunks = [raw[i:i + CHUNK] for i in range(0, len(raw), CHUNK)] or [b""]
        for i, chunk in enumerate(chunks):
            last = i == len(chunks) - 1
            tag = nb.crypto_secretstream_xchacha20poly1305_TAG_FINAL if last else 0
            ct = nb.crypto_secretstream_xchacha20poly1305_push(state, chunk, header if i == 0 else None, tag)
            f.write(struct.pack(">I", len(ct)) + ct)
    os.replace(tmp, out)
    return out


def _read_backup(path: Path, code: str) -> tuple[dict, dict, bytes]:
    from nacl import bindings as nb
    data = path.read_bytes()
    if not data.startswith(BACKUP_MAGIC):
        raise VaultError("Not a BRAVO backup file.")
    pos = len(BACKUP_MAGIC)
    (hlen,) = struct.unpack(">I", data[pos:pos + 4])
    header_raw = data[pos + 4:pos + 4 + hlen]
    header = json.loads(header_raw)
    pos += 4 + hlen
    root = open_recovery_slot(header["recovery"], code)
    pub = _pub_from_root(root)
    kek = _hybrid_decap(root, pub, header["kem"])
    bk = unseal(kek, unb64(header["wrapped"]), b"BRAVO backup key")
    state = nb.crypto_secretstream_xchacha20poly1305_state()
    nb.crypto_secretstream_xchacha20poly1305_init_pull(state, data[pos:pos + 24], bk)
    pos += 24
    out, first, final = io.BytesIO(), True, False
    while pos < len(data):
        (n,) = struct.unpack(">I", data[pos:pos + 4])
        try:
            msg, tag = nb.crypto_secretstream_xchacha20poly1305_pull(state, data[pos + 4:pos + 4 + n],
                                                                     header_raw if first else None)
        except Exception as e:  # noqa: BLE001
            raise VaultError("The backup was changed or damaged.") from e
        out.write(msg)
        pos, first = pos + 4 + n, False
        final = tag == nb.crypto_secretstream_xchacha20poly1305_TAG_FINAL
    if not final:
        raise VaultError("The backup is cut short (incomplete copy).")
    return header, root, out.getvalue()


def _pub_from_root(root: dict) -> dict:
    from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
    pub = {"x25519": b64(X25519PrivateKey.from_private_bytes(root["x25519_sk"]).public_key().public_bytes_raw()),
           "mlkem768": None}
    if root.get("mlkem_seed"):
        from cryptography.hazmat.primitives.asymmetric.mlkem import MLKEM768PrivateKey
        pub["mlkem768"] = b64(MLKEM768PrivateKey.from_seed_bytes(root["mlkem_seed"]).public_key().public_bytes_raw())
    return pub


def verify_backup(path: Path, code: str) -> dict:
    """The recovery drill: fully decrypt a backup in memory with the code, write nothing."""
    header, root, raw = _read_backup(path, code)
    with tarfile.open(fileobj=io.BytesIO(raw)) as tar:
        names = tar.getnames()
    ring = load_keyring()
    if ring and ring["key_id"] == header["key_id"]:
        ring["recovery_tested"] = time.time()
        save_keyring(ring)
    return {"files": len(names), "names": names, "created": header["created"], "pq": header["pq"]}


def restore(path: Path, code: str, settings: Any) -> str:
    """Disaster recovery on this (or a new) PC: rebuild keys from the code, restore the data.
    The current data folder, if any, is moved aside, never deleted."""
    header, root, raw = _read_backup(path, code)
    home = Path(settings.home)
    if home.exists() and any(home.iterdir()):
        aside = home.with_name(home.name + "-before-restore-" + time.strftime("%Y%m%d-%H%M%S"))
        shutil.move(str(home), str(aside))
    home.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(raw)) as tar:
        for m in tar.getmembers():  # no absolute paths, no "..", files only
            if m.isfile() and not m.name.startswith("/") and ".." not in Path(m.name).parts:
                target = home / m.name
                target.parent.mkdir(parents=True, exist_ok=True)
                with tar.extractfile(m) as src:  # type: ignore[union-attr]
                    target.write_bytes(src.read())
    method = device_method()
    ring = {"v": 1, "key_id": header["key_id"], "created": time.time(),
            "device": {"method": method, "blob": b64(DEVICE[method][0](root["dek"]))},
            "recovery": header["recovery"], "backup_pub": _pub_from_root(root),
            "db": "encrypted" if header.get("db") in ("encrypted", "rekey") else "pending", "recovery_tested": time.time()}
    if keyring_path().exists():
        shutil.copy(keyring_path(), keyring_path().with_name(f"keyring-before-restore-{int(time.time())}.json"))
    save_keyring(ring)
    unlock(settings)
    return f"Restored {len(raw) // 1024} KB from {path.name}. BRAVO's keys were rebuilt for this PC."


# ------------------------------------------------------------------ setup & rotation ----
def setup(settings: Any, env_path: Path | None = None) -> dict:
    """Turn encryption on. Returns the recovery code: shown once, never stored."""
    if load_keyring():
        raise VaultError("Encryption is already on.")
    _cipher()  # SQLCipher must be installed before we promise an encrypted database
    root, pub = _new_root()
    code = new_code()
    ring = _make_keyring(root, pub, code, device_method())
    save_keyring(ring)
    v = Vault(root["dek"], ring, Path(settings.home))
    _ACTIVE[0] = v
    # 1) back up everything first (encrypted), and prove the code restores it
    bk = backup(settings)
    check = verify_backup(bk, code)
    # 2) only then encrypt the private files and secrets
    moved = _migrate_files(settings, v)
    found = _strip_env(env_path, SECRET_NAMES) if env_path else {}
    for k, val in found.items():
        set_secret(k, val)
    # 3) the database is converted at the next start (nothing else may have it open)
    ring["db"] = "pending"
    save_keyring(ring)
    return {"code": code, "backup": str(bk), "backup_files": check["files"], "files": moved,
            "secrets": sorted(found), "pq": bool(pub["mlkem768"]), "method": DEVICE[ring["device"]["method"]][2]}


def _migrate_files(settings: Any, v: Vault) -> list[str]:
    home, moved = Path(settings.home), []
    targets = [home / n for n in PRIVATE_FILES] + sorted((home / "persona-backups").glob("owner-*.md"))
    for p in targets:
        if p.exists():
            text = p.read_text(encoding="utf-8")
            _write_private(p.with_name(p.name + ".enc"), v.file_seal(p.name, text.encode("utf-8")))
            if v.file_open(p.name, p.with_name(p.name + ".enc").read_bytes()).decode("utf-8") != text:
                raise VaultError(f"verify failed for {p.name}: plain file kept")
            p.unlink()
            moved.append(p.name)
    return moved


def rotate(settings: Any) -> dict:
    """New keys and a new recovery code. Backs up first (with the OLD keys: keep the old code
    until a new backup exists). Files and secrets are re-encrypted now; the database at next start."""
    ring, v = load_keyring(), active()
    if not ring or not v:
        raise VaultError("Encryption isn't on.")
    first = backup(settings)
    home = Path(settings.home)
    plain = {p: v.file_open(p.name[:-4], p.read_bytes()) for p in home.rglob("*.enc") if p.name != "secrets.enc"}
    sec = _read_secrets(v)
    root, pub = _new_root()
    code = new_code()
    new = _make_keyring(root, pub, code, ring["device"]["method"])
    new["db_old"], new["db"] = ring["device"]["blob"], ("rekey" if ring.get("db") == "encrypted" else ring.get("db", "plain"))
    nv = Vault(root["dek"], new, home)
    shutil.copy(keyring_path(), keyring_path().with_name(f"keyring-retired-{ring['key_id']}.json"))
    for p, data in plain.items():
        _write_private(p, nv.file_seal(p.name[:-4], data))
    _write_private(home / "secrets.enc", nv.app_seal(json.dumps(sec).encode())) if sec else None
    save_keyring(new)
    _ACTIVE[0] = nv
    return {"code": code, "backup_before": str(first), "files": len(plain)}


def mark_recovery_tested(code: str) -> bool:
    """Check a recovery code against the live keyring (no backup needed)."""
    ring = load_keyring()
    if not ring:
        raise VaultError("Encryption isn't on.")
    open_recovery_slot(ring["recovery"], code)
    ring["recovery_tested"] = time.time()
    save_keyring(ring)
    return True
