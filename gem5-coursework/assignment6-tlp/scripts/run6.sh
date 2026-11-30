#!/bin/bash
# Assignment 6 batch: 6 FloatSimdFU designs (opLat + issueLat = 7) x 4 thread counts x 2 vector sizes. Run from ~/gem5.
G=build/ARM/gem5.opt
BIN=phase6/bin/daxpy_spin
mkdir -p phase6/out
run() {  # tag threads n reps op issue expected_sum
  $G -d phase6/out/$1 phase6/mt.py --binary $BIN --threads $2 --n $3 --reps $4 --op $5 --issue $6 > phase6/out_$1.log 2>&1
  rc=$?
  line=$(grep -E 'sum=' phase6/out_$1.log | head -1)
  if echo "$line" | grep -q "sum=$7\$"; then ok=OK; else ok=WRONG; fi
  echo "$1 exit=$rc $ok $line"
}
for size in "16384 40 5930286" "65536 10 6029160"; do
  set -- $size; N=$1; R=$2; S=$3
  for d in "1 6" "2 5" "3 4" "4 3" "5 2" "6 1"; do
    set -- $d; OP=$1; IS=$2
    for T in 1 2 4 8; do
      while [ "$(jobs -r | wc -l)" -ge 4 ]; do sleep 1; done
      run op${OP}_is${IS}_t${T}_n${N} $T $N $R $OP $IS $S &
    done
  done
done
wait
echo ALL DONE
