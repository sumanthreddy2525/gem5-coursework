# MSCS-531 Computer Architecture and Design: gem5 coursework
Author: Sumanth Reddy Adudoodla, University of the Cumberlands

## assignment4-ilp
Instruction-level parallelism experiments in gem5 (pipeline, branch prediction, multiple issue, SMT).
- src: benchmark programs
- configs: gem5 configuration scripts
- results: stats.txt and config.ini from each run

## project-wearable-gem5
Low-power wearable microprocessor implementation in gem5 (ARM, single-issue in-order core, 8 kB L1 caches, three DVFS operating points).
- src/sensor.c: workload (compile with arm-linux-gnueabihf-gcc -O2 -static)
- src/energy.py: analytical energy model (assumed constants, not measurements)
- configs/mcu.py: gem5 configuration script
- results: gem5 statistics for 100 MHz/1.0 V, 50 MHz/0.8 V, 10 MHz/0.6 V

Run from ~/gem5, with the files placed in a folder named phase2:
build/ARM/gem5.opt -d phase2/out_high phase2/mcu.py --binary phase2/sensor_arm --freq 100MHz --volt 1.0
python3 phase2/energy.py
