import re

# ---------------- ASSUMED MODEL PARAMETERS (not measured; stated in the report) ----------------
C_EFF       = 30e-12   # F, effective switched capacitance per active cycle (core + L1 caches)
P_LEAK_REF  = 0.30e-3  # W, leakage at 1.0 V with core, caches and SRAM powered (scales linearly with V)
ACT_CLOCKED = 0.30     # dynamic activity of a clocked cycle that commits no instruction (stall or idle)
ACT_GATED   = 0.05     # same cycle with clock gating applied
P_RET       = 40e-6    # W, SRAM state-retention power for 256 KB (power gating with retention)
P_AON       = 2e-6     # W, always-on domain (real-time clock, sensor-wake controller)
E_WAKE      = 2e-6     # J, energy of one wake-up (rail ramp and state restore)
E_RELOAD    = 15e-6    # J, reload of 256 KB from external memory after deep sleep (about 60 pJ/byte)
PERIOD      = 1.0      # s, one wake-up per second (sensor sampling interval)
# ------------------------------------------------------------------------------------------------

POINTS = [("high", 100e6, 1.0), ("nominal", 50e6, 0.8), ("low", 10e6, 0.6)]

def read(name):
    s = {}
    for line in open(f"phase2/out_{name}/stats.txt"):
        m = re.match(r"^(simSeconds|simInsts|system\.cpu\.numCycles)\s+(\S+)", line)
        if m:
            s[m.group(1)] = float(m.group(2))
    return s

def leak(v):
    return P_LEAK_REF * v

def model(name, f, v):
    s = read(name)
    t, insts, cyc = s["simSeconds"], s["simInsts"], s["system.cpu.numCycles"]
    stalled = cyc - insts
    cv2 = C_EFF * v * v
    r = dict(name=name, f=f, v=v, t=t, cyc=cyc, insts=insts, stalled=stalled)
    r["dyn_ung"] = cv2 * (insts + ACT_CLOCKED * stalled)
    r["dyn_gat"] = cv2 * (insts + ACT_GATED * stalled)
    r["leak_e"] = leak(v) * t
    r["idle_ung"] = cv2 * f * ACT_CLOCKED + leak(v)
    r["idle_gat"] = cv2 * f * ACT_GATED + leak(v)
    return r

def energy(r, policy, period):
    ti = period - r["t"]
    if ti < 0:
        return None
    if policy == "P0 no power management":
        return r["dyn_ung"] + r["leak_e"] + ti * r["idle_ung"]
    if policy == "P1 clock gating":
        return r["dyn_gat"] + r["leak_e"] + ti * r["idle_gat"]
    if policy == "P2 + power gating w/ retention":
        return r["dyn_gat"] + r["leak_e"] + E_WAKE + ti * (P_RET + P_AON)
    if policy == "P3 + deep sleep (state lost)":
        return r["dyn_gat"] + r["leak_e"] + E_WAKE + E_RELOAD + ti * P_AON

rows = [model(*p) for p in POINTS]
POL = ["P0 no power management", "P1 clock gating", "P2 + power gating w/ retention", "P3 + deep sleep (state lost)"]

print("TABLE 1: energy of one run of the sensor task at each DVFS operating point")
print(f"{'point':8}{'MHz':>6}{'V':>5}{'time ms':>10}{'cycles':>10}{'stall%':>8}{'dyn(no CG) uJ':>15}{'dyn(CG) uJ':>12}{'leak uJ':>9}{'total(CG) uJ':>14}")
for r in rows:
    print(f"{r['name']:8}{r['f']/1e6:6.0f}{r['v']:5.1f}{r['t']*1e3:10.2f}{r['cyc']:10.0f}{100*r['stalled']/r['cyc']:8.1f}"
          f"{r['dyn_ung']*1e6:15.1f}{r['dyn_gat']*1e6:12.1f}{r['leak_e']*1e6:9.1f}{(r['dyn_gat']+r['leak_e'])*1e6:14.1f}")

print()
print(f"TABLE 2: average power (uW) over one {PERIOD:g} s wake-up period (task + idle)")
print(f"{'policy':34}" + "".join(f"{r['name']:>10}" for r in rows))
for pol in POL:
    print(f"{pol:34}" + "".join(f"{energy(r, pol, PERIOD)/PERIOD*1e6:10.1f}" for r in rows))

print()
best = min(rows, key=lambda r: r["dyn_gat"] + r["leak_e"])
print(f"TABLE 3: average power (uW) vs wake-up period, operating point = {best['name']} (lowest energy per task)")
periods = [0.1, 0.5, 1.0, 5.0, 10.0]
print(f"{'policy':34}" + "".join(f"{p:>9g}s" for p in periods))
for pol in POL:
    out = []
    for p in periods:
        e = energy(best, pol, p)
        out.append(f"{'n/a':>10}" if e is None else f"{e/p*1e6:10.1f}")
    print(f"{pol:34}" + "".join(out))
print()
print("Reduction of P2 vs P0 at 1 s, high point: %.1f%%" % (100 * (1 - energy(rows[0], POL[2], 1.0) / energy(rows[0], POL[0], 1.0))))
