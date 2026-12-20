"""Release gate: the phone page's script must parse as ES2017 (Safari on iOS 11+).

Newer syntax (regex lookbehind, ?., ??, ||= …) makes older iPhones throw a SyntaxError on the
WHOLE script — the owner just sees a blank white page. Uses the acorn parser (cached under
~/.cache/bravo-acorn). If node/npm aren't available it warns and passes, so it never blocks a
machine that can't run it.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
ES = 2017
CACHE = Path(os.environ.get("BRAVO_ACORN_DIR", Path.home() / ".cache" / "bravo-acorn"))


def acorn_dir() -> Path | None:
    if (CACHE / "node_modules" / "acorn").is_dir():
        return CACHE
    if not shutil.which("npm"):
        return None
    CACHE.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(["npm", "install", "--prefix", str(CACHE), "acorn@8", "--silent", "--no-audit",
                        "--no-fund"], capture_output=True, text=True, timeout=180)
    return CACHE if r.returncode == 0 and (CACHE / "node_modules" / "acorn").is_dir() else None


def check(script: str) -> str:
    """'' if it parses as ES2017, else the error. Raises RuntimeError if the checker can't run."""
    d = acorn_dir() if shutil.which("node") else None
    if d is None:
        raise RuntimeError("node/acorn not available")
    js = ("const a=require(%s);const s=require('fs').readFileSync(0,'utf8');"
          "try{a.parse(s,{ecmaVersion:%d,sourceType:'script'});}catch(e){console.log(e.message);process.exit(3);}"
          % (json.dumps(str(d / "node_modules" / "acorn")), ES))
    r = subprocess.run(["node", "-e", js], input=script, capture_output=True, text=True, timeout=60)
    return "" if r.returncode == 0 else (r.stdout.strip() or r.stderr.strip() or "parse failed")


def main() -> int:
    from bravo import web
    script = re.search(r"<script>(.*?)</script>", web.PAGE, re.S).group(1)
    try:
        err = check(script)
    except RuntimeError as e:
        print(f"⚠  phone-page syntax check skipped ({e})")
        return 0
    if err:
        print(f"✗ phone page uses syntax older iPhones can't run (needs ES{ES}): {err}")
        return 1
    print(f"✓ phone page script parses as ES{ES} (iOS 11+)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
