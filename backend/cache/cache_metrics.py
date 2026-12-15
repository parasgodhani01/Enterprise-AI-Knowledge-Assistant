"""Thread-safe, process-local response cache counters."""
from collections import Counter
from threading import Lock

metrics = Counter({'hits': 0, 'misses': 0, 'bypasses': 0})
lock = Lock()


def record_cache_event(event):
    if event not in ('hits', 'misses', 'bypasses'):
        raise ValueError(f'Unknown cache event: {event}')
    with lock:
        metrics[event] += 1


def get_cache_metrics():
    with lock:
        result = dict(metrics)
    total = result['hits'] + result['misses']
    result['hit_rate'] = result['hits'] / total if total else 0.0
    return result


def reset_cache_metrics():
    with lock:
        metrics.clear()
        metrics.update({'hits': 0, 'misses': 0, 'bypasses': 0})
