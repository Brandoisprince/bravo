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
