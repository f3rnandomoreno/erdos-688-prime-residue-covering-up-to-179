#!/bin/bash
# for each n: cover with claimed L, nocover with next prime after L
for n in $(seq $1 $2); do
  if [ $n -eq 43 -o $n -eq 44 -o \( $n -ge 47 -a $n -le 49 \) -o \( $n -ge 61 -a $n -le 65 \) -o $n -ge 67 ]; then L=3; Q=5; else L=2; Q=3; fi
  a=$(./mysearch $n $L 2000000000 1 | awk '{print $6}')
  s=$(date +%s); b=$(./mysearch $n $Q 400000000000 1); e=$(date +%s)
  echo "$n L=$L cov:$a | $b t=$((e-s))s"
done
