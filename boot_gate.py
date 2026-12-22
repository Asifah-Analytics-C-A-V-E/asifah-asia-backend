"""
boot_gate.py -- Asifah Analytics, Asia backend
v1.0.0 -- December 22 2026

Why this exists
---------------
Every deploy starts a fresh server, and every tracker's first scan used to
fire inside the same few minutes (boot delays of 30 s to 6 min). With 8-10
scans running at once on one small instance, the server was too busy to
answer UptimeRobot's /health check, so the monitor read "down" for about
five minutes after each deploy (Dec 21: 1:56 PM and 5:28 PM ET).

What it does
------------
During the first WARMUP_SECONDS after boot, each tracker's scan waits for a
slot before it starts. At most MAX_CONCURRENT scans run at once, and they
start in the order they asked (first come, first served), so the existing
order -- China before Taiwan before Vietnam before Philippines -- holds.

After the warm-up window the gate does nothing: later cycles run exactly as
before. No scan is skipped and none is added. If a scan waits longer than
MAX_WAIT_SECONDS it starts anyway, so a stuck scan can never starve the rest.

Usage
-----
    try:
        from boot_gate import first_scan as _boot_slot
    except Exception:
        from contextlib import nullcontext as _boot_slot

    with _boot_slot('China rhetoric'):
        run_china_rhetoric_scan()
"""

import collections
import threading
import time
from contextlib import contextmanager

__version__ = '1.0.0'

MAX_CONCURRENT = 2            # heavy scans allowed at once while warming up
WARMUP_SECONDS = 30 * 60      # gate is active for the first 30 min after boot
MAX_WAIT_SECONDS = 20 * 60    # never hold a scan back longer than this

_BOOT = time.monotonic()
_cond = threading.Condition()
_queue = collections.deque()
_running = 0


def warming_up():
    """True while the server is inside its post-deploy warm-up window."""
    return time.monotonic() - _BOOT < WARMUP_SECONDS


@contextmanager
def first_scan(name):
    """Hold a scan until a warm-up slot is free. No-op once warm-up is over."""
    global _running
    if not warming_up():
        yield
        return

    ticket = object()
    t0 = time.monotonic()
    with _cond:
        _queue.append(ticket)
        got = _cond.wait_for(
            lambda: _queue[0] is ticket and _running < MAX_CONCURRENT,
            timeout=MAX_WAIT_SECONDS)
        _queue.remove(ticket)
        if got:
            _running += 1
        _cond.notify_all()

    waited = time.monotonic() - t0
    if got:
        print(f'[Boot Gate] {name}: starting after {waited:.0f}s in line', flush=True)
    else:
        print(f'[Boot Gate] {name}: waited {waited:.0f}s, starting anyway', flush=True)
    try:
        yield
    finally:
        if got:
            with _cond:
                _running -= 1
                _cond.notify_all()


def status():
    """Snapshot for /health: is the gate active, and how busy is it."""
    with _cond:
        return {
            'version': __version__,
            'warming_up': warming_up(),
            'uptime_seconds': round(time.monotonic() - _BOOT),
            'running': _running,
            'waiting': len(_queue),
            'max_concurrent': MAX_CONCURRENT,
        }
