"""Keep the PC awake while BRAVO runs, so the phone doesn't lose access when it sleeps."""
from bravo import pc


def test_keep_awake_sets_system_required_flag():
    seen = []
    assert pc.keep_awake(True, _exec=lambda flags: seen.append(flags) or 1) is True
    ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001
    assert seen[0] == (ES_CONTINUOUS | ES_SYSTEM_REQUIRED)  # stay awake, continuously


def test_turning_it_off_clears_the_request():
    seen = []
    pc.keep_awake(False, _exec=lambda flags: seen.append(flags) or 1)
    assert seen[0] == 0x80000000  # ES_CONTINUOUS alone = allow sleep again


def test_no_effect_off_windows():
    assert pc.keep_awake(True) is False  # this test host isn't Windows


def test_failure_is_safe():
    def boom(flags):
        raise OSError("no api")
    assert pc.keep_awake(True, _exec=boom) is False  # never crashes BRAVO's startup
