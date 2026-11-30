import argparse, os, sys
import m5
from m5.objects import *

sys.path.append(os.path.expanduser("~/gem5/configs"))
sys.path.append(os.path.expanduser("~/gem5/configs/learning_gem5/part1"))
from caches import *

p = argparse.ArgumentParser()
p.add_argument("--binary", required=True)
p.add_argument("--threads", type=int, default=1)       # one core per thread
p.add_argument("--n", type=int, default=16384)         # daxpy vector length
p.add_argument("--reps", type=int, default=40)         # passes over the vectors
p.add_argument("--op", type=int, default=6)            # FloatSimd FU operation latency (opLat)
p.add_argument("--issue", type=int, default=1)         # FloatSimd FU issue latency (issueLat)
p.add_argument("--l1", default="32kB")                 # size of each L1 (I and D)
p.add_argument("--mem-lat", default="30ns")
p.add_argument("--mem-bw", default="16GiB/s")
a = p.parse_args()

# ---- FloatSimdFU design point: set on the default FU pool before any CPU is created ----
found = 0
for fu in MinorDefaultFUPool.funcUnits:
    if type(fu).__name__ == "MinorDefaultFloatSimdFU":
        fu.opLat = a.op
        fu.issueLat = a.issue
        found += 1
if found != 1:
    sys.exit("ERROR: expected exactly one MinorDefaultFloatSimdFU in MinorDefaultFUPool, found %d" % found)

system = System()
system.clk_domain = SrcClockDomain()
system.clk_domain.clock = "1GHz"
system.clk_domain.voltage_domain = VoltageDomain()
system.mem_mode = "timing"
system.mem_ranges = [AddrRange("512MiB")]
system.membus = SystemXBar()

system.cpu = [ArmMinorCPU(cpu_id=i) for i in range(a.threads)]
for i, cpu in enumerate(system.cpu):
    cpu.fetch1FetchLimit = 1                 # single-issue in-order cores
    cpu.decodeInputWidth = 1
    cpu.executeInputWidth = 1
    cpu.executeIssueLimit = 1
    cpu.executeMemoryIssueLimit = 1
    cpu.executeMemoryCommitLimit = 1
    cpu.executeCommitLimit = 1
    cpu.icache = L1ICache()
    cpu.dcache = L1DCache()
    cpu.icache.size = a.l1
    cpu.dcache.size = a.l1
    cpu.icache.connectCPU(cpu)
    cpu.dcache.connectCPU(cpu)
    cpu.icache.connectBus(system.membus)
    cpu.dcache.connectBus(system.membus)
    cpu.createInterruptController()
    for intr in cpu.interrupts:
        if hasattr(intr, "pio"):
            intr.pio = system.membus.mem_side_ports
            intr.int_requestor = system.membus.cpu_side_ports
            intr.int_responder = system.membus.mem_side_ports

system.mem_ctrl = SimpleMemory(range=system.mem_ranges[0], latency=a.mem_lat, bandwidth=a.mem_bw)
system.mem_ctrl.port = system.membus.mem_side_ports
system.system_port = system.membus.cpu_side_ports

system.workload = SEWorkload.init_compatible(a.binary)
process = Process()
process.cmd = [a.binary, str(a.threads), str(a.n), str(a.reps)]
for cpu in system.cpu:                        # all cores run the same process, so pthread_create can use a free core
    cpu.workload = process
    cpu.createThreads()

print("=== Assignment 6 shared-memory model ===")
print("Cores:", a.threads, "x ArmMinorCPU (single-issue in-order) at 1GHz")
print("FloatSimdFU: opLat =", a.op, " issueLat =", a.issue)
print("L1 I/D:", a.l1, "each per core, no L2; memory", a.mem_lat, a.mem_bw)
print("Workload: daxpy N =", a.n, " reps =", a.reps)
print("========================================")

root = Root(full_system=False, system=system)
m5.instantiate()
print("Beginning simulation!")
exit_event = m5.simulate()
print(f"Exiting @ tick {m5.curTick()} because {exit_event.getCause()}")
