"""A stable home address for BRAVO: http://bravo.local:8765 — works even when the router gives
the PC a new 192.168… number (which silently breaks a saved home-screen icon).

Minimal multicast-DNS responder (RFC 6762), stdlib only, home network only: it answers ONE name
("bravo.local", A record = this PC's home-network address) to devices on the same Wi-Fi. iPhones
look .local names up this way. It never sends anything except answers to that one name; if the
port can't be opened it quietly does nothing.
"""
from __future__ import annotations

import socket
import struct
import threading
from typing import Callable

NAME = "bravo.local"
GROUP, PORT = "224.0.0.251", 5353
TTL = 120


def _read_name(pkt: bytes, i: int, depth: int = 0) -> tuple[str, int]:
    labels = []
    while True:
        if i >= len(pkt) or depth > 10:
            raise ValueError("bad name")
        n = pkt[i]
        if n == 0:
            return ".".join(labels), i + 1
        if n & 0xC0 == 0xC0:  # compression pointer
            if i + 1 >= len(pkt):
                raise ValueError("bad pointer")
            ptr = ((n & 0x3F) << 8) | pkt[i + 1]
            rest, _ = _read_name(pkt, ptr, depth + 1)
            labels.append(rest)
            return ".".join(x for x in labels if x), i + 2
        labels.append(pkt[i + 1:i + 1 + n].decode("utf-8", "replace"))
        i += 1 + n


def questions(pkt: bytes) -> list[tuple[str, int, bool]]:
    """[(name, qtype, unicast_wanted)] from a DNS query; [] for answers or junk."""
    try:
        if len(pkt) < 12:
            return []
        _id, flags, qd = struct.unpack(">HHH", pkt[:6])
        if flags & 0x8000:  # a response, not a question
            return []
        out, i = [], 12
        for _ in range(min(qd, 32)):
            name, i = _read_name(pkt, i)
            qtype, qclass = struct.unpack(">HH", pkt[i:i + 4])
            i += 4
            out.append((name.lower().rstrip("."), qtype, bool(qclass & 0x8000)))
        return out
    except (ValueError, struct.error):
        return []


def _encode(name: str) -> bytes:
    return b"".join(bytes([len(p)]) + p.encode() for p in name.split(".")) + b"\0"


def answer(ip: str, qid: int = 0) -> bytes:
    """An mDNS response: NAME → ip (A record, cache-flush)."""
    rr = _encode(NAME) + struct.pack(">HHIH", 1, 0x8001, TTL, 4) + socket.inet_aton(ip)
    return struct.pack(">HHHHHH", qid, 0x8400, 0, 1, 0, 0) + rr


def wants_us(pkt: bytes) -> bool | None:
    """None if the packet doesn't ask for NAME; else whether a unicast reply was requested."""
    hits = [q for q in questions(pkt) if q[0] == NAME and q[1] in (1, 255)]
    if not hits:
        return None
    return any(u for _, _, u in hits)


def start(get_ip: Callable[[], str]) -> bool:
    """Answer bravo.local on the home network in the background. Never raises."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        if hasattr(socket, "SO_REUSEPORT"):
            try:
                s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
            except OSError:
                pass
        s.bind(("", PORT))
        ip = get_ip()
        # Wi-Fi may not be up yet at start-up (127.0.0.1): then join on the default interface
        iface = ip if ip and not ip.startswith("127.") else "0.0.0.0"
        s.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP,
                     socket.inet_aton(GROUP) + socket.inet_aton(iface))
        s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 255)
    except OSError:
        return False

    def loop() -> None:
        while True:
            try:
                pkt, src = s.recvfrom(9000)
                want = wants_us(pkt)
                if want is None:
                    continue
                ip_now = get_ip()
                if not ip_now or ip_now.startswith("127."):
                    continue
                if src[1] != PORT:  # one-shot query (legacy): answer the asker directly, same id
                    s.sendto(answer(ip_now, struct.unpack(">H", pkt[:2])[0]), src)
                elif want:
                    s.sendto(answer(ip_now), src)
                else:
                    s.sendto(answer(ip_now), (GROUP, PORT))
            except Exception:  # noqa: BLE001 — never take BRAVO down over a stray packet
                continue
    threading.Thread(target=loop, daemon=True).start()
    return True
