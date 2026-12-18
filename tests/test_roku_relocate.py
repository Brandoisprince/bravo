"""The TV's address changed: BRAVO finds the SAME TV again (serial), updates it, never guesses."""
from bravo import smarthome as sh

INFO = ("<device-info><friendly-device-name>Living Room</friendly-device-name><model-name>TCL</model-name>"
        "<power-mode>PowerOn</power-mode><serial-number>{sn}</serial-number></device-info>")


def http_for(live):  # live = {host: serial}; anything else is unreachable
    def h(method, url, timeout):
        host = url.split("//")[1].split(":")[0]
        if host not in live:
            raise OSError("no route")
        return 200, INFO.format(sn=live[host]).encode()
    return h


def find_for(live):
    return lambda wait=2.0: {"ok": True, "rokus": [{"host": h, "serial": s, "name": "Roku"} for h, s in live.items()]}


def test_reachable_learns_serial(store):
    d = sh.add_device(store, "Living Room", "roku", "192.168.0.50")
    dev, note = sh.ensure_reachable(store, d, _http=http_for({"192.168.0.50": "SN1"}))
    assert note == "" and dev["serial"] == "SN1" and sh.get_device(store, d["id"])["serial"] == "SN1"


def test_moved_tv_is_found_by_serial_and_saved(store):
    d = sh.add_device(store, "Living Room", "roku", "192.168.0.50", serial="SN1")
    live = {"192.168.0.77": "SN1", "192.168.0.80": "OTHER"}
    dev, note = sh.ensure_reachable(store, d, _http=http_for(live), _find=find_for(live))
    assert dev["host"] == "192.168.0.77" and "192.168.0.77" in note
    assert sh.get_device(store, d["id"])["host"] == "192.168.0.77"


def test_never_adopts_a_different_tv(store):
    d = sh.add_device(store, "Living Room", "roku", "192.168.0.50", serial="SN1")
    live = {"192.168.0.80": "OTHER"}
    dev, note = sh.ensure_reachable(store, d, _http=http_for(live), _find=find_for(live))
    assert dev["host"] == "192.168.0.50" and note == ""


def test_no_serial_only_when_unambiguous(store):
    d = sh.add_device(store, "TV", "roku", "192.168.0.50")
    one = {"192.168.0.60": "X"}
    dev, _ = sh.ensure_reachable(store, d, _http=http_for(one), _find=find_for(one))
    assert dev["host"] == "192.168.0.60"
    two = {"192.168.0.61": "A", "192.168.0.62": "B"}
    d2 = sh.add_device(store, "Bedroom", "roku", "192.168.0.51")
    dev2, _ = sh.ensure_reachable(store, d2, _http=http_for(two), _find=find_for(two))
    assert dev2["host"] == "192.168.0.51"  # two TVs, no serial: don't guess


def test_never_moves_to_a_non_home_address(store):
    d = sh.add_device(store, "TV", "roku", "192.168.0.50", serial="SN1")
    evil = lambda wait=2.0: {"rokus": [{"host": "8.8.8.8", "serial": "SN1"}]}  # noqa: E731
    dev, note = sh.ensure_reachable(store, d, _http=http_for({}), _find=evil)
    assert dev["host"] == "192.168.0.50" and note == ""


def test_search_failure_never_raises(store):
    d = sh.add_device(store, "TV", "roku", "192.168.0.50", serial="SN1")
    def boom(wait=2.0):
        raise RuntimeError("socket")
    assert sh.ensure_reachable(store, d, _http=http_for({}), _find=boom) == (d, "")
