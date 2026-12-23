# Erdős Problem #688: exact values of L(n) for 11 ≤ n ≤ 179

`L(n)` is the largest prime `q <= n` such that one residue class `a_p (mod p)` for every prime
`q <= p <= n` covers every integer of `[1, n]`. The exponent of the problem is
`eps_n = log L(n) / log n`.

**Result** (computer-assisted; see `paper.pdf`):

| n | L(n) |
|---|---|
| 11–42, 45–46, 50–60, 66 | 2 |
| 43–44, 47–49, 61–65, 67–179 | 3 |

`L(n) >= 5` never occurs for `n <= 179`.

## Contents

| path | content |
|---|---|
| `paper.tex`, `paper.pdf` | short note: statement, lemmas with proofs, methods, coverage by range, referee check |
| `witnesses.txt` | one covering per `n` (`n L p:a_p ...`, every prime `L <= p <= n`) |
| `code/cover688.cpp` | method (a): exact search. The table's impossibilities use `--prefix 99`: DFS over primes with the union bound (B), slack filter (F) and reflection (S); the proofs are in the header |
| `code/sat688cc.py` | method (b): cube-and-conquer SAT (python-sat, CaDiCaL 1.9.5); every non-trivial cube is DRAT-checked by drat-trim; lemma and scope in the header |
| `code/sat688.py` | plain SAT encoding with optional DIMACS + DRAT output (exploratory; feasible only for small n) |
| `code/verify_witness.py` | witness checker (standard library) |
| `code/check_table.py` | reruns the impossibility proofs and compares node counts with the logs |
| `code/brute_cover688.py` | brute-force control for `cover688` |
| `code/run_cpp.py`, `code/run_sat.py` | the drivers that produced `logs/` (checkpointed) |
| `code/controls.py`, `code/crosscheck.py`, `code/make_tables.py` | controls, cross-check of the two methods, tables |
| `referee/` | the referee's independent code and logs (see `referee/README.md`) |
| `logs/` | all outputs of the computation (see below) |
| `run_checks.sh` | reproduction script |
| `LICENSE` | CC BY 4.0 for the text, MIT for the code |

### Logs

- **Method (a):**
  - `logs/cpp_summary.tsv`: one line per `n` with `L`, `q'`, nodes and time.
  - `logs/cpp_runs.log`: every raw program output.
  - `logs/cpp_witnesses.txt`: the coverings found.
- **Method (b):**
  - `logs/sat_summary.tsv` and `logs/sat_runs.log`: per `n`, the cubes closed by the capacity lemma (`cap`) and by verified DRAT proofs (`drat`). Proofs were deleted after `s VERIFIED`.
  - `logs/sat_witnesses.txt`: the coverings found independently by the SAT side.
- **Controls:**
  - `logs/controls_V.log`: variants of `cover688`.
  - `logs/controls_D.log`: one prime removed, (a) against (b).
  - `logs/controls_P.log`: planted coverings.
  - `logs/drat_sanity.log`: drat-trim rejects empty or bogus proofs.
- **Cross-checks and tables:** `logs/crosscheck.log` and `logs/tables.md`.

## Build

```
c++ -O2 -std=c++17 -o build/cover688 code/cover688.cpp
c++ -O2 -std=c++17 -o build/mysearch referee/mysearch.cpp
# drat-trim, only for the SAT part:
git clone https://github.com/marijnheule/drat-trim && cd drat-trim && git checkout 2e3b2dc0ecf938addbd779d42877b6ed69d9a985
cc -O2 -o ../build/drat-trim drat-trim.c
# python-sat (provides CaDiCaL 1.9.5), only for the SAT part:
python3 -m pip install python-sat
```

## Reproduction

```
./run_checks.sh             # quick mode, about 30 s on one core
FULL=1 ./run_checks.sh      # adds 161 <= n <= 179 (about 30-60 min per program)
SAT=1 PY=python3 DRAT_TRIM=build/drat-trim ./run_checks.sh   # adds SAT cubes for (66,3), (100,5), (120,5)
```

The quick mode compiles both searches and runs these checks:

- **Witnesses:** both witness checkers on both witness files.
- **`cover688`:** for 11 ≤ n ≤ 160 it must give NOCOVER for `q'`, with the same node counts as `logs/cpp_runs.log`.
- **Referee's `mysearch`:** for 11 ≤ n ≤ 160 it must find a covering for `L` and give NOCOVER for `q'`, with the same node counts as `referee/logs/tabla_v2_*.log`.
- **Brute force:** both programs against brute force on small instances.

Expected end: `ALL CHECKS PASSED`.

Single instances:

```
$ build/cover688 179 5 --prefix 99
RESULT n=179 q=5 nprimes=39 opts=FDS,prefix99 nodes=92730957 time=... status=NOCOVER
$ python3 -I code/sat688cc.py 140 5 --sym --budget 500 --drat-trim build/drat-trim --workdir work
RESULT n=140 q=5 nprimes=32 sym budget=500 cubes=67773 split=3560 empty=0 cap=63199 drat=1014 ... status=NOCOVER
$ python3 -I code/verify_witness.py witnesses.txt
... PASS (169 witnesses)
```

The full drivers that produced `logs/` are:

```
python3 -I code/run_cpp.py 11 179 20000000 40 1000000 3000000000
PY=python3 python3 -I code/run_sat.py cc 11 150 7200
```

Rerunning them appends to `logs/` and skips the `n` already present.

## What is certified, and how

- **Lower bounds:** an explicit covering for each `n`, checked by two independent checkers.
- **Upper bounds, 11 ≤ n ≤ 150:**
  - method (a), the exact search;
  - method (b), cubes + CaDiCaL + drat-trim. drat-trim checks only the CNF of each DRAT leaf. The cube enumeration, the capacity (`cap`) leaves, the implied-constraint lemma and the CNF generation are not machine-checked; they are short and proved/reviewed in the paper;
  - the referee's search.
- **Upper bounds, 151 ≤ n ≤ 179:** method (a) and the referee's search. These are two independent implementations of the same kind of algorithm. For `n = 156` the referee also ran method (b).
- **Covers for n ≥ 100:** the SAT side did not find coverings for `n = 100, 105, 109, 110, 112–150` within its time limit. There the lower bound rests on the coverings from (a), verified twice.

Nothing here is asymptotic, and nothing is claimed for `n > 179`.

## Background

- The Erdős Problem a Day working report on #688 gives `L(n)` for `11 <= n <= 70`. These values are reproduced here.
- github.com/ZeroxLeVrai/erdos-688-lean-proof certifies coverings, i.e. lower bounds only, in Lean for `n <= 100`.
- New here: `L(n) <= 3` for `71 <= n <= 179`, and `L(n) >= 3` for `101 <= n <= 179`.
