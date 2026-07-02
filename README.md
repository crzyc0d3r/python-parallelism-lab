# python-parallelism-lab

A single-file benchmark that puts Python's four routes to concurrency — **threads, multiprocessing, asyncio coroutines, and subinterpreters** — side by side on the same CPU-bound task, so you can see (not just read) which ones deliver real parallelism.

## Why

By default Python executes bytecode on one core, no matter how many your machine has: the Global Interpreter Lock (GIL) lets only one thread run Python bytecode at a time. The four escape hatches solve *different* problems, and picking the wrong one wastes hours:

| Technique | Parallel for CPU work? | Sweet spot |
|---|---|---|
| Threads | No (GIL) — but the GIL releases on I/O | I/O-bound work, shared memory |
| Multiprocessing | **Yes** (own process, own GIL) | CPU-bound work, fault isolation; pays startup + IPC cost |
| Asyncio coroutines | No — concurrency, not parallelism | Thousands of concurrent I/O operations |
| Subinterpreters | **Yes** (own GIL, one process) | CPU parallelism with less overhead than processes; `InterpreterPoolExecutor` needs Python 3.14+, still experimental |

The benchmark counts primes by trial division (a pure-Python, GIL-holding loop), runs the same two tasks with each technique, verifies all techniques compute the same answer, and prints a timing/speedup table. On a free-threaded (GIL-disabled, 3.13+) build the picture changes — threads become viable for CPU work — and the script detects and reports that via `sys._is_gil_enabled()`.

## Code map

| File | Responsibility |
|---|---|
| `workload.py` | The CPU-bound task (`count_primes`) in its own module so multiprocessing can pickle it on Windows/macOS spawn and subinterpreters can import it. Problem-size constants. |
| `benchmark.py` | Runners for baseline / threads / processes / asyncio / subinterpreters, timing harness, GIL-status detection, results table. Subinterpreters skip gracefully before Python 3.14. |

## Run

```bash
python benchmark.py
```

Typical output on a standard (GIL) build:

```
technique                  time (s)    speedup
--------------------------------------------------------
sequential (baseline)          4.10      1.00x
threads                        4.15      0.99x
multiprocessing                2.20      1.86x
asyncio coroutines             4.11      1.00x
subinterpreters                2.35      1.74x   (or skipped before 3.14)
```

Tune the workload in `workload.py` (`LIMIT`, `N_TASKS`) if the run is too fast or too slow on your machine.

## Decision guide

```mermaid
flowchart TD
    A[What is the bottleneck?] -->|I/O bound| B{How much concurrency?}
    B -->|a handful of tasks,<br/>shared memory helps| T[Threads]
    B -->|thousands of<br/>connections| C[Asyncio coroutines]
    A -->|CPU bound| D{Isolation vs overhead}
    D -->|need fault isolation,<br/>overhead acceptable| P[Multiprocessing]
    D -->|lighter weight,<br/>Python 3.14+, experimental| S[Subinterpreters]
    A -->|CPU bound on a<br/>free-threaded build| T
```

## Related reading

- [PEP 703 — Making the GIL optional](https://peps.python.org/pep-0703/) (free-threaded builds)
- [PEP 734 — Multiple interpreters in the stdlib](https://peps.python.org/pep-0734/)
- [`concurrent.futures.InterpreterPoolExecutor` docs](https://docs.python.org/3.14/library/concurrent.futures.html#interpreterpoolexecutor)
