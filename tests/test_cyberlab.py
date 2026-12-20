"""Cyber Lab (defensive), BRAVO's static self-review, and Marathon mode."""
import time
from pathlib import Path

from bravo import cyberlab, selfcheck
from bravo.llm import ScriptedLLM, block_text, fake_response
from bravo.web import Jobs

ROOT = Path(__file__).resolve().parents[1]


def echo_llm(settings, store, seen):
    def handler(agent, system, messages, tools, schema):
        seen.append(system)
        return fake_response(block_text("Analysis: use event logs. VERIFIED: x (source). THEORETICAL: y."))
    return ScriptedLLM(settings=settings, store=store, handler=handler)


def test_lab_runs_all_eight_lenses_under_the_constitution(settings, store):
    seen: list[str] = []
    steps: list[str] = []
    out = cyberlab.investigate(echo_llm(settings, store, seen), store, "How do I spot a cryptominer?",
                               settings, steps.append)
    assert len(seen) == 9  # 8 lenses + the report
    assert all("SECURITY CONSTITUTION" in s and "AUTHORIZED TEST SYSTEMS: none" in s for s in seen)
    assert "Critical Reviewer" in seen[7] and "CRITICAL REVIEWER" in out
    assert store.recall("cryptominer")[0]["title"].startswith("Cyber Lab:")
    exp = cyberlab.experiments(settings)
    assert exp[0]["question"] == "How do I spot a cryptominer?" and exp[0]["scope"] == []


def test_only_owner_listed_systems_are_in_scope(settings, store):
    cyberlab.authorize(settings, "old laptop", "read-only checks")
    seen: list[str] = []
    cyberlab.investigate(echo_llm(settings, store, seen), store, "q", settings)
    assert "old laptop: read-only checks" in seen[0]
    cyberlab.revoke(settings, "old laptop")
    assert cyberlab.authorized(settings) == []


def test_curriculum_rotates_through_topics(settings):
    first = cyberlab.next_topic(settings)
    cyberlab.log_experiment(settings, {"at": time.time(), "question": first})
    assert cyberlab.next_topic(settings) != first


def test_static_rules_catch_risky_code():
    bad = '''
import subprocess, pickle, os, ssl, tempfile, hashlib, random, yaml, requests
subprocess.run(cmd, shell=True)
eval(user_input)
pickle.loads(blob)
os.system("rm x")
ctx = ssl._create_unverified_context()
requests.get(u, verify=False)
tempfile.mktemp()
hashlib.md5(pw)
token = random.random()
yaml.load(doc)
KEY = "@@FAKEKEY@@"
'''.replace("@@FAKEKEY@@", "sk-" + "ant-api03-" + "x" * 30)  # built at runtime: no key-shaped text in the repo
    rules = {f["rule"] for f in selfcheck.check_source(bad)}
    assert rules == {"B1", "B2", "B3", "B4", "B5", "B6", "B7", "B8", "B9", "B10"}
    ok = '''
import subprocess, hashlib
subprocess.run(["ls"])
eval("1+1")
hashlib.md5(data, usedforsecurity=False)
# subprocess.run(x, shell=True)  (comments don't count)
subprocess.run(c, shell=True)  # selfcheck: allow B1 the owner approves each exact command
'''
    assert selfcheck.check_source(ok) == []
    assert selfcheck.check_source("x = 'unfinished")[0]["rule"] == "B0"


def test_bravo_passes_its_own_review():
    """A risky pattern can't ship unnoticed: BRAVO's own code must pass its own scanner."""
    found = selfcheck.check_tree(ROOT / "bravo") + selfcheck.check_source((ROOT / "release" / "build.py").read_text(), "release/build.py")
    assert found == [], selfcheck.report(found)


def test_marathon_works_on_its_own_then_reports(settings, store):
    seen: list[str] = []
    jobs = Jobs(settings, llm_factory=lambda s, st: echo_llm(s, st, seen))
    assert "Marathon on for 6 hours" in jobs.start_marathon(6)
    for _ in range(3):  # lab study, self-review, free thinking
        jobs.marathon_tick(store)
        for _ in range(1000):
            if not any(j["status"] in ("queued", "running") for j in jobs.jobs.values()):
                break
            time.sleep(0.02)
    m = jobs.marathon()
    assert m["active"] and len(m["done"]) == 3
    assert m["done"][0].startswith("Cyber Lab study") and m["done"][1].startswith("Self-review")
    assert all(j.get("free") for j in jobs.jobs.values())  # never the paid brain
    assert store.recall("Self-review")
    # the owner's own message goes first: the marathon waits
    jobs.submit("chat", "hi")
    jobs.marathon_tick(store)
    assert len(jobs.marathon()["done"]) == 3
    jobs.stop()
    # time's up -> report
    m = jobs.marathon()
    m["until"] = time.time() - 1
    jobs._marathon_save(m)
    for _ in range(1000):
        if not any(j["status"] in ("queued", "running") for j in jobs.jobs.values()):
            break
        time.sleep(0.02)
    jobs.marathon_tick(store)
    assert not jobs.marathon()["active"]
    assert store.recall("Marathon report")
    assert "No marathon" in jobs.stop_marathon()


def test_marathon_needs_the_free_brain(settings, monkeypatch):
    from bravo import local
    monkeypatch.setattr(local, "local_ready", lambda: False)
    assert "free local brain first" in Jobs(settings).start_marathon(6)
