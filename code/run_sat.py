#!/usr/bin/env python3
"""Driver for method (b): SAT (CaDiCaL 1.9.5 via pysat) + drat-trim.

Mode "cc" (default): determine L(n) with sat688cc.py, independently of the
C++ program: candidates q = primes with capacity sum_{p>=q} ceil(n/p) >= n,
in decreasing order (the C++ table is read only as a HINT for which
candidate is expected to have a cover: that one is first searched without
proofs, since a found cover is checked directly; every NOCOVER claim always
comes from a DRAT-checked run); each one is run through the cube-and-conquer SAT check
(every UNSAT cube CNF is DRAT-checked by drat-trim).  The first COVER gives
L(n); all larger candidates were refuted.  A run exceeding TL seconds is
recorded as TIMEOUT and the line is marked UNDETERMINED.
Mode "plain": for each n, take L(n) from logs/sat_summary.tsv (cc mode) and
try the PLAIN encoding (sat688.py, no cubes, no implied constraints, no
symmetry) on q' = next prime > L(n) with a full DRAT proof checked by
drat-trim, with timeout TL; this shows how far a fully plain certificate goes.
Checkpoint: n already in the summary file are skipped.
Usage: python3 -I run_sat.py cc|plain NMIN NMAX [TL]
Env: PY = python with python-sat (default python3), DRAT_TRIM, WORK, LOG688.
"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)  # package root (code/ is one level below)
LOG = os.environ.get("LOG688", os.path.join(ROOT, "logs"))
DT = os.environ.get("DRAT_TRIM", os.path.join(ROOT, "build", "drat-trim"))
PY = os.environ.get("PY", "python3")  # an interpreter with python-sat installed
FIND_TL = int(os.environ.get("FIND_TL", "150"))
WORK = os.environ.get("WORK", os.path.join(ROOT, "work"))


def is_prime(p):
    return p >= 2 and all(p % d for d in range(2, int(p ** 0.5) + 1))


def run(cmd, tl):
    t = time.time()
    try:
        out = subprocess.run(["nice", "-n", "15"] + cmd, capture_output=True, text=True, timeout=tl).stdout
    except subprocess.TimeoutExpired:
        out = "TIMEOUT %s" % " ".join(cmd[2:])
    return out.strip(), time.time() - t


def cc(nmin, nmax, tl):
    summ = os.path.join(LOG, "sat_summary.tsv")
    done = set()
    if os.path.exists(summ):
        done = {int(l.split()[0]) for l in open(summ) if l[:1].isdigit()}
    else:
        with open(summ, "w") as f:
            f.write("# n\tL\tnext_prime\tnext_refuted_by\tcubes\tcap\tdrat\tdrat_bytes\ttime_next\trefuted\n")
    hint = {}
    hf = os.path.join(LOG, "cpp_summary.tsv")
    if os.path.exists(hf):
        for l in open(hf):
            t = l.split("\t")
            if l[:1].isdigit() and t[1].isdigit():
                hint[int(t[0])] = int(t[1])
    for n in range(nmin, nmax + 1):
        if n in done:
            continue
        primes = [p for p in range(2, n + 1) if is_prime(p)]
        cap = {q: sum(-(-n // p) for p in primes if p >= q) for q in primes}
        cands = [q for q in reversed(primes) if cap[q] >= n]
        L, refuted, info, bad = None, [], {}, None
        for q in cands:
            base0 = [PY, "-I", os.path.join(HERE, "sat688cc.py"), str(n), str(q), "--sym"]
            base = base0 + ["--budget", "500"]
            if hint.get(n) == q:
                # Hint (from the C++ table) says a cover is expected: search first WITHOUT
                # proofs (faster); a COVER answer is a model, checked independently.  If that
                # search says NOCOVER, it is re-run below with DRAT so the claim is certified.
                found = nocover_seen = False
                for sd in (0, 1, 2, 3):
                    out, wall = run(base0 + ["--budget", "3000" if sd else "500", "--nodrat",
                                             "--shuffle", str(sd)], FIND_TL)
                    if "status=COVER" in out:
                        found = True
                        break
                    if "status=NOCOVER" in out:
                        nocover_seen = True  # hint contradicted: certify with DRAT below
                        break
                if not found and not nocover_seen:
                    bad = "FIND_TIMEOUT(%ds x4, no DRAT run attempted)" % FIND_TL
                    with open(os.path.join(LOG, "sat_runs.log"), "a") as f:
                        f.write("FINDTIMEOUT n=%d q=%d\n" % (n, q))
                    break
                if found:
                    line = [l for l in out.split("\n") if l.startswith("RESULT")][-1]
                    with open(os.path.join(LOG, "sat_runs.log"), "a") as f:
                        f.write(line + " wall=%.1f\n" % wall)
                    d = dict(tok.split("=", 1) for tok in line.split()[1:] if "=" in tok)
                    L = q
                    with open(os.path.join(LOG, "sat_witnesses.txt"), "a") as f:
                        f.write("%d %d %s\n" % (n, q, d["witness"].replace(",", " ")))
                    break
            out, wall = run(base + ["--drat-trim", DT, "--workdir", WORK], tl)
            line = [l for l in out.split("\n") if l.startswith("RESULT") or l.startswith("TIMEOUT")
                    or l.startswith("DRAT_FAIL")]
            line = line[-1] if line else "NOOUTPUT " + out[-200:]
            with open(os.path.join(LOG, "sat_runs.log"), "a") as f:
                f.write(line + " wall=%.1f\n" % wall)
            d = dict(tok.split("=", 1) for tok in line.split()[1:] if "=" in tok)
            st = d.get("status", "")
            if st == "COVER":
                L = q
                with open(os.path.join(LOG, "sat_witnesses.txt"), "a") as f:
                    f.write("%d %d %s\n" % (n, q, d["witness"].replace(",", " ")))
                break
            if st.startswith("NOCOVER"):
                refuted.append(q)
                info[q] = d
                continue
            bad = line.split()[0] if line else "?"
            break
        with open(summ, "a") as f:
            if L is None:
                f.write("%d\tUNDETERMINED(%s at q=%s)\t-\t-\t-\t-\t-\t-\t-\t%s\n" % (
                    n, bad, q, ",".join(map(str, refuted))))
            else:
                nxt = min(p for p in range(L + 1, 2 * n + 2) if is_prime(p))
                if nxt > n:
                    f.write("%d\t%d\t%d\tnone(q'>n)\t-\t-\t-\t-\t-\t%s\n" % (n, L, nxt, ",".join(map(str, refuted)) or "-"))
                elif nxt in info:
                    d = info[nxt]
                    f.write("%d\t%d\t%d\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n" % (
                        n, L, nxt, "cap-root" if d["cubes"] == "1" and d["cap"] == "1" else "cubes+drat",
                        d["cubes"], d["cap"], d["drat"], d["drat_bytes"], d["time"], ",".join(map(str, refuted))))
                else:
                    f.write("%d\t%d\t%d\tcapacity(C=%d<n)\t0\t0\t0\t0\t0\t%s\n" % (
                        n, L, nxt, cap[nxt], ",".join(map(str, refuted)) or "-"))
        print("n=%d L=%s refuted=%s" % (n, L, refuted), flush=True)


def plain(nmin, nmax, tl):
    Ls = {}
    for l in open(os.path.join(LOG, "sat_summary.tsv")):
        if l[:1].isdigit():
            t = l.split("\t")
            if t[1].isdigit():
                Ls[int(t[0])] = int(t[1])
    summ = os.path.join(LOG, "plain_drat.tsv")
    done = set()
    if os.path.exists(summ):
        done = {int(l.split()[0]) for l in open(summ) if l[:1].isdigit()}
    else:
        with open(summ, "w") as f:
            f.write("# n\tq'\tsolver\tsolve_time\tproof_bytes\tdrat_trim\tdrat_time\n")
    os.makedirs(WORK, exist_ok=True)
    cnf = os.path.join(WORK, "plain.cnf")
    prf = os.path.join(WORK, "plain.drat")
    for n in range(nmin, nmax + 1):
        if n in done or n not in Ls:
            continue
        q = min(p for p in range(Ls[n] + 1, 2 * n + 2) if is_prime(p))
        if q > n:
            continue
        for f_ in (cnf, prf):
            if os.path.exists(f_):
                os.remove(f_)
        out, wall = run([PY, "-I", os.path.join(HERE, "sat688.py"), str(n), str(q),
                         "--dimacs", cnf, "--proof", prf], tl)
        first = out.split("\n")[0]
        with open(os.path.join(LOG, "plain_runs.log"), "a") as f:
            f.write(first + " wall=%.1f\n" % wall)
        if first.startswith("UNSAT") and os.path.exists(prf):
            sz = os.path.getsize(prf)
            o2, w2 = run([DT, cnf, prf, "-t", "20000"], 25000)
            v = "s VERIFIED" if any(l.strip() == "s VERIFIED" for l in o2.split("\n")) else "NOT_VERIFIED"
            with open(os.path.join(LOG, "plain_runs.log"), "a") as f:
                f.write("DRAT n=%d q=%d bytes=%d result=%s time=%.1f\n" % (n, q, sz, v, w2))
            st = first.split("time=")[1].split()[0]
            row = "%d\t%d\tUNSAT\t%s\t%d\t%s\t%.1f\n" % (n, q, st, sz, v, w2)
        else:
            row = "%d\t%d\t%s\t-\t-\t-\t-\n" % (n, q, first.split()[0] if first else "?")
        with open(summ, "a") as f:
            f.write(row)
        print(row.strip(), flush=True)


if __name__ == "__main__":
    mode, nmin, nmax = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    tl = int(sys.argv[4]) if len(sys.argv) > 4 else 3600
    os.makedirs(LOG, exist_ok=True)
    (cc if mode == "cc" else plain)(nmin, nmax, tl)
