#!/usr/bin/env python
"""Cube-and-conquer SAT check for Erdős #688 with per-cube DRAT certificates.

Written independently of src/cover688.cpp (no code or search tree shared).

Problem: primes P = {q <= p <= n prime} minus --exclude, target T ⊆ [1, n]
(default [1, n]).  Is there a choice a_p (mod p), p in P, covering T?

Cubes.  A cube fixes the residues of the k smallest primes of P
(a_{P[0]} = r_0, ..., a_{P[k-1]} = r_{k-1}).  The cube tree starts from the
empty cube; a cube that is not closed is split on the next prime P[k] over
ALL its residues.  Every cover of T assigns every prime some residue, so the
leaves of the tree are exhaustive.  With --sym (only allowed when T is
symmetric under x -> n+1-x) the first prime P[0] takes only residues r with
r <= s(r), s(r) = (n+1-r) mod P[0]; this is sound because reflecting a cover
(a_p -> (n+1-a_p) mod p) gives a cover, and one of r, s(r) is kept.

For a cube c let U = T minus the classes fixed by c and R = P[k:].
For p in R and residue r let cnt_p(r) = |U ∩ {x : x ≡ r (mod p)}| and
g_p = max_r cnt_p(r).

Closure rules for a cube (each one is a proof that no cover extends c):
  'empty' : some x in U has no prime of R at all (only possible if R = {}).
  'cap'   : sum_{p in R} g_p < |U|   (union bound; lemma below).
  'drat'  : CaDiCaL 1.9.5 proves the cube CNF  G_c = F_c ∧ K_c  unsatisfiable
            and drat-trim verifies the DRAT proof against the written CNF.
            (CNF and proof are written to --workdir and deleted after a
            successful check unless --keep.)
A cube whose CNF is solved SAT yields a cover (checked directly here).
A cube that exceeds --budget conflicts is split.

The CNF of a cube.
  F_c (restriction of the problem to the cube):
    y_{p,r} for p in R and r with cnt_p(r) >= 1;
    at-most-one per p (pairwise);
    for every x in U: OR_{p in R} y_{p, x mod p}.
  K_c (implied capacity constraint):
    w_{p,k} for p in R, 1 <= k <= g_p, with clauses
        -w_{p,k} ∨ OR_{r : cnt_p(r) >= k} y_{p,r},
    and "at least |U| of the w's are true" (pysat CardEnc totalizer).
Lemma (soundness).  If a cover {a_p} of T extends c, then G_c is satisfiable:
  put y_{p,a_p} = 1 when cnt_p(a_p) >= 1 (else no y_p true), and
  w_{p,k} = [cnt_p(a_p) >= k].  AMO and the w-clauses hold; every x in U is
  covered by some p in R (primes of c do not cover U by definition), so the
  covering clauses hold, and sum_p cnt_p(a_p) >= |U| (union bound), i.e.
  sum of the w's = sum_p cnt_p(a_p) >= |U|; the totalizer is satisfiable by
  the correctness of the cardinality encoding.  Same union bound gives 'cap'.
So: drat-trim certifies "G_c unsatisfiable"; the implication "cover extends c
⇒ G_c satisfiable" is the lemma above (not machine-checked).

--shuffle s (s > 0) randomises the order in which sibling cubes are explored
(all residues are still enumerated), useful when searching for a cover.

Usage: sat688cc.py n q [--exclude p]... [--target bits] [--sym] [--budget B] [--shuffle s]
       [--drat-trim PATH] [--workdir DIR] [--keep] [--nodrat]
Output: final line  RESULT ... status=COVER witness=... | status=NOCOVER ...
"""
import os
import sys
import time
import shutil
import subprocess


def is_prime(p):
    if p < 2:
        return False
    d = 2
    while d * d <= p:
        if p % d == 0:
            return False
        d += 1
    return True


def cube_cnf(n, R, U):
    """Return (nvars, clauses, yvar) for G_c, or None if 'cap', or 'empty'."""
    Uset = set(U)
    cnt = {}
    g = {}
    for p in R:
        c = [0] * p
        for x in U:
            c[x % p] += 1
        cnt[p] = c
        g[p] = max(c) if c else 0
    if any(not R for _ in U[:1]):
        return "empty"
    if sum(g.values()) < len(U):
        return "cap"
    nv = 0
    yv = {}
    for p in R:
        for r in range(p):
            if cnt[p][r] >= 1:
                nv += 1
                yv[(p, r)] = nv
    cl = []
    for p in R:
        rs = [yv[(p, r)] for r in range(p) if (p, r) in yv]
        for i in range(len(rs)):
            for j in range(i + 1, len(rs)):
                cl.append([-rs[i], -rs[j]])
    for x in U:
        cl.append([yv[(p, x % p)] for p in R])
    W = []
    for p in R:
        for k in range(1, g[p] + 1):
            nv += 1
            W.append(nv)
            cl.append([-nv] + [yv[(p, r)] for r in range(p) if cnt[p][r] >= k])
    from pysat.card import CardEnc, EncType
    enc = CardEnc.atleast(lits=W, bound=len(U), top_id=nv, encoding=EncType.totalizer)
    cl.extend(enc.clauses)
    nv = max(nv, enc.nv)
    return nv, cl, yv


def main():
    a = sys.argv
    n, q = int(a[1]), int(a[2])
    excl = [int(a[i + 1]) for i in range(len(a)) if a[i] == "--exclude"]
    target = a[a.index("--target") + 1] if "--target" in a else None
    budget = int(a[a.index("--budget") + 1]) if "--budget" in a else 20000
    dt_path = a[a.index("--drat-trim") + 1] if "--drat-trim" in a else None
    workdir = a[a.index("--workdir") + 1] if "--workdir" in a else "."
    keep = "--keep" in a
    nodrat = "--nodrat" in a
    sym = "--sym" in a
    shuffle = int(a[a.index("--shuffle") + 1]) if "--shuffle" in a else 0
    import random
    rng = random.Random(shuffle)
    P = [p for p in range(q, n + 1) if is_prime(p) and p not in excl]
    T = list(range(1, n + 1)) if target is None else [x for x in range(1, n + 1) if target[x - 1] == "1"]
    if sym and any((n + 1 - x) not in set(T) for x in T):
        sys.exit("--sym refused: target not symmetric")
    if not nodrat and not dt_path:
        sys.exit("give --drat-trim PATH or --nodrat")
    os.makedirs(workdir, exist_ok=True)
    from pysat.solvers import Cadical195
    from pysat.solvers import pysolvers  # noqa
    t0 = time.time()
    stats = {"cubes": 0, "split": 0, "empty": 0, "cap": 0, "drat": 0, "unsat_nodrat": 0,
             "maxconf": 0, "drat_bytes": 0, "drat_time": 0.0}
    stack = [()]
    witness = None
    last = t0
    while stack:
        cube = stack.pop()
        stats["cubes"] += 1
        if time.time() - last > 60:
            last = time.time()
            print("progress t=%.0f stack=%d cube=%s %s" % (last - t0, len(stack), cube, stats), file=sys.stderr, flush=True)
        k = len(cube)
        fixed = dict(zip(P[:k], cube))
        U = [x for x in T if not any(x % p == r for p, r in fixed.items())]
        R = P[k:]
        if not U:
            witness = dict(fixed)
            break
        res = cube_cnf(n, R, U)
        if res == "empty":
            stats["empty"] += 1
            continue
        if res == "cap":
            stats["cap"] += 1
            continue
        nv, cl, yv = res
        proof_on = not nodrat
        s = Cadical195(bootstrap_with=cl, with_proof=proof_on)
        s.conf_budget(budget)
        r = s.solve_limited()
        st = s.accum_stats()
        conf = st.get("conflicts", 0)
        if r is None:
            s.delete()
            stats["split"] += 1
            p = P[k]
            order = list(reversed(range(p)))
            if shuffle:
                rng.shuffle(order)  # order of exploration only; all residues are still pushed
            for rr in order:
                if k == 0 and sym and (n + 1 - rr) % p < rr:
                    continue
                stack.append(cube + (rr,))
            continue
        stats["maxconf"] = max(stats["maxconf"], conf)
        if r:
            m = set(l for l in s.get_model() if l > 0)
            witness = dict(fixed)
            for (p, rr), v in yv.items():
                if v in m:
                    witness[p] = rr
            s.delete()
            break
        if nodrat:
            stats["unsat_nodrat"] += 1
            s.delete()
            continue
        cnf_f = os.path.join(workdir, "cube.cnf")
        prf_f = os.path.join(workdir, "cube.drat")
        with open(cnf_f, "w") as f:
            f.write("p cnf %d %d\n" % (nv, len(cl)))
            for c in cl:
                f.write(" ".join(map(str, c)) + " 0\n")
        pysolvers.flushpr(s.prfp)
        s.prfile.seek(0)
        with open(prf_f, "wb") as f:
            shutil.copyfileobj(s.prfile, f)
        s.delete()
        stats["drat_bytes"] += os.path.getsize(prf_f)
        t1 = time.time()
        out = subprocess.run([dt_path, cnf_f, prf_f, "-t", "3600"], capture_output=True, text=True).stdout
        stats["drat_time"] += time.time() - t1
        if not any(l.strip() == "s VERIFIED" for l in out.split("\n")):
            print("DRAT_FAIL cube=%s" % (cube,), flush=True)
            shutil.copy(cnf_f, cnf_f + ".fail")
            shutil.copy(prf_f, prf_f + ".fail")
            print("RESULT n=%d q=%d status=ERROR" % (n, q), flush=True)
            sys.exit(1)
        stats["drat"] += 1
        if not keep:
            os.remove(cnf_f)
            os.remove(prf_f)
    tt = time.time() - t0
    tag = "n=%d q=%d nprimes=%d%s%s%s budget=%d" % (
        n, q, len(P), (" exclude=" + ",".join(map(str, excl))) if excl else "",
        " target=custom" if target else "", " sym" if sym else "", budget)
    st = " ".join("%s=%s" % (k_, (round(v, 2) if isinstance(v, float) else v)) for k_, v in stats.items())
    if witness is not None:
        wit = {p: witness.get(p, 0) for p in P}
        ok = all(any((x - wit[p]) % p == 0 for p in P) for x in T)
        print("RESULT %s %s time=%.2f status=%s witness=%s" % (
            tag, st, tt, "COVER" if ok else "ERROR_BADMODEL",
            ",".join("%d:%d" % (p, wit[p]) for p in P)), flush=True)
    else:
        print("RESULT %s %s time=%.2f status=NOCOVER%s" % (
            tag, st, tt, "" if not nodrat else "(nodrat)"), flush=True)


if __name__ == "__main__":
    main()
