"""Saved money documents — estimates, invoices, ads, proposals — kept as plain files on the PC
so the owner has a paper trail they can open, print, and keep, instead of losing them in chat.
"""
from __future__ import annotations

import re
import time
from pathlib import Path

from .config import Settings


def _slug(s: str) -> str:
    s = re.sub(r"[^A-Za-z0-9]+", "-", (s or "").strip()).strip("-").lower()
    return s[:40] or "document"


def save_document(settings: Settings, kind: str, text: str, title: str = "") -> Path:
    """Write a deliverable to the owner's Documents folder. Returns the file path."""
    folder = settings.documents
    folder.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y-%m-%d_%H%M%S")
    name = f"{stamp}_{_slug(title or kind)}.txt"
    path = folder / name
    path.write_text((text or "").strip() + "\n", encoding="utf-8")
    return path


def list_documents(settings: Settings, limit: int = 50) -> list[dict]:
    """Recent saved documents, newest first: name, when (epoch), size, full path."""
    folder = settings.documents
    if not folder.exists():
        return []
    files = sorted(folder.glob("*.txt"), key=lambda p: p.stat().st_mtime, reverse=True)
    out = []
    for p in files[:limit]:
        st = p.stat()
        out.append({"name": p.name, "when": st.st_mtime, "size": st.st_size, "path": str(p)})
    return out
