"""Benchmark four routes to concurrency/parallelism on one CPU-bound task.

Techniques compared against a sequential baseline:
  1. threads          — blocked by the GIL for CPU work (no speedup)
  2. multiprocessing  — separate processes, separate GILs (real speedup)
  3. asyncio          — cooperative multitasking; concurrency, not
                        parallelism (no speedup for pure computation)
  4. subinterpreters  — isolated interpreters, one GIL each, inside a
                        single process (Python 3.14+ InterpreterPoolExecutor)

Run:  python benchmark.py
"""

import asyncio
import concurrent.futures
import multiprocessing
import sys
import threading
import time

from workload import LIMIT, N_TASKS, count_primes


def timed(fn):
    start = time.perf_counter()
    results = fn()
    elapsed = time.perf_counter() - start
    return elapsed, results


# ----------------------------------------------------------------- baseline
def run_sequential():
    return [count_primes(LIMIT) for _ in range(N_TASKS)]


# ------------------------------------------------------------------ threads
def run_threads():
    results = [None] * N_TASKS

    def worker(i):
        results[i] = count_primes(LIMIT)

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(N_TASKS)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return results


# ------------------------------------------------------------ multiprocessing
def run_processes():
    with multiprocessing.Pool(processes=N_TASKS) as pool:
        return pool.map(count_primes, [LIMIT] * N_TASKS)


# ------------------------------------------------------------------ asyncio
async def _async_task():
    # Note: no await inside count_primes — a CPU-bound coroutine never
    # yields, so these "concurrent" tasks actually run back to back.
    return count_primes(LIMIT)


def run_asyncio():
    async def gather():
        return await asyncio.gather(*[_async_task() for _ in range(N_TASKS)])

    return asyncio.run(gather())


# ------------------------------------------------------------ subinterpreters
def run_subinterpreters():
    """Requires Python 3.14+ (concurrent.futures.InterpreterPoolExecutor)."""
    executor_cls = getattr(concurrent.futures, "InterpreterPoolExecutor", None)
    if executor_cls is None:
        raise RuntimeError(
            f"InterpreterPoolExecutor not available on Python "
            f"{sys.version_info.major}.{sys.version_info.minor} (needs 3.14+)"
        )
    with executor_cls(max_workers=N_TASKS) as pool:
        return list(pool.map(count_primes, [LIMIT] * N_TASKS))


def gil_status():
    checker = getattr(sys, "_is_gil_enabled", None)
    if checker is None:
        return "GIL enabled (standard build)"
    return "GIL enabled" if checker() else "GIL DISABLED (free-threaded build)"


def main():
    print(f"Python {sys.version.split()[0]} — {gil_status()}")
    print(f"Workload: count primes below {LIMIT:,} x {N_TASKS} tasks\n")

    benches = [
        ("sequential (baseline)", run_sequential),
        ("threads", run_threads),
        ("multiprocessing", run_processes),
        ("asyncio coroutines", run_asyncio),
        ("subinterpreters", run_subinterpreters),
    ]

    baseline = None
    rows = []
    for name, fn in benches:
        try:
            elapsed, results = timed(fn)
        except RuntimeError as exc:
            rows.append((name, None, f"skipped: {exc}"))
            continue
        assert len(set(results)) == 1, "all tasks must agree on the answer"
        if baseline is None:
            baseline = elapsed
        rows.append((name, elapsed, f"{baseline / elapsed:.2f}x"))

    print(f"{'technique':<24} {'time (s)':>10} {'speedup':>10}")
    print("-" * 56)
    for name, elapsed, note in rows:
        if elapsed is None:
            print(f"{name:<24} {'-':>10}   {note}")
        else:
            print(f"{name:<24} {elapsed:>10.2f} {note:>10}")

    print(
        "\nExpected pattern (standard GIL build): only multiprocessing and\n"
        "subinterpreters achieve real parallel speedup; threads and asyncio\n"
        "match the baseline because the GIL serializes CPU-bound bytecode.\n"
        "On a free-threaded (GIL-disabled) build, threads speed up too."
    )


if __name__ == "__main__":
    # The __main__ guard is required: multiprocessing re-imports this
    # module in child processes on Windows and macOS (spawn start method).
    main()
