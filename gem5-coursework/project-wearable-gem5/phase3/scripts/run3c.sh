#!/bin/bash
# Phase 3 follow-up 2: final configuration (sensor, -O3 -funroll-loops, 8 kB L1) at the high and low DVFS points. Run from ~/gem5.
G=build/ARM/gem5.opt
run() {  # tag binary freq volt l1i l1d
  $G -d phase3/out/$1 phase3/mcu.py --binary $2 --freq $3 --volt $4 --l1i $5 --l1d $6 > phase3/out_$1.log 2>&1
  echo "$1 exit=$? $(grep -E 'beats=|chk=|sum=' phase3/out_$1.log | head -1)"
}
run sensor_O3u_high_8k phase3/bin/sensor_O3u 100MHz 1.0 8kB 8kB
run sensor_O3u_low_8k  phase3/bin/sensor_O3u 10MHz  0.6 8kB 8kB
echo ALL DONE
