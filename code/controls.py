#!/usr/bin/env python3
"""Control tests for both methods (run with python3 -I; standard library only,
the SAT side is called through the pysat interpreter PY).

Part V (variants): for every n in [11, 100] and q in {L(n), next prime > L(n)}
  (L(n) from logs/cpp_summary.tsv), run cover688 with the option variants
  default(prefix 99) | prefix 0 | prefix 1 | prefix 7 | --nofilter | --noforbid
  | --nosym | all-off (prefix 0, nofilter, noforbid, nosym);
  each variant runs with a 5e7-node limit; all conclusive answers must agree
  with the default one (which must be conclusive), and every COVER witness must
  cover [1, n] (checked here).  Runs hitting the limit are counted as inconclusive.
Part D (one prime deleted): for n in 11..70 step 3 and q = L(n): for every
  prime p in [q, n], the instance "primes of [q, n] minus p" is decided by
  cover688 (default and all-off variants; all-off with a 5e7-node limit) and by
  sat688cc.py (DRAT-checked); answers must agree (all-off may be inconclusive);
  witnesses are checked here.
Part P (planted): N random instances: random n in [15, 100], q in {2,3,5,7},
  random residues a_p for primes in [q, n]; target T = points of [1, n]
  covered by these classes (so a cover exists by construction), sometimes
  with random points removed.  cover688 (default and all-off) and sat688cc
  must report COVER and their witnesses must cover T (checked here); all-off
  runs with a 5e7-node limit, sat688cc (--shuffle 1, budget 3000) with a 120 s
  timeout; those two may be inconclusive, never wrong.
Usage: python3 -I controls.py V|D|P [N] [seed]
Output lines go to stdout (redirect to logs/controls_*.log); final line PASS/FAIL.
"""
import os
import random
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)  # package root (code/ is one level below)
BIN = os.environ.get("COVER688", os.path.join(ROOT, "build", "cover688"))
DT = os.environ.get("DRAT_TRIM", os.path.join(ROOT, "build", "drat-trim"))
PY = os.environ.get("PY", "python3")  # an interpreter with python-sat installed
WORK = os.environ.get("WORK", os.path.join(ROOT, "work_ctl"))

VARIANTS = {
    "default": ["--prefix", "99"],
    "prefix0": ["--prefix", "0"],
    "prefix1": ["--prefix", "1"],
    "prefix7": ["--prefix", "7"],
    "nofilter": ["--prefix", "99", "--nofilter"],
    "noforbid": ["--prefix", "0", "--noforbid"],
    "nosym": ["--prefix", "99", "--nosym"],
    "alloff": ["--prefix", "0", "--nofilter", "--noforbid", "--nosym"],
}


def is_prime(p):
    return p >= 2 and all(p % d for d in range(2, int(p ** 0.5) + 1))


def parse(out):
    line = [l for l in out.split("\n") if l.startswith("RESULT")]
    if not line:
        return None, None, out.strip()[-200:]
    d = dict(t.split("=", 1) for t in line[-1].split()[1:] if "=" in t)
    wit = None
    if "witness" in d:
        wit = {int(a): int(b) for a, b in (t.split(":") for t in d["witness"].split(","))}
    return d.get("status"), wit, line[-1]


def covers(wit, primes, T):
    if wit is None or sorted(wit) != sorted(primes):
        return False
    return all(any((x - wit[p]) % p == 0 for p in primes) for x in T)


def cpp(n, q, extra, nodelimit=None):
    cmd = ["nice", "-n", "15", BIN, str(n), str(q)] + extra
    if nodelimit:
        cmd += ["--nodelimit", str(nodelimit)]
    return parse(subprocess.run(cmd, capture_output=True, text=True).stdout)


def sat(n, q, extra, budget=500, timeout=None):
    cmd = ["nice", "-n", "15", PY, "-I", os.path.join(HERE, "sat688cc.py"), str(n), str(q),
           "--drat-trim", DT, "--workdir", WORK, "--budget", str(budget)] + extra
    try:
        return parse(subprocess.run(cmd, capture_output=True, text=True, timeout=timeout).stdout)
    except subprocess.TimeoutExpired:
        return "TIMEOUT", None, "TIMEOUT"


def table():
    L = {}
    for l in open(os.path.join(os.environ.get("LOG688", os.path.join(ROOT, "logs")), "cpp_summary.tsv")):
        if l[:1].isdigit():
            t = l.split("\t")
            if t[1].isdigit():
                L[int(t[0])] = int(t[1])
    return L


NL_V = 50000000


def partV():
    L = table()
    bad = nunk = 0
    for n in range(11, 101):
        qs = [L[n], min(p for p in range(L[n] + 1, 2 * n + 2) if is_prime(p))]
        for q in qs:
            if q > n:
                continue
            primes = [p for p in range(q, n + 1) if is_prime(p)]
            res = {}
            for name, opts in VARIANTS.items():
                st, wit, line = cpp(n, q, opts, nodelimit=NL_V)
                if st == "COVER" and not covers(wit, primes, range(1, n + 1)):
                    st = "BADWITNESS"
                res[name] = st
            concl = {v for v in res.values() if v != "UNKNOWN"}
            ok = len(concl) == 1 and concl <= {"COVER", "NOCOVER"} and res["default"] != "UNKNOWN"
            unk = [k for k, v in res.items() if v == "UNKNOWN"]
            nunk += len(unk)
            bad += not ok
            print("V n=%d q=%d %s%s" % (n, q, ("agree=" + res["default"]) if ok else "DISAGREE %s" % res,
                                        (" (node limit reached, inconclusive: %s)" % ",".join(unk)) if unk else ""), flush=True)
    print("PART V %s (%d disagreements; %d inconclusive variant runs hit the %d-node limit)" % (
        "PASS" if bad == 0 else "FAIL", bad, nunk, NL_V))


def partD():
    L = table()
    bad = 0
    cnt = {"COVER": 0, "NOCOVER": 0}
    for n in range(11, 71, 3):
        q = L[n]
        primes = [p for p in range(q, n + 1) if is_prime(p)]
        for p in primes:
            rest = [r for r in primes if r != p]
            ex = ["--exclude", str(p)]
            a, wa, _ = cpp(n, q, ["--prefix", "99"] + ex)
            b, wb, _ = cpp(n, q, VARIANTS["alloff"] + ex, nodelimit=NL_V)
            c, wc, lc = sat(n, q, ex + ["--sym"])
            ok = a == c and a in ("COVER", "NOCOVER") and b in (a, "UNKNOWN")
            if a == "COVER":
                ok = ok and covers(wa, rest, range(1, n + 1)) and covers(wb, rest, range(1, n + 1)) \
                    and covers(wc, rest, range(1, n + 1))
            if ok:
                cnt[a] += 1
            bad += not ok
            print("D n=%d q=%d minus %d: cpp=%s alloff=%s sat=%s %s" % (n, q, p, a, b, c, "ok" if ok else "MISMATCH " + lc), flush=True)
    print("PART D %s (%d mismatches; agreed COVER=%d NOCOVER=%d)" % ("PASS" if bad == 0 else "FAIL", bad, cnt["COVER"], cnt["NOCOVER"]))


def partP(N, seed):
    rng = random.Random(seed)
    bad = tmo = unk = 0
    for it in range(N):
        n = rng.randint(15, 100)
        q = rng.choice([2, 3, 5, 7])
        primes = [p for p in range(q, n + 1) if is_prime(p)]
        a = {p: rng.randrange(p) for p in primes}
        T = [x for x in range(1, n + 1) if any((x - a[p]) % p == 0 for p in primes)]
        if rng.random() < 0.5:
            T = [x for x in T if rng.random() < 0.9]
        bits = "".join("1" if x in set(T) else "0" for x in range(1, n + 1))
        s1, w1, _ = cpp(n, q, ["--prefix", "99", "--target", bits], nodelimit=50000000)
        s2, w2, _ = cpp(n, q, VARIANTS["alloff"] + ["--target", bits], nodelimit=50000000)
        s3, w3, l3 = sat(n, q, ["--target", bits, "--shuffle", "1"], budget=3000, timeout=120)
        ok = (s1 == "COVER" and covers(w1, primes, T) and (s2 == "UNKNOWN" or (s2 == "COVER" and covers(w2, primes, T)))
              and (s3 == "TIMEOUT" or (s3 == "COVER" and covers(w3, primes, T))))
        bad += not ok
        tmo += s3 == "TIMEOUT"
        unk += s2 == "UNKNOWN"
        print("P%d n=%d q=%d |T|=%d cpp=%s alloff=%s sat=%s %s" % (it, n, q, len(T), s1, s2, s3, "ok" if ok else "FAIL " + l3), flush=True)
    print("PART P %s (%d failures of %d; SAT search timeouts (120 s, inconclusive): %d; all-off node-limit: %d)" % (
        "PASS" if bad == 0 else "FAIL", bad, N, tmo, unk))


if __name__ == "__main__":
    os.makedirs(WORK, exist_ok=True)
    part = sys.argv[1]
    if part == "V":
        partV()
    elif part == "D":
        partD()
    else:
        partP(int(sys.argv[2]) if len(sys.argv) > 2 else 200, int(sys.argv[3]) if len(sys.argv) > 3 else 688)
