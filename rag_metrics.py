"""Bounded, process-local timing histograms. Logs carry timings, never document text."""
from collections import defaultdict, deque
import logging
from math import ceil
from threading import Lock

logger = logging.getLogger(__name__)
_windows = defaultdict(lambda: deque(maxlen=1024))
_lock = Lock()


def observe(**timings):
    with _lock:
        for stage, milliseconds in timings.items():
            if milliseconds is not None:
                _windows[stage].append(round(milliseconds, 2))
    logger.info("rag_timings %s", timings)


def timing_summary():
    with _lock:
        samples = {stage: sorted(values) for stage, values in _windows.items()}
    return {stage: {"samples": len(values), "p50_ms": values[ceil(.5 * len(values)) - 1],
                    "p95_ms": values[ceil(.95 * len(values)) - 1]}
            for stage, values in samples.items() if values}
