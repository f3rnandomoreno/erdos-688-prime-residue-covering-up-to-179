#!/usr/bin/env python3
"""Re-run the impossibility proofs of the table and compare with the shipped logs.

  python3 -I check_table.py cpp     PATH_TO_cover688 NMIN NMAX
  python3 -I check_table.py referee PATH_TO_mysearch NMIN NMAX

For each n, L = L(n) from logs/cpp_summary.tsv and q' = next prime after L.
  cpp     : runs `cover688 n q' --prefix 99` (the configuration that produced the
            table); requires status=NOCOVER and, when logs/cpp_runs.log has the
            same run, the same node count.
  referee : runs the referee's `mysearch n L 2000000000 1` (must find a cover,
            which is checked here) and `mysearch n q' 400000000000 1` (must be
            NOCOVER), and compares node counts with referee/logs/tabla_v2_*.log.
Last line: "<mode> NMIN..NMAX: OK (k values)" or "... FAILED".
"""
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def is_prime(p):
    return p >= 2 and all(p % d for d in range(2, int(p ** 0.5) + 1))


def table():
    L = {}
    for l in open(os.path.join(ROOT, "logs", "cpp_summary.tsv")):
        if l[:1].isdigit():
            t = l.split("\t")
            L[int(t[0])] = int(t[1])
    return L


def nextprime(q):
    p = q + 1
    while not is_prime(p):
        p += 1
    return p


def main():
    mode, exe, a, b = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    L = table()
    bad = 0
    if mode == "cpp":
        logged = {}
        for l in open(os.path.join(ROOT, "logs", "cpp_runs.log")):
            m = re.match(r"RESULT n=(\d+) q=(\d+) .*opts=FDS,prefix99 nodes=(\d+) .*status=NOCOVER", l)
            if m:
                logged[(int(m.group(1)), int(m.group(2)))] = int(m.group(3))
    else:
        logged = {}
        for fn in ("tabla_v2_11_178.log", "tabla_v2_179.log"):
            for l in open(os.path.join(ROOT, "referee", "logs", fn)):
                m = re.search(r"n=(\d+) q=(\d+) sym=1 nprimes=\d+ nodes=(\d+) status=NOCOVER", l)
                if m:
                    logged[(int(m.group(1)), int(m.group(2)))] = int(m.group(3))
    for n in range(a, b + 1):
        q2 = nextprime(L[n])
        t0 = time.time()
        if mode == "cpp":
            out = subprocess.run([exe, str(n), str(q2), "--prefix", "99"], capture_output=True, text=True).stdout
            nodes = int(re.search(r"nodes=(\d+)", out).group(1))
            ok = "status=NOCOVER" in out and logged.get((n, q2), nodes) == nodes
            extra = ""
        else:
            o1 = subprocess.run([exe, str(n), str(L[n]), "2000000000", "1"], capture_output=True, text=True).stdout
            w = re.search(r"witness=(\S+)", o1)
            cov = False
            if w and "status=COVER" in o1:
                a_ = {int(x.split(":")[0]): int(x.split(":")[1]) for x in w.group(1).split(",")}
                cov = all(any((x - a_[p]) % p == 0 for p in a_) for x in range(1, n + 1)) and \
                    sorted(a_) == [p for p in range(L[n], n + 1) if is_prime(p)]
            out = subprocess.run([exe, str(n), str(q2), "400000000000", "1"], capture_output=True, text=True).stdout
            nodes = int(re.search(r"nodes=(\d+)", out).group(1))
            ok = cov and "status=NOCOVER" in out and logged.get((n, q2), nodes) == nodes
            extra = " cover(L=%d)=%s" % (L[n], "ok" if cov else "FAIL")
        lg = logged.get((n, q2))
        print("%s n=%d L=%d q'=%d NOCOVER nodes=%d logged=%s %.1fs%s %s" % (
            mode, n, L[n], q2, nodes, lg if lg is not None else "-", time.time() - t0, extra, "ok" if ok else "FAIL"), flush=True)
        bad += not ok
    print("%s %d..%d: %s (%d values)" % (mode, a, b, "OK" if bad == 0 else "FAILED", b - a + 1))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
