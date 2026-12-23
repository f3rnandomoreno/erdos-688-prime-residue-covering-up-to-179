#!/usr/bin/env python3
"""Cross-check of the two methods (standard library only, python3 -I).

For every n in logs/cpp_summary.tsv:
  * C++: L_c = L(n), q' = next prime after L_c; C++ refuted every candidate
    above L_c (column refuted_candidates) and found the witness.
  * SAT: from logs/sat_summary.tsv: the candidates refuted by the DRAT-checked
    cube-and-conquer run, and L_s if the SAT side also found a cover.
Reports, per n, one of
  BOTH      : q' refuted by both methods (or q' fails the capacity bound, or q' > n)
              and, if the SAT side found a cover, L_s == L_c;
  CPP_ONLY  : no SAT run for this n;
  MISMATCH  : any disagreement (must not happen).
Also re-verifies every witness of witnesses.txt and logs/sat_witnesses.txt.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)  # package root (code/ is one level below)
LOG = os.environ.get("LOG688", os.path.join(ROOT, "logs"))


def is_prime(p):
    return p >= 2 and all(p % d for d in range(2, int(p ** 0.5) + 1))


def rows(fn):
    r = {}
    for l in open(os.path.join(LOG, fn)):
        if l[:1].isdigit():
            t = l.rstrip("\n").split("\t")
            r[int(t[0])] = t
    return r


def wit_ok(line):
    t = line.split()
    n, L = int(t[0]), int(t[1])
    a = {int(x.split(":")[0]): int(x.split(":")[1]) for x in t[2:]}
    primes = [p for p in range(L, n + 1) if is_prime(p)]
    return n, L, sorted(a) == primes and all(any((x - a[p]) % p == 0 for p in primes) for x in range(1, n + 1))


def main():
    C, S = rows("cpp_summary.tsv"), rows("sat_summary.tsv")
    W = {}
    for fn in (os.path.join(ROOT, "witnesses.txt"), os.path.join(LOG, "sat_witnesses.txt")):
        for l in open(fn):
            if l[:1].isdigit():
                n, L, ok = wit_ok(l)
                W.setdefault(n, []).append((L, ok, os.path.basename(fn)))
    counts = {}
    for n in sorted(C):
        c = C[n]
        Lc = int(c[1])
        qn = int(c[2])
        primes = [p for p in range(2, n + 1) if is_prime(p)]
        cap = sum(-(-n // p) for p in primes if p >= qn) if qn <= n else 0
        wl = W.get(n, [])
        w_ok = any(L == Lc and ok and f == "witnesses.txt" for L, ok, f in wl)
        bad_w = [x for x in wl if not x[1]]
        if n not in S:
            tag = "CPP_ONLY"
            note = "C++ only"
        else:
            s = S[n]
            refs = [int(x) for x in s[-1].split(",") if x.strip().isdigit()]
            sat_ref = qn > n or cap < n or qn in refs
            Ls = int(s[1]) if s[1].isdigit() else None
            ok = sat_ref and (Ls is None or Ls == Lc)
            tag = "BOTH" if ok else "MISMATCH"
            note = "SAT refuted %s; SAT cover %s" % (refs, Ls if Ls else "not re-found")
        if not w_ok or bad_w:
            tag = "MISMATCH"
            note += " WITNESS PROBLEM %s" % (wl,)
        counts[tag] = counts.get(tag, 0) + 1
        print("n=%d L=%d q'=%d %s (%s)" % (n, Lc, qn, tag, note))
    print("SUMMARY %s" % counts)


if __name__ == "__main__":
    main()
