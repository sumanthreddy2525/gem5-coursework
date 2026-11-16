import argparse, os, sys
import m5
from m5.objects import *

sys.path.append(os.path.expanduser("~/gem5/configs"))
sys.path.append(os.path.expanduser("~/gem5/configs/learning_gem5/part1"))
from caches import *

p = argparse.ArgumentParser()
p.add_argument("--cpu", default="minor", choices=["minor", "o3"])
p.add_argument("--binary", nargs="+", required=True)
p.add_argument("--width", type=int, default=1)
p.add_argument("--bp", default="")
p.add_argument("--max-insts", type=int, default=0)
a = p.parse_args()
w = a.width
nthreads = len(a.binary)

system = System(multi_thread=(nthreads > 1))
system.clk_domain = SrcClockDomain()
system.clk_domain.clock = "1GHz"
system.clk_domain.voltage_domain = VoltageDomain()
system.mem_mode = "timing"
system.mem_ranges = [AddrRange("512MiB")]

if a.cpu == "minor":
    # In-order pipeline. Classical stage -> gem5 Minor setting
    system.cpu = X86MinorCPU()
    system.cpu.fetch1FetchLimit = 1              # FETCH
    system.cpu.decodeInputWidth = w              # DECODE
    system.cpu.executeInputWidth = w             # EXECUTE
    system.cpu.executeIssueLimit = w             # EXECUTE (issue)
    system.cpu.executeMemoryIssueLimit = 1       # MEMORY (load/store unit)
    system.cpu.executeMemoryCommitLimit = 1      # MEMORY
    system.cpu.executeCommitLimit = w            # WRITE-BACK (commit)
    print("=== Pipeline stage configuration (Minor, in-order) ===")
    print("Fetch      : fetch1FetchLimit        =", system.cpu.fetch1FetchLimit)
    print("Decode     : decodeInputWidth        =", system.cpu.decodeInputWidth)
    print("Execute    : executeIssueLimit       =", system.cpu.executeIssueLimit)
    print("Memory     : executeMemoryIssueLimit =", system.cpu.executeMemoryIssueLimit)
    print("Write-back : executeCommitLimit      =", system.cpu.executeCommitLimit)
    print("======================================================")
else:
    # Out-of-order superscalar CPU; width applies to every stage
    system.cpu = X86O3CPU(numThreads=nthreads)
    system.cpu.fetchWidth = w
    system.cpu.decodeWidth = w
    system.cpu.renameWidth = w
    system.cpu.dispatchWidth = w
    system.cpu.issueWidth = w
    system.cpu.wbWidth = w
    if w == 1:
        system.cpu.forwardComSize = 10
        system.cpu.backComSize = 10
    system.cpu.commitWidth = w
    print("=== O3 superscalar: width =", w, ", threads =", nthreads, "===")

if a.bp:
    system.cpu.branchPred = eval(a.bp)
    print("Branch predictor:", a.bp)
if a.max_insts:
    system.cpu.max_insts_any_thread = a.max_insts

system.membus = SystemXBar()
system.cpu.icache = L1ICache()
system.cpu.dcache = L1DCache()
system.cpu.icache.size = "32kB"
system.cpu.dcache.size = "32kB"
system.cpu.icache.connectCPU(system.cpu)
system.cpu.dcache.connectCPU(system.cpu)
system.cpu.icache.connectBus(system.membus)
system.cpu.dcache.connectBus(system.membus)
system.cpu.createInterruptController()
for intr in system.cpu.interrupts:
    intr.pio = system.membus.mem_side_ports
    intr.int_requestor = system.membus.cpu_side_ports
    intr.int_responder = system.membus.mem_side_ports

system.mem_ctrl = MemCtrl()
system.mem_ctrl.dram = DDR3_1600_8x8()
system.mem_ctrl.dram.range = system.mem_ranges[0]
system.mem_ctrl.port = system.membus.mem_side_ports
system.system_port = system.membus.cpu_side_ports

system.workload = SEWorkload.init_compatible(a.binary[0])
procs = []
for i, b in enumerate(a.binary):
    pr = Process(pid=100 + i)
    pr.cmd = [b]
    procs.append(pr)
system.cpu.workload = procs
system.cpu.createThreads()

root = Root(full_system=False, system=system)
m5.instantiate()
print("Beginning simulation!")
exit_event = m5.simulate()
print(f"Exiting @ tick {m5.curTick()} because {exit_event.getCause()}")
