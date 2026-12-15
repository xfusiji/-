"""统计成功请求数、失败数、吞吐量和 P95 延迟。"""

import math
from numbers import Real


def is_finite_number(value):
    # 排除 bool
    return (isinstance(value, Real) and not isinstance(value, bool)
            and (isinstance(value, int) or math.isfinite(value)))


def summarize(latencies_ms, elapsed_s, failures):
    if not isinstance(latencies_ms, list) or not latencies_ms:
        raise ValueError('latencies_ms must be a non-empty list')
    for latency in latencies_ms:
        if not is_finite_number(latency) or latency < 0:
            raise ValueError('latency must be finite and non-negative')
    if not is_finite_number(elapsed_s) or elapsed_s <= 0:
        raise ValueError('elapsed_s must be finite and positive')
    if isinstance(failures, bool) or not isinstance(failures, int) or failures < 0:
        raise ValueError('failures must be a non-negative integer')

    success = len(latencies_ms)
    ordered = sorted(latencies_ms)
    # 向上取整
    rank = math.ceil(0.95 * success)
    return {
        'success': success,
        'failures': failures,
        'throughput_rps': success / elapsed_s,
        'p95_ms': ordered[rank - 1],
    }
