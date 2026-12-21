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
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from .config import Settings

_LOCK = threading.Lock()


def make_code(url: str, key: str, alt: str = "") -> str:
    """alt: the PC's Tailscale address (encrypted, works away from home), tried first."""
    d = {"u": url.rstrip("/"), "k": key}
    if alt:
        d["a"] = alt.rstrip("/")
    raw = json.dumps(d, separators=(",", ":")).encode()
    return "BRAVO-" + base64.urlsafe_b64encode(raw).decode().rstrip("=")


def candidates(code: str) -> tuple[list[str], str]:
    """Addresses to try for a code (Tailscale first), and its key."""
    url, key = read_code(code)
    body = "".join(code.split())[6:]
    alt = str(json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4))).get("a", ""))
    ok = alt.startswith("http://") or alt.startswith("https://")
    return ([alt] if ok else []) + [url], key


def first_reachable(urls: list[str], key: str, path: str = "/api/fleet/hello") -> tuple[str, Any]:
    last: Exception = ValueError("no address")
    for u in urls:
        try:
            return u, call(u, key, path, timeout=6)
        except urllib.error.HTTPError:
            raise
        except Exception as e:  # noqa: BLE001
            last = e
    raise last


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
    """Paired PCs. Their keys are full keys to those PCs, so the file is encrypted when the vault is on."""
    from . import vault
    try:
        text = vault.read_private(_path(settings))
        return json.loads(text) if text else []
    except (json.JSONDecodeError, vault.VaultError):
        return []


def _save(settings: Settings, items: list[dict]) -> None:
    from . import vault
    vault.write_private(_path(settings), json.dumps(items, indent=2))


def add(settings: Settings, code: str) -> dict:
    urls, key = candidates(code)
    url = urls[-1]
    try:
        used, st = first_reachable(urls, key, "/api/state")
        hello = call(used, key, "/api/fleet/hello", timeout=6)
    except urllib.error.HTTPError as e:
        raise ValueError("That PC said no: copy its full fleet code again (a brain-only code can't control a PC).") from e
    except Exception as e:  # noqa: BLE001
        raise ValueError("Couldn't reach that PC. Is it on, with BRAVO running, on the same Wi-Fi or on Tailscale?") from e
    node = {"name": hello.get("name") or url, "url": url, "key": key, "build": st.get("build"),
            "alt": urls[0] if len(urls) > 1 else "", "last_seen": time.time()}
    items = [n for n in nodes(settings) if n["url"] != url] + [node]
    _save(settings, items)
    return node


def remove(settings: Settings, url: str) -> None:
    _save(settings, [n for n in nodes(settings) if n["url"] != url])


def call_node(n: dict, path: str, body: dict | None = None, timeout: float = 8) -> Any:
    """Talk to a fleet PC: Tailscale address first (encrypted, works anywhere), then home Wi-Fi."""
    urls = [u for u in (n.get("alt"), n["url"]) if u]
    last: Exception = ValueError("no address")
    for u in urls:
        try:
            return call(u, n["key"], path, body, timeout=timeout)
        except urllib.error.HTTPError:
            raise
        except Exception as e:  # noqa: BLE001
            last = e
    raise last


def find(settings: Settings, url: str) -> dict:
    for n in nodes(settings):
        if n["url"] == url:
            return n
    raise ValueError("That PC isn't in your fleet.")


def overview(settings: Settings) -> list[dict]:
    """Every paired PC with live stats, fetched in parallel (an offline PC doesn't slow the rest)."""
    out: list[dict] = []

    def one(n: dict) -> None:
        item = {"name": n["name"], "url": n["url"], "online": False, "last_seen": n.get("last_seen", 0)}
        for attempt in (1, 2):
            t0 = time.time()
            try:
                item["pc"] = call_node(n, "/api/pc", timeout=5)
                item["online"] = True
                item["last_seen"] = n["last_seen"] = time.time()
                break
            except urllib.error.HTTPError:
                break  # it answered (with a no) — that's not a blip
            except Exception:  # noqa: BLE001
                # a quick failure (connection dropped/reset — a Wi-Fi blip, a busy PC) gets one more try;
                # a slow timeout doesn't, so a page of PCs never hangs past its budget
                if attempt == 2 or time.time() - t0 > 2:
                    break
                time.sleep(0.4)
        out.append(item)
    items = nodes(settings)
    threads = [threading.Thread(target=one, args=(n,)) for n in items]
    for t in threads:
        t.start()
    for t in threads:
        t.join(12)
    if any(o["online"] for o in out):
        with _LOCK:
            seen = {n["url"]: n.get("last_seen", 0) for n in items}
            fresh = nodes(settings)
            for n in fresh:
                n["last_seen"] = max(n.get("last_seen", 0), seen.get(n["url"], 0))
            _save(settings, fresh)
    return sorted(out, key=lambda x: x["name"])
