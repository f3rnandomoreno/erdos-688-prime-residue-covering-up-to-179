#!/usr/bin/env python3
"""Merge logs/cpp_summary.tsv, logs/sat_summary.tsv, logs/plain_drat.tsv into
markdown tables (stdout) and build witnesses.txt from logs/cpp_witnesses.txt.
Usage: python3 -I make_tables.py > logs/tables.md
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)  # package root (code/ is one level below)
LOG = os.environ.get("LOG688", os.path.join(ROOT, "logs"))


def read(fn):
    rows = {}
    p = os.path.join(LOG, fn)
    if not os.path.exists(p):
        return rows
    for l in open(p):
        if l[:1].isdigit():
            t = l.rstrip("\n").split("\t")
            rows[int(t[0])] = t
    return rows


def main():
    C, S, PL = read("cpp_summary.tsv"), read("sat_summary.tsv"), read("plain_drat.tsv")
    # witnesses.txt: first C++ witness per n
    seen = set()
    lines = []
    for l in open(os.path.join(LOG, "cpp_witnesses.txt")):
        n = int(l.split()[0])
        if n not in seen:
            seen.add(n)
            lines.append(l.strip())
    with open(os.path.join(ROOT, "witnesses.txt"), "w") as f:
        f.write("# n L p:a_p ...  (residues a_p for every prime L <= p <= n; found by bin/cover688)\n")
        for l in sorted(lines, key=lambda s: int(s.split()[0])):
            f.write(l + "\n")
    # ranges of L
    ns = sorted(C)
    print("## L(n) by ranges (C++)\n")
    print("| n | L(n) |\n|---|---|")
    start = prev = None
    for n in ns + [None]:
        v = C[n][1] if n is not None else None
        if start is None:
            start, prev, cur = n, n, v
            continue
        if n is not None and v == cur and n == prev + 1:
            prev = n
            continue
        print("| %s | %s |" % (("%d" % start) if start == prev else "%d–%d" % (start, prev), cur))
        start, prev, cur = n, n, v
    print("\n## Per-n detail\n")
    print("| n | L (C++) | L (SAT) | q' | q' refuted by C++ (nodes, s) | q' refuted by SAT (cubes / cap / drat leaves, proof bytes, s) | plain DRAT on q' |")
    print("|---|---|---|---|---|---|---|")
    for n in ns:
        c = C[n]
        s = S.get(n)
        pl = PL.get(n)
        cq = "%s (%s, %s)" % (c[3], c[4], c[5]) if c[3] == "search" else c[3]
        if s is None:
            sl, sq = "—", "not run"
        else:
            sl = s[1]
            if s[3].startswith("capacity"):
                sq = s[3]
            elif s[3] in ("cubes+drat", "cap-root"):
                sq = "%s / %s / %s, %s B, %s s" % (s[4], s[5], s[6], s[7], s[8])
            else:
                sq = s[3]
            if not s[1].isdigit():
                ref = s[-1]
                sl = "(cover search timed out)" if "FIND" in s[1] else s[1]
                if c[2] in ref.split(","):
                    d = [l for l in open(os.path.join(LOG, "sat_runs.log"))
                         if l.startswith("RESULT n=%d q=%s " % (n, c[2])) and "status=NOCOVER" in l]
                    if d:
                        dd = dict(t.split("=", 1) for t in d[-1].split()[1:] if "=" in t)
                        sq = "%s / %s / %s, %s B, %s s" % (dd["cubes"], dd["cap"], dd["drat"], dd["drat_bytes"], dd["time"])
        if pl is None:
            pq = "—"
        else:
            pq = ("VERIFIED (%s s solve, %s s check)" % (pl[3], pl[6])) if pl[5] == "s VERIFIED" else pl[2]
        print("| %d | %s | %s | %s | %s | %s | %s |" % (n, c[1], sl, c[2], cq, sq, pq))


if __name__ == "__main__":
    main()
