#!/usr/bin/env python3
"""Driver for method (a): determine L(n) with bin/cover688 (exact C++ search).

For each n in [NMIN, NMAX]:
  candidates = primes q <= n with capacity C_n(q) = sum_{q<=p<=n} ceil(n/p) >= n,
  in DECREASING order (primes failing the capacity bound admit no cover:
  a class mod p has at most ceil(n/p) points of [1, n]).
  For each candidate q:
    0. ten cheap randomised probes (seeds 1001..1010, 200000 nodes, prefix 7);
    1. exhaustive run (deterministic) with node limit NL1;
    2. if UNKNOWN: randomised restarts (seeds 1..NSEEDS, node limit NL2 each);
       these can only FIND covers;
    3. if still unknown: exhaustive run with node limit NL3 (0 = no limit).
  The first q with a cover is L(n); every larger candidate has been refuted
  exhaustively (status NOCOVER).  If some candidate stays UNKNOWN the line is
  marked UNDETERMINED.
Checkpoint: n already present in logs/cpp_summary.tsv are skipped.
Raw program output goes to logs/cpp_runs.log; witnesses to logs/cpp_witnesses.txt
(same format as witnesses.txt: "n L p:a ...").
Usage: python3 -I run_cpp.py NMIN NMAX [NL1 NSEEDS NL2 NL3]
"""
import os
import subprocess
import sys
import time

PREFIX_EX = 99  # exhaustive runs: pure prime branching (fastest refutations in tests)
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)  # package root (code/ is one level below)
BIN = os.environ.get("COVER688", os.path.join(ROOT, "build", "cover688"))
LOG = os.environ.get("LOG688", os.path.join(ROOT, "logs"))


def is_prime(p):
    return p >= 2 and all(p % d for d in range(2, int(p ** 0.5) + 1))


def run(args):
    t = time.time()
    out = subprocess.run(["nice", "-n", "15", BIN] + [str(a) for a in args],
                         capture_output=True, text=True).stdout.strip()
    with open(os.path.join(LOG, "cpp_runs.log"), "a") as f:
        f.write(out + "\n")
    d = dict(tok.split("=", 1) for tok in out.split()[1:] if "=" in tok)
    d["wall"] = time.time() - t
    return d


def main():
    nmin, nmax = int(sys.argv[1]), int(sys.argv[2])
    NL1 = int(sys.argv[3]) if len(sys.argv) > 3 else 20000000
    NSEEDS = int(sys.argv[4]) if len(sys.argv) > 4 else 40
    NL2 = int(sys.argv[5]) if len(sys.argv) > 5 else 1000000
    NL3 = int(sys.argv[6]) if len(sys.argv) > 6 else 0
    os.makedirs(LOG, exist_ok=True)
    summ = os.path.join(LOG, "cpp_summary.tsv")
    done = set()
    if os.path.exists(summ):
        for line in open(summ):
            if line[:1].isdigit():
                done.add(int(line.split()[0]))
    else:
        with open(summ, "w") as f:
            f.write("# n\tL\tnext_prime\tnext_refuted_by\tnodes_next\ttime_next\trefuted_candidates\tfind_how\n")
    for n in range(nmin, nmax + 1):
        if n in done:
            continue
        primes = [p for p in range(2, n + 1) if is_prime(p)]
        cap = {q: sum(-(-n // p) for p in primes if p >= q) for q in primes}
        cands = [q for q in reversed(primes) if cap[q] >= n]
        L = None
        refuted = []
        info = {}
        undetermined = False
        for q in cands:
            how = ""
            st = "UNKNOWN"
            for s in range(1, 11):  # 0. cheap randomised probes (can only find covers)
                d = run([n, q, "--prefix", 7, "--seed", 1000 + s, "--nodelimit", 200000])
                if d["status"] == "COVER":
                    st, how = "COVER", "probe%d" % (1000 + s)
                    break
            if st == "UNKNOWN":
                d = run([n, q, "--prefix", PREFIX_EX, "--nodelimit", NL1])
                st = d["status"]
            if st == "UNKNOWN":
                for s in range(1, NSEEDS + 1):
                    d2 = run([n, q, "--prefix", 7, "--seed", s, "--nodelimit", NL2])
                    if d2["status"] == "COVER":
                        d, st, how = d2, "COVER", "seed%d" % s
                        break
            if st == "UNKNOWN":
                args = [n, q, "--prefix", PREFIX_EX]
                if NL3 > 0:
                    args += ["--nodelimit", NL3]
                d = run(args)
                st = d["status"]
            if st == "COVER":
                L = q
                how = how or "exhaustive"
                wit = d["witness"].replace(",", " ")
                with open(os.path.join(LOG, "cpp_witnesses.txt"), "a") as f:
                    f.write("%d %d %s\n" % (n, q, wit))
                break
            if st == "NOCOVER":
                refuted.append(q)
                info[q] = (d["nodes"], d["time"])
                continue
            undetermined = True
            break
        with open(summ, "a") as f:
            if undetermined or L is None:
                f.write("%d\tUNDETERMINED\t-\t-\t-\t-\t%s\t-\n" % (n, ",".join(map(str, refuted))))
            else:
                nxt = min(p for p in range(L + 1, 2 * n + 2) if is_prime(p))
                if nxt > n:
                    by, nodes, tm = "none(q'>n)", "-", "-"
                elif nxt in info:
                    by, (nodes, tm) = "search", info[nxt]
                else:
                    by, nodes, tm = "capacity(C=%d<n)" % cap[nxt], "0", "0"
                f.write("%d\t%d\t%d\t%s\t%s\t%s\t%s\t%s\n" % (
                    n, L, nxt, by, nodes, tm, ",".join(map(str, refuted)) or "-", how))
        print("n=%d L=%s refuted=%s" % (n, L, refuted), flush=True)


if __name__ == "__main__":
    main()
