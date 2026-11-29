#!/bin/bash
# Phase 3 batch runs. Run from ~/gem5.   Usage: bash phase3/run3.sh
G=build/ARM/gem5.opt
CC=arm-linux-gnueabihf-gcc
mkdir -p phase3/bin phase3/out
# ---- builds (static ARM binaries) ----
for w in sensor compute memory; do
  $CC -O2 -static phase3/$w.c -o phase3/bin/${w}_O2 || exit 1
done
for o in O1 O3 Os; do $CC -$o -static phase3/sensor.c -o phase3/bin/sensor_$o || exit 1; done
$CC -O3 -funroll-loops -static phase3/sensor.c -o phase3/bin/sensor_O3u || exit 1
run() {  # tag binary freq volt l1i l1d
  $G -d phase3/out/$1 phase3/mcu.py --binary $2 --freq $3 --volt $4 --l1i $5 --l1d $6 > phase3/out_$1.log 2>&1
  echo "$1 exit=$? $(grep -E 'beats=|chk=|sum=' phase3/out_$1.log | head -1)"
}
# Exp A/B: workloads x L1 size (both caches same size), nominal point 50 MHz / 0.8 V
for w in sensor compute memory; do
  for kb in 2 4 8 16 32; do
    run ${w}_O2_nom_${kb}k phase3/bin/${w}_O2 50MHz 0.8 ${kb}kB ${kb}kB
  done
done
# Exp C: DVFS points x workload, 8 kB caches (nominal 8k already done above)
for w in sensor compute memory; do
  run ${w}_O2_high_8k phase3/bin/${w}_O2 100MHz 1.0 8kB 8kB
  run ${w}_O2_low_8k  phase3/bin/${w}_O2 10MHz  0.6 8kB 8kB
done
# Exp D: compiler flags on sensor, nominal point, 8 kB caches
for o in O1 O3 Os O3u; do
  run sensor_${o}_nom_8k phase3/bin/sensor_$o 50MHz 0.8 8kB 8kB
done
echo ALL DONE
