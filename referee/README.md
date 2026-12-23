# Referee's independent check

Written by a separate agent acting as referee, before it read the authors' search code.
The comments in the source files are in English as written.

| file | role |
|---|---|
| `mysearch.cpp` | exact search: DFS over the primes in increasing order. At each prime it tries every residue class that contains an uncovered point; a prime whose classes are all empty is skipped. It prunes when `sum over remaining primes of max_r |U ∩ (r mod p)| < |U|` (union bound). Reflection `x -> n+1-x` is used only on the first prime (argument `sym=1`). Usage: `mysearch n q [node_limit] [sym] [excluded,primes]`. |
| `miverif.py` | witness checker (standard library). It checks that the moduli are exactly the primes in `[L, n]`, that `0 <= a_p < p`, that `L` equals the claimed table value, and that `[1, n]` is covered. Usage: `python3 -I miverif.py witnesses.txt`. |
| `brute.py` | brute force over all residue tuples for random small instances (`n <= 26`, random excluded primes), compared with `./mysearch` with and without reflection. Usage, from a directory that contains `mysearch`: `python3 -I brute.py seed trials`. |
| `tabla.sh` | for each `n`: a cover with the claimed `L`, and NOCOVER with the next prime. Usage, from a directory that contains `mysearch`: `./tabla.sh nmin nmax`. |
| `mis_testigos.txt` | 169 witnesses (`n L p:a_p ...`) produced by `mysearch`, different from the authors' ones. |

## Logs (`logs/`)

- `tabla_v2_11_178.log` and `tabla_v2_179.log` cover the whole table with the final build of `mysearch.cpp`. `tabla_11_166.log`, `tabla_167_172.log`, `tabla_173.log`, `tabla_174_178.log` and `tabla_179.log` come from a first build of the same search without the exclusion option. Both builds give identical results, node for node. Example: `n = 179`, `q = 5` gives NOCOVER after 1 380 267 381 nodes in 268–289 s.
- `nosym_67_166.log`: NOCOVER for `q = 5` without reflection, for every `67 <= n <= 166`.
- `cover688_repro.log`: the authors' `cover688 --prefix 99` rebuilt by the referee. For `n = 157, 163, 173, 179` it gives exactly the logged node counts.
- `sat156.log`: the authors' `sat688cc.py`, run by the referee for `n = 156`, `q = 5` with its own drat-trim. It gives NOCOVER with 367 504 cubes: 339 847 closed by the capacity lemma and 10 828 by DRAT proofs, all `s VERIFIED`. Running time 1117 s.

Brute-force validation (reported by the referee; rerun by `run_checks.sh`): 580 random instances with `n <= 26`, 64 COVER and 516 NOCOVER, 0 disagreements with or without reflection.
