#!/usr/bin/env python3
"""Small control: cover688 against brute force (standard library only).

For random small instances (n in [4, 24], q in {2, 3, 5}, random primes
excluded), enumerate ALL residue tuples to decide whether [1, n] can be
covered, and compare with cover688 in its table configuration (--prefix 99)
and with every pruning rule switched off.
Usage: python3 -I brute_cover688.py PATH_TO_cover688 [trials] [seed]
Last line: "tested T mismatches 0 cover/nocover A B" on success.
"""
import itertools
import random
import subprocess
import sys


def primes(a, b):
    return [p for p in range(max(2, a), b + 1) if all(p % d for d in range(2, int(p ** 0.5) + 1))]


def brute(n, P):
    for t in itertools.product(*[range(p) for p in P]):
        if all(any(x % p == r for p, r in zip(P, t)) for x in range(1, n + 1)):
            return True
    return False


def main():
    exe = sys.argv[1]
    trials = int(sys.argv[2]) if len(sys.argv) > 2 else 200
    rng = random.Random(int(sys.argv[3]) if len(sys.argv) > 3 else 688)
    tested = mism = 0
    stat = {True: 0, False: 0}
    for _ in range(trials):
        n = rng.randint(4, 24)
        q = rng.choice([2, 2, 3, 3, 5])
        P = primes(q, n)
        ex = [p for p in P if rng.random() < 0.25]
        P2 = [p for p in P if p not in ex]
        size = 1
        for p in P2:
            size *= p
        if not P2 or size > 3e5:
            continue
        b = brute(n, P2)
        exargs = sum((["--exclude", str(p)] for p in ex), [])
        for opts in (["--prefix", "99"], ["--prefix", "0", "--nofilter", "--noforbid", "--nosym"]):
            out = subprocess.run([exe, str(n), str(q)] + exargs + opts, capture_output=True, text=True).stdout
            m = "status=COVER" in out
            if m != b or ("status=NOCOVER" not in out and not m):
                mism += 1
                print("MISMATCH", n, q, ex, b, out.strip())
        tested += 1
        stat[b] += 1
    print("tested", tested, "mismatches", mism, "cover/nocover", stat[True], stat[False])
    sys.exit(1 if mism else 0)


if __name__ == "__main__":
    main()
