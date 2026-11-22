import argparse, os, sys
import m5
from m5.objects import *

sys.path.append(os.path.expanduser("~/gem5/configs"))
sys.path.append(os.path.expanduser("~/gem5/configs/learning_gem5/part1"))
from caches import *

p = argparse.ArgumentParser()
p.add_argument("--binary", required=True)
p.add_argument("--cpu", default="o3", choices=["o3", "minor"])
p.add_argument("--vl", type=int, default=0, help="SVE vector length in 128-bit units (0 = default)")
p.add_argument("--freq", default="2GHz")
a = p.parse_args()

system = System()
system.clk_domain = SrcClockDomain(clock=a.freq, voltage_domain=VoltageDomain())
system.mem_mode = "timing"
system.mem_ranges = [AddrRange("512MiB")]

system.cpu = ArmO3CPU() if a.cpu == "o3" else ArmMinorCPU()

system.membus = SystemXBar()
system.l2bus = L2XBar()
system.cpu.icache = L1ICache()
system.cpu.dcache = L1DCache()
system.cpu.icache.size = "32kB"
system.cpu.dcache.size = "64kB"
system.cpu.icache.connectCPU(system.cpu)
system.cpu.dcache.connectCPU(system.cpu)
system.cpu.icache.connectBus(system.l2bus)
system.cpu.dcache.connectBus(system.l2bus)
system.l2cache = L2Cache()
system.l2cache.size = "256kB"
system.l2cache.connectCPUSideBus(system.l2bus)
system.l2cache.connectMemSideBus(system.membus)

system.cpu.createInterruptController()
for intr in system.cpu.interrupts:
    if hasattr(intr, "pio"):
        intr.pio = system.membus.mem_side_ports
        intr.int_requestor = system.membus.cpu_side_ports
        intr.int_responder = system.membus.mem_side_ports

system.mem_ctrl = SimpleMemory(range=system.mem_ranges[0], latency="50ns", bandwidth="12GiB/s")
system.mem_ctrl.port = system.membus.mem_side_ports
system.system_port = system.membus.cpu_side_ports

system.workload = SEWorkload.init_compatible(a.binary)
process = Process()
process.cmd = [a.binary]
system.cpu.workload = process
system.cpu.createThreads()
if a.vl:
    for isa in system.cpu.isa:
        isa.sve_vl_se = a.vl

print("=== Vector experiment model ===")
print("CPU:", a.cpu, " clock:", a.freq, " SVE length (128-bit units):", a.vl if a.vl else "default")
print("L1I 32kB, L1D 64kB, L2 256kB, memory 50ns")
print("===============================")

root = Root(full_system=False, system=system)
m5.instantiate()
print("Beginning simulation!")
ev = m5.simulate()
print(f"Exiting @ tick {m5.curTick()} because {ev.getCause()}")
