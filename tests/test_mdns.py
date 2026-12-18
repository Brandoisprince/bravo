"""bravo.local responder: parses mDNS questions, answers only its own name."""
import socket
import struct

from bravo import mdns


def query(name, qtype=1, unicast=False, qid=0):
    q = b"".join(bytes([len(p)]) + p.encode() for p in name.split(".")) + b"\0"
    return struct.pack(">HHHHHH", qid, 0, 1, 0, 0, 0) + q + struct.pack(">HH", qtype, 0x8001 if unicast else 1)


def test_questions_and_wants_us():
    assert mdns.questions(query("BRAVO.local")) == [("bravo.local", 1, False)]
    assert mdns.wants_us(query("bravo.local")) is False
    assert mdns.wants_us(query("bravo.local", unicast=True)) is True
    assert mdns.wants_us(query("bravo.local", qtype=255)) is False
    assert mdns.wants_us(query("other.local")) is None
    assert mdns.wants_us(query("bravo.local", qtype=28)) is None   # AAAA: not ours
    assert mdns.wants_us(b"junk") is None
    assert mdns.wants_us(b"\x00" * 12 + b"\xc0\x0c") is None           # self-pointer loop
    resp = bytearray(query("bravo.local")); resp[2] |= 0x80               # a response, not a question
    assert mdns.wants_us(bytes(resp)) is None


def test_compressed_names():
    pkt = query("x.local") + b""
    # second question: "bravo" + pointer to "local" at offset 12+2
    pkt = bytearray(pkt); pkt[5] = 2
    pkt += b"\x05bravo\xc0\x0e" + struct.pack(">HH", 1, 1)
    assert ("bravo.local", 1, False) in mdns.questions(bytes(pkt))


def test_answer_packet():
    a = mdns.answer("192.168.0.219", qid=7)
    qid, flags, qd, an = struct.unpack(">HHHH", a[:8])
    assert (qid, flags, qd, an) == (7, 0x8400, 0, 1)
    assert a.endswith(socket.inet_aton("192.168.0.219"))
    name, i = mdns._read_name(a, 12)
    assert name == "bravo.local"
    assert struct.unpack(">HHIH", a[i:i + 10]) == (1, 0x8001, mdns.TTL, 4)
