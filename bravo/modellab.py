"""Model lab — "Can my PC run this model?" (Vocabulary Intelligence research, Section XV, step 1).

Architecture assessment BEFORE anything is downloaded or loaded:
  * Reads ONLY the model's public config.json (a small text file). It never downloads weights and
    never executes code from the model repository (no trust_remote_code — it flags models that
    would demand it, since that means running a stranger's Python on your PC).
  * Reports the architecture (layers, hidden size, heads, vocabulary, experts), an ESTIMATE of total
    and active parameters, memory needed at 16/8/4-bit, and whether that fits this PC's GPU + RAM.
  * Notes provenance concerns from the model's name (e.g. 'abliterated' = safety training removed).

Estimates are labeled as estimates: real sizes vary with implementation details. Not verified
against every architecture; the common decoder-only + mixture-of-experts shapes are covered by tests.
"""
from __future__ import annotations

from . import plainerr as _plainerr
import json
import re
import urllib.request
from typing import Any, Callable

HF = "https://huggingface.co"
_REPO_RE = re.compile(r"^[A-Za-z0-9][\w.-]{0,95}/[\w.-]{1,95}$")
_SAFETY_STRIPPED = ("abliterat", "obliterat", "uncensor", "unfilter", "jailbr", "decensor")

Http = Callable[[str, float], str]


def parse_repo(text: str) -> str:
    """'org/name' or a huggingface.co URL -> 'org/name'. Raises ValueError if it isn't one."""
    t = (text or "").strip().strip("/")
    m = re.match(r"^(?:https?://)?(?:www\.)?huggingface\.co/(.+)$", t)
    if m:
        t = "/".join(m.group(1).split("/")[:2])
    if not _REPO_RE.match(t) or ".." in t:
        raise ValueError("Paste a model name like 'Qwen/Qwen3-8B' or its huggingface.co link.")
    return t


def _default_http(url: str, timeout: float) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "bravo-modellab"})
    with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310 (fixed https host)
        return r.read(2_000_000).decode("utf-8", "replace")  # a config is tiny; cap the read


def fetch_config(repo: str, _http: Http | None = None) -> dict:
    """Download config.json only — never weights, never code."""
    text = (_http or _default_http)(f"{HF}/{repo}/resolve/main/config.json", 15)
    cfg = json.loads(text)
    if not isinstance(cfg, dict):
        raise ValueError("That config isn't a JSON object.")
    return cfg


def _text_cfg(cfg: dict) -> dict:
    """Multimodal models nest the language model's numbers in text_config (or llm_config)."""
    for k in ("text_config", "llm_config", "language_config"):
        if isinstance(cfg.get(k), dict) and cfg[k].get("hidden_size"):
            merged = dict(cfg[k])
            merged.setdefault("vocab_size", cfg.get("vocab_size"))
            merged.setdefault("tie_word_embeddings", cfg.get("tie_word_embeddings"))
            return merged
    return cfg


def _i(c: dict, *keys: str, default: int = 0) -> int:
    for k in keys:
        v = c.get(k)
        if isinstance(v, (int, float)) and v > 0:
            return int(v)
    return default


def architecture(cfg: dict) -> dict:
    t = _text_cfg(cfg)
    d = _i(t, "hidden_size", "d_model", "n_embd")
    heads = _i(t, "num_attention_heads", "n_head")
    experts = _i(t, "num_experts", "num_local_experts", "n_routed_experts")
    return {
        "type": str(cfg.get("model_type") or t.get("model_type") or "unknown"),
        "class": ", ".join(cfg.get("architectures") or []) or "unknown",
        "layers": _i(t, "num_hidden_layers", "n_layer", "num_layers"),
        "hidden": d,
        "heads": heads,
        "kv_heads": _i(t, "num_key_value_heads", default=heads),
        "head_dim": _i(t, "head_dim", default=(d // heads if heads else 0)),
        "intermediate": _i(t, "intermediate_size", "ffn_dim", "n_inner", default=4 * d),
        "vocab": _i(t, "vocab_size", default=_i(cfg, "vocab_size")),
        "experts": experts,
        "experts_per_token": _i(t, "num_experts_per_tok", "num_experts_per_token",
                                "moe_topk", default=(2 if experts else 0)),
        "expert_intermediate": _i(t, "moe_intermediate_size", default=_i(t, "intermediate_size")),
        "shared_expert_intermediate": _i(t, "shared_expert_intermediate_size"),
        "tied_embeddings": bool(t.get("tie_word_embeddings", cfg.get("tie_word_embeddings", False))),
        "context": _i(t, "max_position_embeddings", "n_positions", "seq_length"),
        "needs_remote_code": bool(cfg.get("auto_map")),
        "dtype": str(t.get("torch_dtype") or cfg.get("torch_dtype") or "unknown"),
        "multimodal": t is not cfg,
    }


def estimate_params(a: dict) -> dict:
    """Rough total / active parameter counts from the shape (an ESTIMATE, not an exact count)."""
    d, layers, hd = a["hidden"], a["layers"], a["head_dim"]
    if not (d and layers):
        return {"total": 0, "active": 0}
    attn = d * (a["heads"] * hd) * 2 + d * (a["kv_heads"] * hd) * 2      # q, o + k, v
    emb = a["vocab"] * d * (1 if a["tied_embeddings"] else 2)
    shared = 3 * d * a["shared_expert_intermediate"]
    if a["experts"]:
        per_expert = 3 * d * a["expert_intermediate"]                     # gate, up, down
        total_layer = attn + a["experts"] * per_expert + shared + d * a["experts"]
        active_layer = attn + a["experts_per_token"] * per_expert + shared + d * a["experts"]
    else:
        total_layer = active_layer = attn + 3 * d * a["intermediate"]
    return {"total": emb + layers * total_layer, "active": emb + layers * active_layer}


def memory_gb(params: int) -> dict:
    """Memory to hold the weights + ~20% working overhead, at common precisions."""
    return {bits: round(params * bits / 8 * 1.2 / 1e9, 1) for bits in (16, 8, 4)}


def fit_verdict(need: dict, vram_gb: float, ram_gb: float) -> tuple[str, str]:
    """('fits' | 'slow' | 'no', plain-English line)."""
    if not need.get(4):
        return "no", "Couldn't work out its size from the config."
    for bits in (16, 8, 4):
        if vram_gb and need[bits] <= vram_gb * 0.9:
            return "fits", f"✅ Fits on your graphics card at {bits}-bit (~{need[bits]} GB)."
    combined = (vram_gb or 0) + (ram_gb or 0) * 0.6
    if need[4] <= combined:
        return "slow", (f"🐢 Only runs by spilling into system memory (~{need[4]} GB at 4-bit) — "
                        "it would work, but slowly.")
    return "no", (f"❌ Too big for this PC: needs ~{need[4]} GB even at 4-bit; your graphics card has "
                  f"{vram_gb or '?'} GB and the PC has {ram_gb or '?'} GB of memory.")


def provenance_notes(repo: str, a: dict) -> list[str]:
    notes = []
    low = repo.lower()
    if any(w in low for w in _SAFETY_STRIPPED):
        notes.append("⚠️ The name says its safety training was removed (abliterated/uncensored). "
                     "BRAVO doesn't use models like that as its brain: BRAVO acts on your PC and "
                     "devices, and refusals are one of the guards against hidden instructions in "
                     "web pages, emails and files.")
    if a.get("needs_remote_code"):
        notes.append("⚠️ Needs 'remote code' to load — that means running the uploader's own Python "
                     "on your PC. Only do that for publishers you trust.")
    return notes


def assess(text: str, vram_gb: float = 0.0, ram_gb: float = 0.0, _http: Http | None = None) -> dict:
    """Full read-only assessment for the phone. Never raises."""
    try:
        repo = parse_repo(text)
    except ValueError as e:
        return {"ok": False, "message": str(e)}
    try:
        cfg = fetch_config(repo, _http=_http)
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "message": f"Couldn't read that model's config ({_plainerr.why(e)}). "
                                        "Check the name — private or gated models can't be read."}
    a = architecture(cfg)
    p = estimate_params(a)
    need = memory_gb(p["total"])
    verdict, line = fit_verdict(need, vram_gb, ram_gb)
    return {"ok": True, "repo": repo, "arch": a, "params_b": round(p["total"] / 1e9, 1),
            "active_b": round(p["active"] / 1e9, 1), "memory_gb": need,
            "verdict": verdict, "verdict_line": line, "notes": provenance_notes(repo, a),
            "vram_gb": vram_gb, "ram_gb": ram_gb}


def this_pc() -> tuple[float, float]:
    """(graphics memory GB, system memory GB) of this PC; 0 when unknown."""
    vram = ram = 0.0
    try:
        from . import pc
        vram = float(pc.gpu_live().get("mem_total_gb") or 0)
    except Exception:  # noqa: BLE001
        pass
    try:
        import psutil
        ram = round(psutil.virtual_memory().total / 1e9, 1)
    except Exception:  # noqa: BLE001
        pass
    return vram, ram


def as_json(result: dict) -> str:  # handy for saving a report next to experiments
    return json.dumps(result, indent=2, sort_keys=True)


__all__: list[Any] = ["assess", "architecture", "estimate_params", "memory_gb", "fit_verdict",
                      "parse_repo", "provenance_notes", "this_pc"]
