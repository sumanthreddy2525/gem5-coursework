import re, glob, os, sys
# ------------- ASSUMED MODEL (same style as the earlier phase; not measured) -------------
C_EFF=30e-12; ACT_STALL=0.30; ACT_GATED=0.05
P_CORE=0.10e-3; P_KB=0.0125e-3        # leakage at 1.0 V: core + per kB of L1 (8+8 kB gives the earlier 0.30 mW)
E_LINE=64*60e-12                      # J per cache-line fill from external memory (60 pJ/byte, 64 B)
P_RET=40e-6; P_AON=2e-6; E_WAKE=2e-6; PERIOD=1.0
# -------------------------------------------------------------------------------------------
PT={"high":(100e6,1.0),"nom":(50e6,0.8),"low":(10e6,0.6)}
def stat(txt,name):
    m=re.search(r"^"+re.escape(name)+r"\s+(\S+)",txt,re.M); return float(m.group(1)) if m else None
def load(tag):
    p=f"phase3/out/{tag}/stats.txt"
    if not os.path.exists(p): return None
    t=open(p).read()
    r=dict(tag=tag,t=stat(t,"simSeconds"),ins=stat(t,"simInsts"),cyc=stat(t,"system.cpu.numCycles"),
           im=stat(t,"system.cpu.icache.overallMisses::total"),ia=stat(t,"system.cpu.icache.overallAccesses::total"),
           dm=stat(t,"system.cpu.dcache.overallMisses::total"),da=stat(t,"system.cpu.dcache.overallAccesses::total"))
    if None in r.values(): print("MISSING STAT in",tag,[k for k,v in r.items() if v is None]); return None
    w,o,pt,kb=tag.split("_"); r.update(w=w,opt=o,pt=pt,kb=int(kb.rstrip("k")))
    f,v=PT[pt]; r.update(f=f,v=v)
    r["ipc"]=r["ins"]/r["cyc"]; r["imr"]=100*r["im"]/r["ia"]; r["dmr"]=100*r["dm"]/r["da"]
    cv2=C_EFF*v*v; st=r["cyc"]-r["ins"]; mem=(r["im"]+r["dm"])*E_LINE
    r["dyn"]=cv2*(r["ins"]+ACT_STALL*st)+mem; r["dyn_cg"]=cv2*(r["ins"]+ACT_GATED*st)+mem
    r["pleak"]=v*(P_CORE+P_KB*2*r["kb"]); r["leak"]=r["pleak"]*r["t"]
    r["e"]=r["dyn_cg"]+r["leak"]; r["e_nocg"]=r["dyn"]+r["leak"]
    r["epi"]=r["e"]/r["ins"]*1e12; r["edp"]=r["e"]*r["t"]*1e9   # pJ, uJ*ms
    r["uaMHz"]=(cv2*(r["ins"]+ACT_STALL*st)/r["t"])/v/(f/1e6)*1e6  # uA/MHz, dynamic only (no miss energy)
    # average power over one wake-up period
    ti=PERIOD-r["t"]
    r["p0"]=(r["e_nocg"]+ti*(cv2*f*ACT_STALL+r["pleak"]))/PERIOD*1e6
    r["p1"]=(r["e"]+ti*(cv2*f*ACT_GATED+r["pleak"]))/PERIOD*1e6
    r["p2"]=(r["e"]+E_WAKE+ti*(P_RET+P_AON))/PERIOD*1e6
    return r
R={}
for d in sorted(glob.glob("phase3/out/*/")):
    tag=os.path.basename(d.rstrip("/")); r=load(tag)
    if r: R[tag]=r
def hdr(s): print("\n"+s)
hdr("TABLE A: baseline metrics, nominal point (50 MHz, 0.8 V), 8 kB L1, -O2")
print(f"{'workload':9}{'insts':>10}{'cycles':>10}{'IPC':>6}{'stall%':>7}{'I-miss%':>8}{'D-miss%':>8}{'t ms':>8}{'E uJ':>8}{'EPI pJ':>8}{'uA/MHz':>8}")
for w in ("sensor","compute","memory"):
    r=R.get(f"{w}_O2_nom_8k")
    if r: print(f"{w:9}{r['ins']:10.0f}{r['cyc']:10.0f}{r['ipc']:6.2f}{100*(1-r['ipc']):7.1f}{r['imr']:8.3f}{r['dmr']:8.3f}{r['t']*1e3:8.2f}{r['e']*1e6:8.1f}{r['epi']:8.1f}{r['uaMHz']:8.1f}")
hdr("TABLE B: L1 size sweep (I and D each), nominal point")
print(f"{'workload':9}{'KB':>4}{'IPC':>6}{'I-miss%':>8}{'D-miss%':>8}{'t ms':>8}{'dyn uJ':>8}{'leak uJ':>8}{'E uJ':>8}{'EDP':>9}")
for w in ("sensor","compute","memory"):
    rows=[R[k] for k in sorted(R,key=lambda k:R[k]['kb']) if R[k]['w']==w and R[k]['opt']=="O2" and R[k]['pt']=="nom"]
    best=min(rows,key=lambda r:r["e"]) if rows else None
    for r in rows:
        print(f"{w:9}{r['kb']:4}{r['ipc']:6.3f}{r['imr']:8.3f}{r['dmr']:8.3f}{r['t']*1e3:8.2f}{r['dyn_cg']*1e6:8.1f}{r['leak']*1e6:8.1f}{r['e']*1e6:8.1f}{r['edp']:9.1f}{'  <- lowest energy' if r is best else ''}")
hdr("TABLE C: DVFS points, 8 kB L1, -O2 (E = clock-gated task energy)")
print(f"{'workload':9}{'point':>6}{'MHz':>5}{'V':>5}{'t ms':>9}{'IPC':>6}{'dyn uJ':>8}{'leak uJ':>8}{'E uJ':>8}{'EPI pJ':>8}{'P0 uW':>9}{'P2 uW':>8}")
for w in ("sensor","compute","memory"):
    for pt in ("high","nom","low"):
        r=R.get(f"{w}_O2_{pt}_8k")
        if r: print(f"{w:9}{pt:>6}{r['f']/1e6:5.0f}{r['v']:5.1f}{r['t']*1e3:9.2f}{r['ipc']:6.3f}{r['dyn_cg']*1e6:8.1f}{r['leak']*1e6:8.1f}{r['e']*1e6:8.1f}{r['epi']:8.1f}{r['p0']:9.1f}{r['p2']:8.1f}")
hdr("TABLE D: compiler flags, sensor workload, nominal point, 8 kB L1")
print(f"{'flags':7}{'insts':>10}{'cycles':>10}{'IPC':>6}{'t ms':>8}{'E uJ':>8}{'EPI pJ':>8}")
for o in ("O1","O2","O3","Os","O3u"):
    r=R.get(f"sensor_{o}_nom_8k")
    if r: print(f"{o:7}{r['ins']:10.0f}{r['cyc']:10.0f}{r['ipc']:6.3f}{r['t']*1e3:8.2f}{r['e']*1e6:8.1f}{r['epi']:8.1f}")
print("\n(P0 = no power management, P2 = clock gating + power gating with retention, average over a 1 s wake-up period)")

# ---- consistency check with the earlier phase, and sensitivity of the sleep policy ----
E_RELOAD=15e-6
r=R.get("sensor_O2_nom_8k"); h=R.get("sensor_O2_high_8k")
if r:
    st=r["cyc"]-r["ins"]; e2=C_EFF*r["v"]**2*(r["ins"]+ACT_GATED*st)+r["leak"]
    print("\nCHECK 1: sensor, nominal, 8 kB, without miss energy = %.1f uJ (earlier report: 57.2 uJ)" % (e2*1e6))
if r and h:
    d=lambda x: C_EFF*x["v"]**2*(x["ins"]+ACT_GATED*(x["cyc"]-x["ins"]))
    print("CHECK 2: dynamic energy nominal/high = %.2f (theory (0.8/1.0)^2 = 0.64)" % (d(r)/d(h)))
print("\nTABLE E: retention power (assumed) vs break-even sleep interval, deep sleep better only above E_reload/P_ret")
for pr in (10e-6,40e-6,100e-6):
    print(f"  P_ret = {pr*1e6:5.0f} uW -> break-even wake-up interval = {E_RELOAD/pr:6.3f} s")

# ---- TABLE F / G: optimisation steps and final configuration (sensor workload) ----
def row(tag,label):
    r=R.get(tag)
    if not r:
        print(f"{label:24} (missing {tag})"); return None
    print(f"{label:24}{r['f']/1e6:5.0f}{r['v']:5.1f}{r['kb']:4}{r['opt']:>5}{r['ins']:10.0f}{r['ipc']:6.3f}{r['t']*1e3:8.2f}{r['e']*1e6:8.1f}{r['epi']:8.1f}{r['edp']:9.1f}{r['p0']:9.1f}{r['p2']:8.1f}{r['uaMHz']:7.1f}")
    return r
hdr("TABLE F: optimisation steps, sensor workload (E = clock-gated task energy; P0/P2 = average power over 1 s)")
print(f"{'step':24}{'MHz':>5}{'V':>5}{'kB':>4}{'flag':>5}{'insts':>10}{'IPC':>6}{'t ms':>8}{'E uJ':>8}{'EPI':>8}{'EDP':>9}{'P0 uW':>9}{'P2 uW':>8}{'uA/MHz':>7}")
b=row("sensor_O2_high_8k","0 baseline (earlier)")
s1=row("sensor_O2_nom_8k","1 + nominal V/f")
s2=row("sensor_O2_nom_4k","2 + 4 kB L1")
fin=row("sensor_O3u_nom_4k","3 + -O3 unroll")
if b and fin:
    pc=lambda a,c: 100*(a-c)/a
    print("\nFINAL vs BASELINE (sensor):")
    print(f"  average power, baseline P0 -> final P2 : {b['p0']:.1f} -> {fin['p2']:.1f} uW  ({pc(b['p0'],fin['p2']):.1f}% lower)")
    print(f"  average power, final without sleep (P0): {fin['p0']:.1f} uW; with clock gating only (P1): {fin['p1']:.1f} uW")
    print(f"  task energy, baseline no gating -> final: {b['e_nocg']*1e6:.1f} -> {fin['e']*1e6:.1f} uJ  ({pc(b['e_nocg'],fin['e']):.1f}% lower)")
    print(f"  task time {b['t']*1e3:.2f} -> {fin['t']*1e3:.2f} ms ({100*(fin['t']-b['t'])/b['t']:+.1f}%), IPC {b['ipc']:.3f} -> {fin['ipc']:.3f}")
    print(f"  energy-delay product {b['edp']:.0f} -> {fin['edp']:.0f} uJ*ms ({-pc(b['edp'],fin['edp']):+.1f}%)")
hdr("TABLE G: DVFS re-check of the final configuration (-O3 unroll, 4 kB L1)")
print(f"{'point':24}{'MHz':>5}{'V':>5}{'kB':>4}{'flag':>5}{'insts':>10}{'IPC':>6}{'t ms':>8}{'E uJ':>8}{'EPI':>8}{'EDP':>9}{'P0 uW':>9}{'P2 uW':>8}{'uA/MHz':>7}")
for pt in ("high","nom","low"): row(f"sensor_O3u_{pt}_4k","final config, "+pt)

# ---- TABLE H / I: final choice after seeing the flag x cache interaction (sensor workload) ----
def row2(tag,label):
    r=R.get(tag)
    if not r:
        print(f"{label:26} (missing {tag})"); return None
    print(f"{label:26}{r['f']/1e6:5.0f}{r['v']:5.1f}{r['kb']:4}{r['opt']:>5}{r['ins']:10.0f}{r['ipc']:6.3f}{r['imr']:8.3f}{r['dmr']:8.3f}{r['t']*1e3:8.2f}{r['e']*1e6:8.1f}{r['epi']:7.1f}{r['edp']:9.1f}{r['p0']:9.1f}{r['p2']:8.1f}{r['uaMHz']:7.1f}")
    return r
H2=f"{'step':26}{'MHz':>5}{'V':>5}{'kB':>4}{'flag':>5}{'insts':>10}{'IPC':>6}{'I-miss%':>8}{'D-miss%':>8}{'t ms':>8}{'E uJ':>8}{'EPI':>7}{'EDP':>9}{'P0 uW':>9}{'P2 uW':>8}{'uA/MHz':>7}"
hdr("TABLE H: optimisation steps, sensor workload, with miss rates")
print(H2)
b=row2("sensor_O2_high_8k","0 baseline (earlier)")
row2("sensor_O2_nom_8k","1 + nominal V/f")
row2("sensor_O2_nom_4k","2 + 4 kB L1 (-O2)")
row2("sensor_O3u_nom_4k","3a -O3 unroll, 4 kB (worse)")
fin=row2("sensor_O3u_nom_8k","3b -O3 unroll, 8 kB (final)")
if b and fin:
    pc=lambda a,c: 100*(a-c)/a
    print("\nFINAL (-O3 -funroll-loops, 8 kB L1, 50 MHz / 0.8 V) vs BASELINE (-O2, 8 kB, 100 MHz / 1.0 V):")
    print(f"  average power, baseline P0 -> final P2 : {b['p0']:.1f} -> {fin['p2']:.1f} uW  ({pc(b['p0'],fin['p2']):.1f}% lower)")
    print(f"  average power, final P0 / P1 / P2      : {fin['p0']:.1f} / {fin['p1']:.1f} / {fin['p2']:.1f} uW")
    print(f"  task energy, baseline no gating -> final: {b['e_nocg']*1e6:.1f} -> {fin['e']*1e6:.1f} uJ  ({pc(b['e_nocg'],fin['e']):.1f}% lower)")
    print(f"  task energy, baseline clock-gated -> final: {b['e']*1e6:.1f} -> {fin['e']*1e6:.1f} uJ  ({pc(b['e'],fin['e']):.1f}% lower)")
    print(f"  task time {b['t']*1e3:.2f} -> {fin['t']*1e3:.2f} ms ({100*(fin['t']-b['t'])/b['t']:+.1f}%), IPC {b['ipc']:.3f} -> {fin['ipc']:.3f}")
    print(f"  energy per instruction {b['epi']:.1f} -> {fin['epi']:.1f} pJ; energy-delay product {b['edp']:.0f} -> {fin['edp']:.0f} uJ*ms ({-pc(b['edp'],fin['edp']):+.1f}%)")
hdr("TABLE I: DVFS re-check of the final configuration (-O3 unroll, 8 kB L1)")
print(H2)
for pt in ("high","nom","low"): row2(f"sensor_O3u_{pt}_8k","final config, "+pt)
