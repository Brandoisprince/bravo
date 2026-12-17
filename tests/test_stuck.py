"""One stuck message must never block BRAVO: Stop button, time limit, Update anyway."""
import threading
import time

from bravo.llm import ScriptedLLM
from bravo.web import Jobs, Updates


def hanging(settings, gate):
    def handler(**kw):
        gate.wait(30)  # a brain that never answers
        raise RuntimeError("late")
    return lambda s, st: ScriptedLLM(settings=s, store=st, handler=handler)


def wait_for(cond, secs=10):
    end = time.time() + secs
    while time.time() < end:
        if cond():
            return True
        time.sleep(0.05)
    return False


def test_stop_button_frees_the_worker(settings):
    gate = threading.Event()
    jobs = Jobs(settings, llm_factory=hanging(settings, gate))
    a = jobs.submit("chat", "hello")
    b = jobs.submit("chat", "second")
    assert wait_for(lambda: jobs.jobs[a]["status"] == "running")
    assert jobs.stop(a) == 1
    assert wait_for(lambda: jobs.jobs[a]["status"] == "error")
    assert jobs.jobs[a]["error"] == "Stopped by you."
    assert wait_for(lambda: jobs.jobs[b]["status"] == "running")  # the next one gets its turn
    assert jobs.stop() == 1
    gate.set()


def test_time_limit_lets_a_hung_job_go(settings, monkeypatch):
    monkeypatch.setenv("BRAVO_JOB_MAX_MIN", "0.02")  # ~1 second
    gate = threading.Event()
    jobs = Jobs(settings, llm_factory=hanging(settings, gate))
    a = jobs.submit("chat", "hello")
    assert wait_for(lambda: jobs.jobs[a]["status"] == "error")
    assert "longer than" in jobs.jobs[a]["error"]
    gate.set()
    time.sleep(0.3)
    assert jobs.jobs[a]["status"] == "error"  # the late thread doesn't overwrite it


def test_update_waits_for_a_real_job_but_not_a_stuck_one(settings):
    gate = threading.Event()
    jobs = Jobs(settings, llm_factory=hanging(settings, gate))
    up = Updates(settings, jobs, [])
    a = jobs.submit("chat", "hello")
    assert wait_for(lambda: jobs.jobs[a]["status"] == "running")
    assert up.busy()
    jobs.jobs[a]["started"] -= 25 * 60  # running 25 minutes = stuck
    assert not up.busy()
    jobs.jobs[a]["started"] += 25 * 60
    up.info = {"build": 999}
    up.state = lambda force=False: None
    assert "Update anyway" in up.apply()
    jobs.submit("think", "")  # background thoughts never block an update
    jobs.stop(a)
    assert wait_for(lambda: not up.busy())
    gate.set()
