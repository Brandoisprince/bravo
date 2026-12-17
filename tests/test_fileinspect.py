"""The safe file inspector: real type from bytes, hash, and disguise flags. Read-only, never runs."""
import hashlib

from bravo import fileinspect
from tests.test_web import web  # noqa: F401  (reuse the live-server fixture)


def test_detects_real_type_and_hash(tmp_path):
    f = tmp_path / "photo.png"
    f.write_bytes(b"\x89PNG\r\n\x1a\n" + b"rest of the image")
    r = fileinspect.inspect_file(str(f))
    assert r["ok"] and r["real_type"] == "PNG image" and not r["risky"] and not r["is_program"]
    assert r["sha256"] == hashlib.sha256(f.read_bytes()).hexdigest()


def test_flags_an_executable_disguised_as_a_pdf(tmp_path):
    f = tmp_path / "invoice.pdf"            # name says PDF...
    f.write_bytes(b"MZ\x90\x00" + b"\x00" * 64)  # ...bytes say Windows program
    r = fileinspect.inspect_file(str(f))
    assert r["risky"] and r["is_program"]
    assert any("really a Windows program" in m for m in r["flags"])


def test_flags_double_extension(tmp_path):
    f = tmp_path / "invoice.pdf.exe"
    f.write_bytes(b"MZ" + b"\x00" * 10)
    r = fileinspect.inspect_file(str(f))
    assert r["risky"] and any("Double extension" in m for m in r["flags"])


def test_a_real_program_is_flagged_but_not_disguised(tmp_path):
    f = tmp_path / "setup.exe"
    f.write_bytes(b"MZ" + b"\x00" * 10)
    r = fileinspect.inspect_file(str(f))
    assert r["is_program"] and not r["risky"]   # honest .exe: a program, but not disguised
    assert "runs code" in r["verdict"].lower()


def test_missing_file_and_folder(tmp_path):
    assert fileinspect.inspect_file(str(tmp_path / "nope"))["ok"] is False
    assert fileinspect.inspect_file(str(tmp_path))["ok"] is False   # a folder


def test_inspect_route(web, tmp_path):
    f = tmp_path / "doc.pdf"
    f.write_bytes(b"%PDF-1.7 hello")
    r = web("/api/inspect", {"path": str(f)})
    assert r["ok"] and r["real_type"] == "PDF document"
    assert web("/api/inspect", {"path": ""})["ok"] is False
