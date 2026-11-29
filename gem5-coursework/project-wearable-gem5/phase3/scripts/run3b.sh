#!/bin/bash
# Phase 3 follow-up runs: final configuration (sensor, -O3 -funroll-loops, 4 kB L1) at the three DVFS points. Run from ~/gem5.
G=build/ARM/gem5.opt
run() {  # tag binary freq volt l1i l1d
  $G -d phase3/out/$1 phase3/mcu.py --binary $2 --freq $3 --volt $4 --l1i $5 --l1d $6 > phase3/out_$1.log 2>&1
  echo "$1 exit=$? $(grep -E 'beats=|chk=|sum=' phase3/out_$1.log | head -1)"
}
run sensor_O3u_nom_4k  phase3/bin/sensor_O3u 50MHz  0.8 4kB 4kB
run sensor_O3u_high_4k phase3/bin/sensor_O3u 100MHz 1.0 4kB 4kB
run sensor_O3u_low_4k  phase3/bin/sensor_O3u 10MHz  0.6 4kB 4kB
echo ALL DONE
