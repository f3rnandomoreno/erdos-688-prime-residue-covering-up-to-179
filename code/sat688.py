#!/usr/bin/env python
"""Independent SAT check for Erdős #688 coverings (pysat + CaDiCaL 1.9.5).

Plain model, written directly from the definition (no pruning):
  y_{p,r}  (p prime in P, 0 <= r < p)   : "a_p = r"
  at-most-one per p                       : pairwise clauses  (-y_{p,r} | -y_{p,s})
  covering, for every x in T              : OR_{p in P} y_{p, x mod p}
P = primes in [q, n] minus --exclude ones; T = [1, n] unless --target bitstring.
A model gives a cover (unassigned primes may take any residue); UNSAT means
no cover exists.  There is no symmetry breaking unless --sym is given:
  --sym adds unit clauses -y_{q0,r} for the smallest prime q0 of P and every r
  with s(r) < r, where s(r) = (n+1-r) mod q0.  Sound when T is symmetric
  under x -> n+1-x: reflecting a cover (a_p -> (n+1-a_p) mod p) gives a cover,
  and one of r, s(r) is allowed.  The script refuses --sym for asymmetric T.

Usage:
  sat688.py n q [--exclude p ...] [--target 0101..] [--sym]
            [--dimacs f.cnf] [--proof f.drat]
With --proof CaDiCaL's binary DRAT proof is saved (check with drat-trim against
the --dimacs file).  Output: one line  SAT ... witness=p:a,...  or  UNSAT ...
"""
import os
import sys
import time
import shutil


def is_prime(p):
    if p < 2:
        return False
    d = 2
    while d * d <= p:
        if p % d == 0:
            return False
        d += 1
    return True


def build(n, P, T, sym):
    var = {}
    nv = 0
    for p in P:
        for r in range(p):
            nv += 1
            var[(p, r)] = nv
    clauses = []
    for p in P:
        for r in range(p):
            for s in range(r + 1, p):
                clauses.append([-var[(p, r)], -var[(p, s)]])
    for x in T:
        clauses.append([var[(p, x % p)] for p in P])
    if sym and P:
        q0 = P[0]
        for r in range(q0):
            if (n + 1 - r) % q0 < r:
                clauses.append([-var[(q0, r)]])
    return nv, var, clauses


def main():
    a = sys.argv
    n, q = int(a[1]), int(a[2])
    excl = [int(a[i + 1]) for i in range(len(a)) if a[i] == "--exclude"]
    dimacs = a[a.index("--dimacs") + 1] if "--dimacs" in a else None
    proof = a[a.index("--proof") + 1] if "--proof" in a else None
    target = a[a.index("--target") + 1] if "--target" in a else None
    sym = "--sym" in a
    P = [p for p in range(q, n + 1) if is_prime(p) and p not in excl]
    if target is None:
        T = list(range(1, n + 1))
    else:
        assert len(target) == n
        T = [x for x in range(1, n + 1) if target[x - 1] == "1"]
    if sym:
        Ts = set(T)
        if any((n + 1 - x) not in Ts for x in T):
            sys.exit("--sym refused: target not symmetric")
    nv, var, clauses = build(n, P, T, sym)
    if dimacs:
        with open(dimacs, "w") as f:
            f.write("p cnf %d %d\n" % (nv, len(clauses)))
            for c in clauses:
                f.write(" ".join(map(str, c)) + " 0\n")
    from pysat.solvers import Cadical195
    from pysat.solvers import pysolvers  # noqa
    t0 = time.time()
    s = Cadical195(bootstrap_with=clauses, with_proof=bool(proof))
    r = s.solve()
    t = time.time() - t0
    tag = "n=%d q=%d nprimes=%d%s%s%s vars=%d clauses=%d time=%.2f" % (
        n, q, len(P), (" exclude=" + ",".join(map(str, excl))) if excl else "",
        " target=custom" if target else "", " sym" if sym else "", nv, len(clauses), t)
    if r:
        m = set(l for l in s.get_model() if l > 0)
        wit = []
        for p in P:
            rs = [r_ for r_ in range(p) if var[(p, r_)] in m]
            wit.append("%d:%d" % (p, rs[0] if rs else 0))
        print("SAT %s witness=%s" % (tag, ",".join(wit)), flush=True)
    else:
        print("UNSAT %s" % tag, flush=True)
        if proof:
            pysolvers.flushpr(s.prfp)
            s.prfile.seek(0)
            with open(proof, "wb") as f:
                shutil.copyfileobj(s.prfile, f)
            print("binary DRAT proof saved to %s (%d bytes)" % (proof, os.path.getsize(proof)), flush=True)
    s.delete()


if __name__ == "__main__":
    main()
