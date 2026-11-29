import argparse, os, sys
import m5
from m5.objects import *

sys.path.append(os.path.expanduser("~/gem5/configs"))
sys.path.append(os.path.expanduser("~/gem5/configs/learning_gem5/part1"))
from caches import *

p = argparse.ArgumentParser()
p.add_argument("--binary", required=True)
p.add_argument("--freq", default="100MHz")
p.add_argument("--volt", type=float, default=1.0)
p.add_argument("--max-insts", type=int, default=0)
p.add_argument("--l1i", default="8kB")
p.add_argument("--l1d", default="8kB")
a = p.parse_args()

system = System()
system.clk_domain = SrcClockDomain()
system.clk_domain.clock = a.freq
system.clk_domain.voltage_domain = VoltageDomain(voltage=str(a.volt) + "V")
system.mem_mode = "timing"
system.mem_ranges = [AddrRange("64MiB")]

# Core: single-issue, in-order, four stages (Fetch1/Fetch2, Decode, Execute incl. memory and write-back)
system.cpu = ArmMinorCPU()
system.cpu.fetch1FetchLimit = 1
system.cpu.decodeInputWidth = 1
system.cpu.executeInputWidth = 1
system.cpu.executeIssueLimit = 1
system.cpu.executeMemoryIssueLimit = 1
system.cpu.executeMemoryCommitLimit = 1
system.cpu.executeCommitLimit = 1
if a.max_insts:
    system.cpu.max_insts_any_thread = a.max_insts

# Memory hierarchy: 8 kB split L1, no L2
system.membus = SystemXBar()
system.cpu.icache = L1ICache()
system.cpu.dcache = L1DCache()
system.cpu.icache.size = a.l1i
system.cpu.dcache.size = a.l1d
system.cpu.icache.connectCPU(system.cpu)
system.cpu.dcache.connectCPU(system.cpu)
system.cpu.icache.connectBus(system.membus)
system.cpu.dcache.connectBus(system.membus)
system.cpu.createInterruptController()
for intr in system.cpu.interrupts:
    if hasattr(intr, "pio"):
        intr.pio = system.membus.mem_side_ports
        intr.int_requestor = system.membus.cpu_side_ports
        intr.int_responder = system.membus.mem_side_ports

# Low-power memory model (fixed latency in time, so cycles grow with clock speed)
system.mem_ctrl = SimpleMemory(range=system.mem_ranges[0], latency="40ns", bandwidth="1GiB/s")
system.mem_ctrl.port = system.membus.mem_side_ports
system.system_port = system.membus.cpu_side_ports

system.workload = SEWorkload.init_compatible(a.binary)
process = Process()
process.cmd = [a.binary]
system.cpu.workload = process
system.cpu.createThreads()

print("=== Phase 2 microcontroller model ===")
print("Core: ArmMinorCPU, single-issue in-order, 4 stages")
print("Clock:", a.freq, " Voltage:", a.volt, "V")
print("L1 I/D: 8kB each, no L2; memory latency 40ns")
print("=====================================")

root = Root(full_system=False, system=system)
m5.instantiate()
print("Beginning simulation!")
exit_event = m5.simulate()
print(f"Exiting @ tick {m5.curTick()} because {exit_event.getCause()}")
