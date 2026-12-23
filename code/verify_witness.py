#!/usr/bin/env python3
"""Standalone witness checker for Erdős #688 (standard library only).

Reads witnesses.txt; each non-comment line is
    n L p1:a1 p2:a2 ...
and checks: (i) the listed moduli are exactly the primes p with L <= p <= n
(primality by trial division), (ii) L is prime, (iii) every x in [1, n]
satisfies x ≡ a_p (mod p) for some listed p.  Prints one line per n and a
final PASS/FAIL.  Usage: python3 -I verify_witness.py [witnesses.txt]
"""
import sys


def is_prime(p):
    return p >= 2 and all(p % d for d in range(2, int(p ** 0.5) + 1))


def check(n, L, pairs):
    if not is_prime(L):
        return "L not prime"
    primes = [p for p in range(L, n + 1) if is_prime(p)]
    if sorted(pairs) != primes:
        return "moduli are not the primes in [L, n]"
    for x in range(1, n + 1):
        if not any((x - a) % p == 0 for p, a in pairs.items()):
            return "x=%d uncovered" % x
    return None


def main():
    fn = sys.argv[1] if len(sys.argv) > 1 else "witnesses.txt"
    ok = True
    cnt = 0
    for line in open(fn):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        t = line.split()
        n, L = int(t[0]), int(t[1])
        pairs = {}
        for tok in t[2:]:
            p, a = tok.split(":")
            p, a = int(p), int(a)
            if p in pairs:
                print("n=%d duplicate modulus %d FAIL" % (n, p))
                ok = False
            pairs[p] = a % p
        err = check(n, L, pairs)
        cnt += 1
        print("n=%d L>=%d %s" % (n, L, "ok" if err is None else "FAIL: " + err))
        ok = ok and err is None
    print("%s (%d witnesses)" % ("PASS" if ok else "FAIL", cnt))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
