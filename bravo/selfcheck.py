"""Static analysis: BRAVO checks its own code (and code its engineer writes) for risky patterns.

Rules work on Python's syntax tree (not text search), so comments and strings don't trigger
them. Each finding has a rule id, severity, file:line and the fix. Run on BRAVO itself in the
test suite, so a risky change can't ship unnoticed.
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

RULES = {
    "B1": ("high", "subprocess with shell=True", "pass a list of arguments, never a shell string"),
    "B2": ("high", "eval()/exec() on dynamic input", "parse the data (json, ast.literal_eval) instead"),
    "B3": ("high", "pickle/marshal load", "only load data you created; prefer json"),
    "B4": ("high", "TLS certificate checks switched off", "keep verification on; fix the CA bundle instead"),
    "B5": ("medium", "yaml.load without SafeLoader", "use yaml.safe_load"),
    "B6": ("medium", "os.system()", "use subprocess.run([...]) without a shell"),
    "B7": ("medium", "tempfile.mktemp() (race condition)", "use tempfile.mkstemp() or NamedTemporaryFile"),
    "B8": ("high", "hard-coded secret", "load secrets from the vault or the environment"),
    "B9": ("medium", "weak hash for security (md5/sha1)", "use sha256 or better (fine for non-security checksums)"),
    "B10": ("medium", "random module used for secrets", "use the secrets module"),
}
SECRET = re.compile(r"(sk-ant-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY)")


def _name(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return _name(node.value) + "." + node.attr
    return ""


def check_source(src: str, filename: str = "<code>") -> list[dict]:
    """A line ending in  # selfcheck: allow B1 <reason>  is an accepted, documented exception."""
    out: list[dict] = []
    lines = src.splitlines()

    def hit(rule: str, node: ast.AST) -> None:
        ln = getattr(node, "lineno", 0)
        if 0 < ln <= len(lines) and re.search(rf"selfcheck: allow {rule}\b.{{8,}}", lines[ln - 1]):
            return  # accepted on purpose, with a written reason
        sev, what, fix = RULES[rule]
        out.append({"rule": rule, "severity": sev, "what": what, "fix": fix, "file": filename,
                    "line": getattr(node, "lineno", 0)})
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        return [{"rule": "B0", "severity": "low", "what": f"doesn't parse: {e.msg}", "fix": "", "file": filename,
                 "line": e.lineno or 0}]
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            fn = _name(node.func)
            kw = {k.arg: k.value for k in node.keywords if k.arg}
            if fn.startswith("subprocess.") and isinstance(kw.get("shell"), ast.Constant) and kw["shell"].value is True:
                hit("B1", node)
            if fn in ("eval", "exec") and node.args and not isinstance(node.args[0], ast.Constant):
                hit("B2", node)
            if fn in ("pickle.load", "pickle.loads", "marshal.load", "marshal.loads"):
                hit("B3", node)
            if fn in ("ssl._create_unverified_context",) or (
                    isinstance(kw.get("verify"), ast.Constant) and kw["verify"].value is False):
                hit("B4", node)
            if fn == "yaml.load" and "Loader" not in kw:
                hit("B5", node)
            if fn == "os.system":
                hit("B6", node)
            if fn == "tempfile.mktemp":
                hit("B7", node)
            if fn in ("hashlib.md5", "hashlib.sha1") and not (
                    isinstance(kw.get("usedforsecurity"), ast.Constant) and kw["usedforsecurity"].value is False):
                hit("B9", node)
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and SECRET.search(node.value):
            hit("B8", node)
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call) and _name(node.value.func).startswith("random."):
            targets = " ".join(_name(t) for t in node.targets).lower()
            if any(w in targets for w in ("token", "secret", "password", "key", "nonce", "salt")):
                hit("B10", node)
    return out


def check_tree(root: Path, skip: tuple[str, ...] = (".venv", "__pycache__", ".git", "dist", "node_modules")) -> list[dict]:
    found: list[dict] = []
    for p in sorted(Path(root).rglob("*.py")):
        if any(part in skip for part in p.parts):
            continue
        found += check_source(p.read_text(encoding="utf-8", errors="replace"), str(p.relative_to(root)))
    return found


def report(found: list[dict]) -> str:
    if not found:
        return "✅ Static analysis: no risky patterns found."
    order = {"high": 0, "medium": 1, "low": 2}
    lines = [f"{'❌' if f['severity'] == 'high' else '⚠️'} {f['rule']} {f['what']} at {f['file']}:{f['line']}"
             + (f"\n   Fix: {f['fix']}" if f["fix"] else "") for f in sorted(found, key=lambda f: order[f["severity"]])]
    return f"Static analysis: {len(found)} finding(s)\n" + "\n".join(lines)
