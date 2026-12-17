"""Fleet: several PCs, one phone. And a shared brain: weak PCs think with a strong PC's GPU.

Pairing: every BRAVO shows a *fleet code* (its address + its private key, encoded). Paste
another PC's code into your hub and the hub can show and control that PC; paste the code
of a PC with a good graphics card into "use another PC's brain" and this PC thinks with it.
A fleet code is a full key to that PC's BRAVO: share it only between your own machines.

The shared brain goes through BRAVO's own authenticated server (/ollama/... on the strong
PC), never by exposing Ollama itself to the network: Ollama has no password.
"""
from __future__ import annotations

import base64
import json
import socket
import threading
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from .config import Settings


def make_code(url: str, key: str) -> str:
    raw = json.dumps({"u": url.rstrip("/"), "k": key}, separators=(",", ":")).encode()
    return "BRAVO-" + base64.urlsafe_b64encode(raw).decode().rstrip("=")


def read_code(code: str) -> tuple[str, str]:
    code = "".join(code.split())
    if not code.startswith("BRAVO-"):
        raise ValueError("That isn't a BRAVO fleet code (they start with BRAVO-).")
    body = code[6:]
    try:
        d = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
        url, key = str(d["u"]), str(d["k"])
    except Exception as e:  # noqa: BLE001
        raise ValueError("That fleet code is damaged: copy it again.") from e
    if not url.startswith("http://") and not url.startswith("https://"):
        raise ValueError("That fleet code has a bad address.")
    return url, key


def machine_name() -> str:
    return socket.gethostname() or "this PC"


def call(url: str, key: str, path: str, body: dict | None = None, timeout: float = 8) -> Any:
    req = urllib.request.Request(url.rstrip("/") + path, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"X-Bravo-Key": key, "Content-Type": "application/json"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # home network: no proxy
    with opener.open(req, timeout=timeout) as r:
        return json.loads(r.read())


# ------------------------------------------------------------------ registry ----
def _path(settings: Settings) -> Path:
    return settings.home / "fleet.json"


def nodes(settings: Settings) -> list[dict]:
    p = _path(settings)
    try:
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []
    except json.JSONDecodeError:
        return []


def _save(settings: Settings, items: list[dict]) -> None:
    _path(settings).write_text(json.dumps(items, indent=2), encoding="utf-8")


def add(settings: Settings, code: str) -> dict:
    url, key = read_code(code)
    try:
        st = call(url, key, "/api/state", timeout=6)
        hello = call(url, key, "/api/fleet/hello", timeout=6)
    except urllib.error.HTTPError as e:
        raise ValueError("That PC said the key is wrong: copy its fleet code again.") from e
    except Exception as e:  # noqa: BLE001
        raise ValueError(f"Couldn't reach that PC ({url}). Is BRAVO running there, on the same Wi-Fi?") from e
    node = {"name": hello.get("name") or url, "url": url, "key": key, "build": st.get("build")}
    items = [n for n in nodes(settings) if n["url"] != url] + [node]
    _save(settings, items)
    return node


def remove(settings: Settings, url: str) -> None:
    _save(settings, [n for n in nodes(settings) if n["url"] != url])


def find(settings: Settings, url: str) -> dict:
    for n in nodes(settings):
        if n["url"] == url:
            return n
    raise ValueError("That PC isn't in your fleet.")


def overview(settings: Settings) -> list[dict]:
    """Every paired PC with live stats, fetched in parallel (an offline PC doesn't slow the rest)."""
    out: list[dict] = []

    def one(n: dict) -> None:
        item = {"name": n["name"], "url": n["url"], "online": False}
        try:
            item["pc"] = call(n["url"], n["key"], "/api/pc", timeout=5)
            item["online"] = True
        except Exception:  # noqa: BLE001
            pass
        out.append(item)
    threads = [threading.Thread(target=one, args=(n,)) for n in nodes(settings)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(7)
    return sorted(out, key=lambda x: x["name"])
