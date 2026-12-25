"""Is this file safe to open? A read-only inspector for a non-technical owner.

Looks at a file's real type from its first bytes (magic numbers), hashes it, and flags the classic
tricks used to disguise malware as a harmless document: an executable wearing a .pdf name, or a
double extension like invoice.pdf.exe. It NEVER runs the file and NEVER changes it — it only reads.

This is a defensive aid, not a verdict: it can't tell a clean PDF from a booby-trapped one. When in
doubt, don't open it.
"""
from __future__ import annotations

from . import plainerr as _plainerr
import hashlib
import os
from pathlib import Path

# first-bytes signatures -> a friendly type name
_MAGIC: list[tuple[bytes, str]] = [
    (b"MZ", "Windows program (.exe/.dll)"),
    (b"\x7fELF", "Linux program"),
    (b"%PDF", "PDF document"),
    (b"PK\x03\x04", "Zip / Office document"),
    (b"\x89PNG\r\n\x1a\n", "PNG image"),
    (b"\xff\xd8\xff", "JPEG image"),
    (b"GIF87a", "GIF image"),
    (b"GIF89a", "GIF image"),
    (b"%!PS", "PostScript"),
    (b"\x1f\x8b", "Gzip archive"),
    (b"Rar!\x1a\x07", "RAR archive"),
    (b"7z\xbc\xaf\x27\x1c", "7-Zip archive"),
    (b"\xca\xfe\xba\xbe", "Java/Mach-O binary"),
    (b"\xd0\xcf\x11\xe0", "Old Office document (.doc/.xls)"),
]
# extensions that MEAN "this runs code when opened/double-clicked"
_EXECUTABLE_EXTS = {".exe", ".dll", ".scr", ".com", ".bat", ".cmd", ".ps1", ".vbs", ".js",
                    ".jse", ".wsf", ".msi", ".jar", ".reg", ".lnk", ".hta", ".sh", ".app"}
# which real types are programs
_PROGRAM_KINDS = {"Windows program (.exe/.dll)", "Linux program", "Java/Mach-O binary"}


def _kind_from_bytes(head: bytes) -> str:
    for sig, name in _MAGIC:
        if head.startswith(sig):
            return name
    return "unknown / plain data"


def _sha256(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def inspect_file(path: str) -> dict:
    """Read-only report on a file: real type, hash, and any disguise flags. Never executes it."""
    p = Path(path).expanduser()
    if not p.exists():
        return {"ok": False, "message": "No file at that path."}
    if p.is_dir():
        return {"ok": False, "message": "That's a folder, not a file."}
    try:
        with p.open("rb") as f:
            head = f.read(16)
        size = p.stat().st_size
        digest = _sha256(p)
    except OSError as e:
        return {"ok": False, "message": f"Couldn't read it: {_plainerr.why(e)}"}

    name = p.name
    ext = p.suffix.lower()
    kind = _kind_from_bytes(head)
    # the visible extension(s): double extension like invoice.pdf.exe is a classic disguise
    parts = name.lower().split(".")
    double_exe = len(parts) >= 3 and ("." + parts[-1]) in _EXECUTABLE_EXTS and parts[-2] in (
        "pdf", "doc", "docx", "jpg", "jpeg", "png", "txt", "xls", "xlsx", "zip", "mp4")
    is_program = kind in _PROGRAM_KINDS or ext in _EXECUTABLE_EXTS
    # real type is a program but it's dressed up as a document
    disguised = kind in _PROGRAM_KINDS and ext not in _EXECUTABLE_EXTS and ext != ""

    flags: list[str] = []
    if disguised:
        flags.append(f"⚠️ This is really a {kind} but its name ends in '{ext}'. That's how malware "
                     "hides. Don't open it unless you are certain where it came from.")
    if double_exe:
        flags.append("⚠️ Double extension (e.g. 'invoice.pdf.exe') — a common disguise. Treat as risky.")
    if is_program and not flags:
        flags.append("This is a program: it runs code when opened. Only open programs you trust.")

    risky = bool(disguised or double_exe)
    verdict = ("⚠️ Looks risky — don't open unless you're sure." if risky
               else "Runs code — open only if you trust it." if is_program
               else "Looks like an ordinary file. (This isn't a virus scan.)")

    return {"ok": True, "name": name, "size": size, "ext": ext or "(none)",
            "real_type": kind, "sha256": digest, "is_program": is_program,
            "risky": risky, "flags": flags, "verdict": verdict}
