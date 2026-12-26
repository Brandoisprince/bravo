"""Plain words for why something didn't answer — the owner never sees "(OSError)" or "(gaierror)" (build 254)."""
from __future__ import annotations

import socket


def why(e: BaseException) -> str:
    """A short reason a non-technical person can act on, e.g. "it timed out"."""
    n, text = type(e).__name__, str(e).lower()
    if isinstance(e, (TimeoutError, socket.timeout)) or "timed out" in text or "timeout" in n.lower():
        return "it timed out"
    if isinstance(e, ConnectionRefusedError) or "refused" in text:
        return "the connection was refused"
    if isinstance(e, socket.gaierror) or "name or service not known" in text or "getaddrinfo" in text \
            or "nodename" in text:
        return "that address couldn't be found"
    if isinstance(e, (ConnectionResetError, ConnectionAbortedError)) or "reset" in text:
        return "the connection dropped"
    if isinstance(e, PermissionError) or "permission" in text or "access is denied" in text:
        return "Windows blocked access"
    if isinstance(e, FileNotFoundError):
        return "the file isn't there"
    if "unreachable" in text or "no route" in text:
        return "it isn't reachable from this network"
    if "ssl" in n.lower() or "certificate" in text:
        return "a security certificate problem"
    if isinstance(e, (ValueError, KeyError)) or "json" in n.lower():
        return "it sent back something unexpected"
    return "it didn't answer"


def http_words(status: int) -> str:
    """A device/website's HTTP answer in plain words — "Home Assistant answered 401" means nothing to the owner
    (build 290)."""
    try:
        s = int(status)
    except (TypeError, ValueError):
        return "it sent back an answer I didn't expect"
    if s == 401:
        return "it said the login or token is wrong or expired"
    if s == 403:
        return "it said BRAVO isn't allowed to do that"
    if s == 404:
        return "it couldn't find that — the address may be wrong, or the device was removed"
    if s in (408, 504):
        return "it timed out"
    if s == 429:
        return "it's getting too many requests — try again in a minute"
    if 500 <= s < 600:
        return "it had a problem of its own — try again in a minute (restarting it usually fixes this)"
    if 400 <= s < 500:
        return "it didn't accept the request"
    return "it sent back an answer I didn't expect"
