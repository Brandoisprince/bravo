"""Model lab: read-only architecture assessment from config.json — never weights, never code."""
import json

import pytest

from bravo import modellab
from tests.test_web import web  # noqa: F401  (reuse the live-server fixture)

# Shape of a published 30B-total / ~3.3B-active mixture-of-experts model (public config values).
MOE = {"architectures": ["Qwen3MoeForCausalLM"], "model_type": "qwen3_moe", "hidden_size": 2048,
       "num_hidden_layers": 48, "num_attention_heads": 32, "num_key_value_heads": 4, "head_dim": 128,
       "moe_intermediate_size": 768, "num_experts": 128, "num_experts_per_tok": 8,
       "vocab_size": 151936, "tie_word_embeddings": False, "max_position_embeddings": 40960,
       "torch_dtype": "bfloat16"}

# Shape of a dense ~8B model (Llama-3-8B public config values).
DENSE = {"architectures": ["LlamaForCausalLM"], "model_type": "llama", "hidden_size": 4096,
         "num_hidden_layers": 32, "num_attention_heads": 32, "num_key_value_heads": 8,
         "intermediate_size": 14336, "vocab_size": 128256, "tie_word_embeddings": False}


@pytest.mark.parametrize("text,repo", [
    ("Qwen/Qwen3-8B", "Qwen/Qwen3-8B"),
    ("https://huggingface.co/Qwen/Qwen3-8B/tree/main", "Qwen/Qwen3-8B"),
    ("  meta-llama/Llama-3.1-8B/ ", "meta-llama/Llama-3.1-8B"),
])
def test_parse_repo(text, repo):
    assert modellab.parse_repo(text) == repo


@pytest.mark.parametrize("bad", ["", "justaname", "a/b/c/../d", "https://evil.com/x/y", "x/../../etc"])
def test_parse_repo_rejects(bad):
    with pytest.raises(ValueError):
        modellab.parse_repo(bad)


def test_moe_estimate_matches_published_size():
    p = modellab.estimate_params(modellab.architecture(MOE))
    assert abs(p["total"] / 1e9 - 30.5) / 30.5 < 0.10       # within 10% of the published total
    assert abs(p["active"] / 1e9 - 3.3) / 3.3 < 0.15         # and of the active-per-token count


def test_dense_estimate_matches_published_size():
    p = modellab.estimate_params(modellab.architecture(DENSE))
    assert abs(p["total"] / 1e9 - 8.0) / 8.0 < 0.10
    assert p["total"] == p["active"]


def test_multimodal_reads_nested_text_config():
    cfg = {"architectures": ["SomeVLForConditionalGeneration"], "model_type": "some_vl",
           "text_config": dict(DENSE), "vision_config": {"hidden_size": 1152}}
    a = modellab.architecture(cfg)
    assert a["multimodal"] and a["hidden"] == 4096 and a["layers"] == 32


def test_memory_and_fit_verdicts():
    need = modellab.memory_gb(8_000_000_000)
    assert need == {16: 19.2, 8: 9.6, 4: 4.8}
    assert modellab.fit_verdict(need, vram_gb=8, ram_gb=32)[0] == "fits"       # 4-bit on 8 GB card
    big = modellab.memory_gb(35_000_000_000)                                   # ~21 GB at 4-bit
    assert modellab.fit_verdict(big, vram_gb=8, ram_gb=32)[0] == "slow"
    assert modellab.fit_verdict(big, vram_gb=6, ram_gb=8)[0] == "no"


def test_flags_safety_stripped_and_remote_code():
    a = modellab.architecture(dict(DENSE, auto_map={"AutoModel": "modeling_x.X"}))
    notes = modellab.provenance_notes("SomeOrg/Model-35B-OBLITERATED", a)
    assert any("safety training was removed" in n for n in notes)
    assert any("remote code" in n for n in notes)
    assert modellab.provenance_notes("Qwen/Qwen3-8B", modellab.architecture(DENSE)) == []


def test_assess_fetches_config_only():
    urls = []

    def http(url, timeout):
        urls.append(url)
        return json.dumps(MOE)

    r = modellab.assess("Qwen/Qwen3-30B-A3B", vram_gb=8, ram_gb=16, _http=http)
    assert urls == ["https://huggingface.co/Qwen/Qwen3-30B-A3B/resolve/main/config.json"]
    assert r["ok"] and r["arch"]["experts"] == 128 and r["verdict"] in ("slow", "no")


def test_assess_never_raises():
    assert modellab.assess("not a repo")["ok"] is False

    def boom(url, timeout):
        raise OSError("offline")

    r = modellab.assess("Qwen/Qwen3-8B", _http=boom)
    assert r["ok"] is False and "config" in r["message"]


def test_modellab_route(web, monkeypatch):
    monkeypatch.setattr(modellab, "_default_http", lambda url, t: json.dumps(DENSE))
    monkeypatch.setattr(modellab, "this_pc", lambda: (8.0, 32.0))
    r = web("/api/modellab", {"repo": "meta-llama/Llama-3.1-8B"})
    assert r["ok"] and r["verdict"] == "fits" and r["vram_gb"] == 8.0
