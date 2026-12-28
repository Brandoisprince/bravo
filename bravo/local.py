"""The free local brain: an open model running on the owner's own graphics card
through Ollama (https://ollama.com). No API key, no bill, works offline.

`OllamaLLM` speaks the same shape as the Claude responses the agents already
understand (text + tool_use blocks), so every agent, tool and approval works
unchanged. `pick()` decides which brain a job uses; `setup()` installs Ollama
and downloads the model when the owner taps the button on the phone.

Local models are smaller than Claude: expect simpler plans and more mistakes.
Web search is a Claude server tool, so the local brain works without it.
"""
from __future__ import annotations

import functools
import itertools
import json
import os
import shutil
import subprocess
import time
import urllib.request
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Callable

from .config import NO_WINDOW, Settings, has_credentials
from .llm import LLM, AnthropicLLM
from .store import Store

OLLAMA_SETUP_URL = "https://ollama.com/download/OllamaSetup.exe"
DEFAULT_LOCAL_MODEL = "qwen3:8b"  # ~5 GB; good at tools; fits an 8 GB RTX card
SIZE_GB = {"qwen3:8b": 5, "qwen3:14b": 9, "qwen3:30b": 19}
# Ollama Cloud: huge models run on Ollama's servers (needs the free Ollama account signed in
# on the PC, has usage limits, prompts leave the PC). Override with BRAVO_CLOUD_MODEL.
DEFAULT_CLOUD_MODEL = "gpt-oss:120b-cloud"


KEEP_ALIVE = "30m"  # keep the model loaded on the graphics card between messages (fast replies)


def warm_up() -> bool:
    """Load the model onto the graphics card ahead of the first message (an empty request does that)."""
    if is_cloud(local_model()) or not local_ready():
        return False
    try:
        with _req("/api/generate", {"model": local_model(), "keep_alive": KEEP_ALIVE}, timeout=300):
            return True
    except Exception:  # noqa: BLE001
        return False


def cloud_model() -> str:
    return os.environ.get("BRAVO_CLOUD_MODEL", "").strip() or DEFAULT_CLOUD_MODEL


def is_cloud(model: str) -> bool:
    return model.endswith("-cloud") or model.endswith(":cloud")


def engine_url() -> str:
    """This PC's own Ollama (what the shared-brain door forwards to)."""
    return os.environ.get("BRAVO_OLLAMA_LOCAL", "http://127.0.0.1:11434").rstrip("/")


def remote_brain() -> bool:
    return "/ollama" in os.environ.get("BRAVO_OLLAMA_URL", "")


def ollama_url() -> str:
    return os.environ.get("BRAVO_OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")


# (min graphics memory in MB, model): the strongest model that fits the card
SIZES = [(20000, "qwen3:30b"), (11000, "qwen3:14b"), (0, DEFAULT_LOCAL_MODEL)]


@functools.lru_cache(maxsize=1)
def gpu() -> tuple[str, int]:
    """(name, memory MB) of the NVIDIA card, or ("", 0) if none/unknown."""
    exe = shutil.which("nvidia-smi")
    if not exe:
        return "", 0
    try:
        out = subprocess.run([exe, "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, errors="replace", timeout=10, **NO_WINDOW).stdout.strip().splitlines()
        name, mem = out[0].rsplit(",", 1)
        return name.strip(), int(float(mem))
    except Exception:  # noqa: BLE001
        return "", 0


def model_for_gpu(mem_mb: int) -> str:
    return next(m for need, m in SIZES if mem_mb >= need)


_REMOTE_PICK: list = [0.0, ""]


def _remote_best() -> str:
    """With another PC's brain: use the biggest model that PC has downloaded."""
    if time.time() - _REMOTE_PICK[0] < 60:
        return _REMOTE_PICK[1]
    best = ""
    try:
        with _req("/api/tags", timeout=4) as r:
            models = json.loads(r.read()).get("models", [])
        if models:
            best = max(models, key=lambda m: int(m.get("size") or 0)).get("name", "")
    except Exception:  # noqa: BLE001
        pass
    _REMOTE_PICK[:] = [time.time(), best]
    return best


def local_model() -> str:
    chosen = os.environ.get("BRAVO_LOCAL_MODEL", "").strip()
    if chosen:
        return chosen
    if remote_brain():
        return _remote_best() or DEFAULT_LOCAL_MODEL
    return model_for_gpu(gpu()[1])


def brain_choice() -> str:
    """BRAVO_BRAIN: auto (Claude if its key works, else local), claude, or local."""
    v = os.environ.get("BRAVO_BRAIN", "auto").strip().lower()
    return v if v in ("auto", "claude", "local") else "auto"


def _req(path: str, body: dict | None = None, timeout: float = 600) -> Any:
    data = json.dumps(body).encode() if body is not None else None
    headers = {"Content-Type": "application/json"}
    if os.environ.get("BRAVO_OLLAMA_KEY"):  # thinking with another PC's brain, through its BRAVO
        headers["X-Bravo-Key"] = os.environ["BRAVO_OLLAMA_KEY"]
    req = urllib.request.Request(ollama_url() + path, data=data, headers=headers)
    # Ollama is on this computer: never send it through a web proxy
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    return opener.open(req, timeout=timeout)


def ollama_up() -> bool:
    try:
        with _req("/api/tags", timeout=1.5) as r:
            return r.status == 200
    except Exception:  # noqa: BLE001
        return False


def local_ready() -> bool:
    """Ollama is running and the model is downloaded."""
    try:
        with _req("/api/tags", timeout=1.5) as r:
            names = [m.get("name", "") for m in json.loads(r.read()).get("models", [])]
    except Exception:  # noqa: BLE001
        return False
    want = local_model()
    return any(n == want or n == want + ":latest" or n.split(":")[0] == want for n in names)


def is_claude_account_problem(e: Exception) -> bool:
    """Bad/missing key or no credit: the cases where the local brain should take over."""
    name, text = type(e).__name__, str(e).lower()
    return (name in ("AuthenticationError", "PermissionDeniedError")
            or "credit balance" in text or "billing" in text
            or "could not resolve authentication" in text)


def pick(settings: Settings, store: Store, claude_ok: bool = True) -> LLM:
    choice = brain_choice()
    if choice == "local":
        return OllamaLLM(settings, store)
    if choice == "auto" and (not claude_ok or not has_credentials()) and local_ready():
        return OllamaLLM(settings, store)
    return AnthropicLLM(settings, store)


# ------------------------------------------------------------- the adapter ----
def _get(b: Any, key: str, default: Any = None) -> Any:
    return b.get(key, default) if isinstance(b, dict) else getattr(b, key, default)


def to_ollama(system: str, messages: list) -> list[dict]:
    """Claude-style messages (text / tool_use / tool_result blocks) -> Ollama chat messages."""
    out: list[dict] = [{"role": "system", "content": system}]
    names: dict[str, str] = {}
    for m in messages:
        role, content = m["role"], m["content"]
        if isinstance(content, str):
            out.append({"role": role, "content": content})
            continue
        texts, calls = [], []
        for b in content:
            kind = _get(b, "type")
            if kind == "text":
                texts.append(_get(b, "text", ""))
            elif kind == "tool_use":
                names[_get(b, "id")] = _get(b, "name")
                calls.append({"function": {"name": _get(b, "name"), "arguments": dict(_get(b, "input") or {})}})
            elif kind == "tool_result":
                c = _get(b, "content", "")
                if not isinstance(c, str):
                    c = "\n".join(_get(x, "text", "") for x in c)
                out.append({"role": "tool", "content": ("ERROR: " if _get(b, "is_error") else "") + c,
                            "tool_name": names.get(_get(b, "tool_use_id"), "")})
        if texts or calls:
            msg: dict[str, Any] = {"role": role, "content": "\n".join(texts)}
            if calls:
                msg["tool_calls"] = calls
            out.append(msg)
    return out


def to_ollama_tools(tools: list) -> list[dict]:
    """Our own tools carry input_schema; Claude's server tools (web search) are skipped."""
    return [{"type": "function", "function": {"name": t["name"], "description": t.get("description", ""),
                                              "parameters": t["input_schema"]}}
            for t in tools if "input_schema" in t]


_ids = itertools.count(1)


def from_ollama(data: dict) -> SimpleNamespace:
    msg = data.get("message", {})
    blocks: list[Any] = []
    if msg.get("content", "").strip():
        blocks.append(SimpleNamespace(type="text", text=msg["content"]))
    for c in msg.get("tool_calls") or []:
        fn = c.get("function", {})
        args = fn.get("arguments") or {}
        if isinstance(args, str):
            try:
                args = json.loads(args)
            except json.JSONDecodeError:
                args = {"raw": args}
        blocks.append(SimpleNamespace(type="tool_use", id=f"local_{next(_ids)}",
                                      name=fn.get("name", ""), input=args))
    has_tool = any(b.type == "tool_use" for b in blocks)
    stop = "tool_use" if has_tool else ("max_tokens" if data.get("done_reason") == "length" else "end_turn")
    return SimpleNamespace(content=blocks, stop_reason=stop, model=data.get("model", local_model()),
                           usage=SimpleNamespace(input_tokens=int(data.get("prompt_eval_count") or 0),
                                                 output_tokens=int(data.get("eval_count") or 0)))


class OllamaLLM(LLM):
    """Runs the agents on a local model. Costs $0 (recorded as such)."""

    server_tools = False  # no Claude web search: agents get search_web / fetch_page instead
    on_text: Callable[[str], None] | None = None  # set by the phone server to stream replies
    on_think: Callable[[str], None] | None = None  # the model's raw thinking, streamed (Mind tab)

    def model_name(self, agent: str) -> str:
        return local_model()

    def _call(self, *, agent: str, model: str, system: str, messages: list,
              tools: list, schema: dict | None) -> Any:
        body: dict[str, Any] = {"model": model, "messages": to_ollama(system, messages), "stream": False,
                                "options": {"num_ctx": 16384}, "keep_alive": KEEP_ALIVE}
        t = to_ollama_tools(tools)
        if t:
            body["tools"] = t
        if schema is not None:
            body["format"] = schema
        if self.on_text is None:
            with _req("/api/chat", body) as r:
                return from_ollama(json.loads(r.read()))
        # Stream: show the reply on the phone word by word while the model writes it
        body["stream"] = True
        text, thinking, calls, last = "", "", [], {}
        with _req("/api/chat", body) as r:
            for line in r:
                try:
                    ev = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if ev.get("error"):
                    raise RuntimeError(f"Ollama: {ev['error']}")
                msg = ev.get("message") or {}
                if msg.get("thinking"):
                    thinking += msg["thinking"]
                    if self.on_think:
                        self.on_think(thinking[-6000:])
                    if not text:
                        self.on_text("💭 thinking… " + thinking[-160:].replace("\n", " "))
                if msg.get("content"):
                    text += msg["content"]
                    self.on_text(text)
                calls += msg.get("tool_calls") or []
                if ev.get("done"):
                    last = ev
        return from_ollama({**last, "message": {"role": "assistant", "content": text, "tool_calls": calls}})


# -------------------------------------------------------------------- setup ----
def models_dir() -> Path:
    """Where Ollama keeps models (it honours OLLAMA_MODELS)."""
    return Path(os.environ.get("OLLAMA_MODELS") or Path.home() / ".ollama" / "models")


def free_gb() -> int:
    """Free space in GB on the disk that holds the models (0 = unknown)."""
    p = models_dir()
    while not p.exists() and p != p.parent:
        p = p.parent
    try:
        return int(shutil.disk_usage(p).free / 1e9)
    except OSError:
        return 0


def ollama_exe() -> str | None:
    found = shutil.which("ollama")
    if found:
        return found
    if os.name == "nt":
        p = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Ollama" / "ollama.exe"
        if p.exists():
            return str(p)
    return None


def _start_server(exe: str) -> None:
    kw: dict[str, Any] = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL, "stdin": subprocess.DEVNULL}
    if os.name == "nt":
        kw["creationflags"] = 0x00000008 | 0x00000200 | 0x08000000  # detached, no window
    else:
        kw["start_new_session"] = True
    subprocess.Popen([exe, "serve"], **kw)  # noqa: S603


def _install_windows(log: Callable[[str], None], run: Callable[..., Any]) -> str | None:
    """winget first; if that's missing or fails, the official installer, silently."""
    log("Installing Ollama (the free engine that runs AI on your graphics card)… a few minutes.")
    if shutil.which("winget"):
        try:
            run(["winget", "install", "-e", "--id", "Ollama.Ollama", "--silent",
                 "--accept-source-agreements", "--accept-package-agreements"],
                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1800, **NO_WINDOW)
        except Exception as e:  # noqa: BLE001
            log(f"winget didn't work ({type(e).__name__}), trying the direct download…")
        if ollama_exe():
            return ollama_exe()
    try:
        import tempfile
        setup_exe = Path(tempfile.gettempdir()) / "OllamaSetup.exe"
        log("Downloading Ollama's installer…")
        urllib.request.urlretrieve(OLLAMA_SETUP_URL, setup_exe)  # noqa: S310
        log("Running Ollama's installer…")
        run([str(setup_exe), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"], timeout=1800)
    except Exception as e:  # noqa: BLE001
        log(f"Direct install failed: {type(e).__name__}: {e}")
    return ollama_exe()


def setup(log: Callable[[str], None], run: Callable[..., Any] = subprocess.run) -> bool:
    """Install Ollama if needed, start it, download the model. Returns True when ready."""
    if not ollama_up():
        exe = ollama_exe()
        if not exe and os.name == "nt":
            exe = _install_windows(log, run)
        if not exe:
            log("Couldn't install Ollama by itself. On the PC open https://ollama.com/download , "
                "install it, then tap the button again.")
            return False
        log("Starting Ollama…")
        _start_server(exe)
        for _ in range(60):
            if ollama_up():
                break
            time.sleep(1)
        else:
            log("Ollama didn't start. Restart the PC and tap the button again.")
            return False
    if local_ready():
        log(f"✓ Free local brain ready: {local_model()}")
        return True
    need = SIZE_GB.get(local_model(), 10) + 2
    free = free_gb()
    if is_cloud(local_model()):
        log(f"Connecting the Ollama Cloud brain ({local_model()})… nothing big to download.")
    elif free and free < need:
        log(f"Not enough disk space: the brain needs about {need} GB free, the PC has {free} GB. "
            "Free up space (empty the Recycle Bin, delete big downloads) and tap again.")
        return False
    g = gpu()
    if g[0]:
        log(f"Graphics card: {g[0]} ({g[1] // 1024} GB) → best model for it: {local_model()}")
    if not is_cloud(local_model()):
        log(f"Downloading the brain ({local_model()}, {SIZE_GB.get(local_model(), 'several')} GB). This takes a while on slow Wi-Fi…")
    last = -10
    with _req("/api/pull", {"model": local_model(), "stream": True}, timeout=3600) as r:
        for line in r:
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            if ev.get("error"):
                err = str(ev["error"])
                hint = (" Sign in to Ollama on the PC (open the Ollama app → Sign in), then tap again."
                        if is_cloud(local_model()) and ("auth" in err.lower() or "sign" in err.lower()) else "")
                log("Download failed: " + err + hint)
                return False
            total, done = ev.get("total"), ev.get("completed")
            if total and done:
                pct = int(done * 100 / total)
                if pct >= last + 10:
                    last = pct
                    log(f"Downloading… {pct}%")
    ok = local_ready()
    log(f"✓ Free local brain ready: {local_model()}" if ok else "Download finished but the model isn't listed. Try again.")
    return ok
