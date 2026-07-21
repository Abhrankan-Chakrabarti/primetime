#!/usr/bin/env python3
"""
PrimeTime - Fast prime toolkit CLI
"""

import sys
import time
import json
import math
from pathlib import Path
from typing import List, Union

def is_prime(n: int) -> bool:
    """Deterministic Miller-Rabin for n < 2^64."""
    if n < 2:
        return False
    if n in (2, 3, 5, 7):
        return True
    if n % 2 == 0 or n % 3 == 0 or n % 5 == 0 or n % 7 == 0:
        return False

    r, d = 0, n - 1
    while d % 2 == 0:
        r += 1
        d //= 2

    witnesses = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37]
    for a in witnesses:
        if a >= n:
            break
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(r - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                break
        else:
            return False
    return True

def true_segmented_sieve(limit: int, count_only: bool = False, show_progress: bool = False) -> Union[int, List[int]]:
    """Optimized segmented sieve with safe progress tracking for both count and array modes."""
    if limit < 2:
        return 0 if count_only else []
    if limit == 2:
        return 1 if count_only else [2]

    sqrt_lim = int(math.isqrt(limit))
    base_sieve = [True] * ((sqrt_lim + 1) // 2)
    base_primes = []

    for i in range(1, len(base_sieve)):
        if base_sieve[i]:
            p = 2 * i + 1
            base_primes.append(p)
            for j in range((p * p) // 2, len(base_sieve), p):
                base_sieve[j] = False

    if count_only:
        prime_count = 1 + base_sieve[1:].count(True)
    else:
        primes = [2] + [2 * i + 1 for i in range(1, len(base_sieve)) if base_sieve[i]]

    segment_size = max(32768, sqrt_lim)
    low = sqrt_lim + 1
    if low % 2 == 0:
        low += 1

    segment_counter = 0

    while low <= limit:
        high = min(low + segment_size * 2 - 1, limit)
        seg_len = (high - low) // 2 + 1
        segment = [True] * seg_len

        for p in base_primes:
            if p * p > high:
                break
            start = ((low + p - 1) // p) * p
            if start % 2 == 0:
                start += p
            start = max(p * p, start)
            
            idx = (start - low) // 2
            while idx < seg_len:
                segment[idx] = False
                idx += p

        if count_only:
            prime_count += segment.count(True)
        else:
            for i in range(seg_len):
                if segment[i]:
                    val = low + 2 * i
                    if val <= limit:
                        primes.append(val)

        # Unified progress reporting for all operational modes
        if show_progress and segment_counter % 32 == 0:
            percent = min(100, int((high / limit) * 100))
            print(f"⏳ Progress: {percent:3d}% | Current Checked Bound: ~{high:,}", end="\r")

        segment_counter += 1
        low = high + 1
        if low % 2 == 0:
            low += 1

    if show_progress:
        print(" " * 70, end="\r")  # Clean line buffer completely across standard shells

    return prime_count if count_only else [p for p in primes if p <= limit]

def main():
    cmd = Path(sys.argv[0]).name.lower()
    args = sys.argv[1:]

    print("🦊 PrimeTime Toolkit\n")

    if not args:
        print("Commands: test <n> | generate <limit> [--count|-c] [--progress|-p] | history")
        return

    has_explicit_sub = args[0].lower() in ("test", "t", "generate", "gen", "sieve", "g", "history")
    sub = args[0].lower() if has_explicit_sub else ""

    # === TEST ===
    if sub in ("test", "t") or "test" in cmd:
        try:
            target_pool = args[1:] if has_explicit_sub else args
            numeric = [x for x in target_pool if not x.startswith('-')]
            
            if not numeric:
                raise ValueError("No target number provided")
                
            n = int(numeric[0])
            start = time.perf_counter()
            result = is_prime(n)
            elapsed = time.perf_counter() - start
            print(f"{n:,} is {'prime' if result else 'composite'}")
            print(f"Time: {elapsed:.6f}s")
        except (ValueError, IndexError) as e:
            print("Usage: test <number>")
            if str(e):
                print(f"Error: {e}")

    # === GENERATE ===
    elif sub in ("generate", "gen", "sieve", "g") or any(x in cmd for x in ["gen", "sieve"]):
        try:
            target_pool = args[1:] if has_explicit_sub else args
            numeric = [x for x in target_pool if not x.startswith('-')]
            
            if not numeric:
                raise ValueError("No limit provided")
                
            limit = int(numeric[0])
            count_only = "--count" in args or "-c" in args
            show_progress = "--progress" in args or "-p" in args

            if limit > 100_000_000 and not count_only:
                print("⚠️ Large limit without --count — full list may consume lots of RAM.")

            start = time.perf_counter()
            result = true_segmented_sieve(limit, count_only=count_only, show_progress=show_progress)
            elapsed = time.perf_counter() - start

            total = result if count_only else len(result)
            print(f"Found {total:,} primes ≤ {limit:,}")
            print(f"Time: {elapsed:.3f}s")

            if not count_only:
                out_path = f"primes_up_to_{limit}.json"
                with open(out_path, "w") as f:
                    json.dump(result[:2000], f, separators=(',', ':'))
                print(f"Saved first 2000 primes to {out_path}")
            else:
                print("Count-only mode: No list allocated → RAM efficient.")
        except (ValueError, IndexError) as e:
            print("Usage: generate <limit> [--count | -c] [--progress | -p]")
            if str(e):
                print(f"Error: {e}")

    # === HISTORY ===
    elif sub == "history" or "history" in cmd:
        print("Did you know?")
        print("• Eratosthenes created the sieve ~200 BC")
        print("• Segmented sieves reduce memory to O(√N)")
        print("• The current record Mersenne prime has over 41 million digits")
    else:
        print("Unknown command. Try: test, generate, history")

if __name__ == "__main__":
    main()
