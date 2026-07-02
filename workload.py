"""The CPU-bound workload every technique is benchmarked against.

It lives in its own module (not defined inline) so that:
* multiprocessing can pickle it on every platform, including Windows;
* subinterpreters can import it into their isolated interpreter.
"""


def count_primes(limit):
    """Count primes below ``limit`` by trial division.

    Deliberately naive: the goal is a pure-Python, GIL-holding,
    CPU-saturating loop, not an efficient sieve.
    """
    count = 0
    for n in range(2, limit):
        is_prime = True
        d = 2
        while d * d <= n:
            if n % d == 0:
                is_prime = False
                break
            d += 1
        if is_prime:
            count += 1
    return count


# Default problem size: two independent chunks of the same task.
LIMIT = 120_000
N_TASKS = 2
