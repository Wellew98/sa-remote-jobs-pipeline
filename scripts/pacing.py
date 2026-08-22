"""pacing.py — keep each remote host inside its own request budget.

Extracted from build_site.py 2026-08-22, unchanged in behaviour, so that the
LLM provider layer can reuse it instead of growing a second pacer. build_site.py
still owns the link-checker's host limits; this module owns only the mechanism.

Why it exists at all: Workable answers 429 to anything faster than roughly one
request a second, and the link checker used to read 429 as "alive" - it
published three roles that were already 410 Gone. One strict host must not be
able to throttle its way past a gate.

The same shape solves the free-tier inference problem: Cerebras allows 5
requests a minute, so llm_provider.py paces api.cerebras.ai at one request
every 12 seconds through this class rather than hand-rolling a second one.

ASCII-only prints - Windows console is cp1252 (see CLAUDE.md).
"""
import threading
import time
from contextlib import contextmanager
from urllib.parse import urlparse

# (max concurrent, minimum seconds between starts) for a host with no entry.
DEFAULT_LIMIT = (6, 0.0)


class HostPacer:
    """Keeps each host inside its own concurrency and spacing budget.

    limits: {host: (max_concurrent, min_seconds_between_starts)}
    default: the (concurrency, gap) pair for hosts absent from `limits`.
    """

    def __init__(self, limits=None, default=DEFAULT_LIMIT):
        self._limits = limits or {}
        self._default = default
        self._sems = {}
        self._lock = threading.Lock()

    def _for(self, host):
        with self._lock:
            if host not in self._sems:
                cap, gap = self._limits.get(host, self._default)
                self._sems[host] = (threading.Semaphore(cap), gap,
                                    threading.Lock(), [0.0])
            return self._sems[host]

    @contextmanager
    def slot(self, url):
        host = urlparse(url).netloc
        sem, gap, lock, last = self._for(host)
        sem.acquire()
        try:
            if gap:
                with lock:
                    wait = last[0] + gap - time.monotonic()
                    if wait > 0:
                        time.sleep(wait)
                    last[0] = time.monotonic()
            yield
        finally:
            sem.release()
