#!/bin/bash
# Reproduction checks for the Erdős #688 table, compared with the shipped logs.
#
#   ./run_checks.sh            quick mode (a few minutes):
#                                both witness verifiers on both witness files,
#                                cover688 and the referee's mysearch on 11 <= n <= 160,
#                                small brute-force controls for both programs.
#   FULL=1 ./run_checks.sh     additionally 161 <= n <= 179 (about 30-60 min per program).
#   SAT=1  ./run_checks.sh     additionally the SAT cube-and-conquer check (needs
#                              python-sat in $PY and drat-trim in $DRAT_TRIM) for a few n.
#
# Requirements: a C++17 compiler (c++), python3.  Everything runs single-threaded.
set -u
cd "$(dirname "$0")"
ROOT=$PWD
mkdir -p build
NICE="nice -n 15"
fail=0
t0=$(date +%s)
step() { echo; echo "== $*"; }
check() { if [ "$1" -ne 0 ]; then echo "   -> FAILED"; fail=1; else echo "   -> ok"; fi; }

step "compile"
c++ -O2 -std=c++17 -o build/cover688 code/cover688.cpp && c++ -O2 -std=c++17 -o build/mysearch referee/mysearch.cpp
check $?

step "witnesses: verify_witness.py (ours) and miverif.py (referee) on witnesses.txt and referee/mis_testigos.txt"
python3 -I code/verify_witness.py witnesses.txt | tail -1;            r1=${PIPESTATUS[0]}
python3 -I code/verify_witness.py referee/mis_testigos.txt | tail -1;  r2=${PIPESTATUS[0]}
o3=$(python3 -I referee/miverif.py witnesses.txt); echo "$o3"
o4=$(python3 -I referee/miverif.py referee/mis_testigos.txt); echo "$o4"
[ $r1 -eq 0 ] && [ $r2 -eq 0 ] && echo "$o3" | grep -q "checked 169 bad 0" && echo "$o4" | grep -q "checked 169 bad 0"
check $?

LAST=160
step "cover688 (table configuration --prefix 99): NOCOVER for q' on 11..$LAST, node counts vs logs/cpp_runs.log"
$NICE python3 -I code/check_table.py cpp build/cover688 11 $LAST > build/check_cpp_quick.log; r=$?
tail -1 build/check_cpp_quick.log; check $r

step "referee mysearch: cover with L and NOCOVER for q' on 11..$LAST, node counts vs referee/logs/tabla_v2_*.log"
$NICE python3 -I code/check_table.py referee build/mysearch 11 $LAST > build/check_ref_quick.log; r=$?
tail -1 build/check_ref_quick.log; check $r

step "brute-force controls (small n): cover688 and mysearch"
$NICE python3 -I code/brute_cover688.py build/cover688 200 688 | tail -1; r=${PIPESTATUS[0]}
check $r
( cd build && $NICE python3 -I ../referee/brute.py 1 200 > brute_ref.log ); tail -1 build/brute_ref.log
grep -q "mismatches 0 " build/brute_ref.log; check $?

if [ "${FULL:-0}" = "1" ]; then
  step "FULL: cover688 on 161..179"
  $NICE python3 -I code/check_table.py cpp build/cover688 161 179 > build/check_cpp_full.log; r=$?
  tail -1 build/check_cpp_full.log; check $r
  step "FULL: referee mysearch on 161..179"
  $NICE python3 -I code/check_table.py referee build/mysearch 161 179 > build/check_ref_full.log; r=$?
  tail -1 build/check_ref_full.log; check $r
fi

if [ "${SAT:-0}" = "1" ]; then
  PY=${PY:-python3}; DT=${DRAT_TRIM:-build/drat-trim}
  step "SAT: sat688cc.py (cubes + CaDiCaL + drat-trim) for (n,q) = (66,3) (100,5) (120,5)"
  if [ ! -x "$DT" ]; then echo "   drat-trim not found at $DT (see README: build from commit 2e3b2dc)"; fail=1; else
  mkdir -p build/satwork
  for nq in "66 3" "100 5" "120 5"; do
    set -- $nq
    out=$($NICE $PY -I code/sat688cc.py $1 $2 --sym --budget 500 --drat-trim "$DT" --workdir build/satwork | tail -1)
    echo "   $out" | cut -c1-200
    exp=$(grep "^RESULT n=$1 q=$2 .*status=NOCOVER" logs/sat_runs.log | tail -1 | grep -o "cubes=[0-9]* split=[0-9]* empty=[0-9]* cap=[0-9]* drat=[0-9]*")
    got=$(echo "$out" | grep -o "cubes=[0-9]* split=[0-9]* empty=[0-9]* cap=[0-9]* drat=[0-9]*")
    echo "$out" | grep -q "status=NOCOVER"; s=$?
    if [ $s -eq 0 ] && [ "$exp" = "$got" ]; then echo "   -> ok (same cube statistics as logs/sat_runs.log)"; else echo "   -> FAILED (expected: $exp)"; fail=1; fi
  done; fi
fi

t1=$(date +%s)
echo
if [ $fail -eq 0 ]; then echo "ALL CHECKS PASSED ($((t1-t0)) s)"; else echo "SOME CHECKS FAILED ($((t1-t0)) s)"; fi
exit $fail
