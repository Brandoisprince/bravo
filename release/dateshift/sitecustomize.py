import os, time
_off = float(os.environ.get("BRAVO_SHIFT", "0") or 0)
if _off:
    _t, _lt, _gm, _sf, _ct = time.time, time.localtime, time.gmtime, time.strftime, time.ctime
    time.time = lambda: _t() + _off
    time.localtime = lambda s=None: _lt(time.time() if s is None else s)
    time.gmtime = lambda s=None: _gm(time.time() if s is None else s)
    time.strftime = lambda f, t=None: _sf(f, time.localtime() if t is None else t)
    time.ctime = lambda s=None: _ct(time.time() if s is None else s)
