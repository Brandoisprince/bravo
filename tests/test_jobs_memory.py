"""Always-on BRAVO: finished jobs are forgotten after a while; reads are safe while jobs are added."""
import threading

from bravo import web as w


def bare():
    j = w.Jobs.__new__(w.Jobs)
    j.jobs, j.ids = {}, iter(range(1, 10**9))
    import queue
    j.q = queue.Queue()
    return j


def test_finished_jobs_are_pruned_but_work_in_progress_never():
    j = bare()
    for i in range(500):
        j.add_done("chat", f"m{i}", "ok")
    j.jobs[10_000] = {"status": "running"}
    j.submit("chat", "new")
    done = [k for k, v in j.jobs.items() if v["status"] == "done"]
    assert len(done) <= w.Jobs.KEEP_FINISHED + 1
    assert 10_000 in j.jobs and max(done) == 500  # newest kept


def test_concurrent_adds_and_reads_do_not_crash():
    j = bare()
    errors = []

    def writer():
        for i in range(3000):
            j.add_done("chat", "x", "y")

    def reader():
        try:
            for _ in range(3000):
                j.busy_todos(); j.pending_saves("invoice")
        except RuntimeError as e:  # "dictionary changed size during iteration"
            errors.append(e)
    ts = [threading.Thread(target=writer), threading.Thread(target=reader)]
    [t.start() for t in ts]; [t.join() for t in ts]
    assert not errors
