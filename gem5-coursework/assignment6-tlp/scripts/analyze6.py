import re, glob, os, csv, sys
CYC=["numCycles"]
INS=["commitStats0.numInsts","committedInsts","numInsts"]
def parse(path):
    txt=open(path).read()
    d={"simSeconds":None,"simInsts":None,"cpus":{}}
    for k in ("simSeconds","simInsts"):
        m=re.search(r"^"+k+r"\s+(\S+)",txt,re.M); d[k]=float(m.group(1)) if m else None
    for m in re.finditer(r"^system\.cpu(\d*)\.(\S+)\s+(\S+)",txt,re.M):
        c=int(m.group(1)) if m.group(1) else 0
        d["cpus"].setdefault(c,{})
        try: d["cpus"][c][m.group(2)]=float(m.group(3))
        except ValueError: pass
    for m in re.finditer(r"^system\.cpu(\d*)\.commitStats0\.committedInstType::((?:Float|Simd)\w*)\s+(\d+)",txt,re.M):
        c=int(m.group(1)) if m.group(1) else 0
        d["cpus"].setdefault(c,{})
        d["cpus"][c]["fp"]=d["cpus"][c].get("fp",0)+int(m.group(3))
    return d
def first(dct,names):
    for n in names:
        if n in dct: return dct[n]
    return None
R={}
for p in sorted(glob.glob("phase6/out/*/stats.txt")):
    tag=os.path.basename(os.path.dirname(p))
    m=re.match(r"op(\d+)_is(\d+)_t(\d+)_n(\d+)$",tag)
    if not m: continue
    op,iss,T,N=map(int,m.groups()); d=parse(p)
    if d["simSeconds"] is None or not d["cpus"]: print("MISSING stats in",tag); continue
    cyc=[first(d["cpus"].get(c,{}),CYC) for c in range(T)]
    ins=[first(d["cpus"].get(c,{}),INS) for c in range(T)]
    fp=[d["cpus"].get(c,{}).get("fp",0) for c in range(T)]
    if None in cyc: print("MISSING numCycles in",tag,"cpus found:",sorted(d["cpus"])); continue
    if None in ins:
        ins=[d["simInsts"]/T]*T
        if not R.get("_note"): print("NOTE: per-cpu instruction stat not found, per-thread instructions estimated as total/T"); R["_note"]=1
    R[(op,iss,T,N)]=dict(t=d["simSeconds"]*1e6,cyc=cyc,ins=ins,fp=fp,
        ipc=sum(i/c for i,c in zip(ins,cyc))/T, cpi=sum(c/i for i,c in zip(ins,cyc))/T,
        util=100*sum(f*iss/c for f,c in zip(fp,cyc))/T, tot=sum(ins))
R.pop("_note",None)
sizes=sorted({k[3] for k in R}); designs=sorted({(k[0],k[1]) for k in R}); threads=sorted({k[2] for k in R})
rows=[]
for N in sizes:
    print(f"\n===== vector length N = {N} =====")
    for title,fn in (("Simulated time (us)",lambda r,b:f"{r['t']:9.1f}"),
                     ("Parallel speedup vs 1 thread, same design",lambda r,b:f"{b['t']/r['t']:9.2f}"),
                     ("Parallel efficiency (speedup / threads), %",lambda r,b,T=None:None),
                     ("Mean IPC per thread",lambda r,b:f"{r['ipc']:9.3f}"),
                     ("Mean CPI per thread",lambda r,b:f"{r['cpi']:9.3f}"),
                     ("FloatSimd FU utilisation, % of cycles (ops x issueLat / cycles)",lambda r,b:f"{r['util']:9.1f}"),
                     ("Total committed instructions (all threads)",lambda r,b:f"{r['tot']:9.0f}")):
        print("\n"+title)
        print(f"{'opLat/issueLat':16}"+"".join(f"{('T='+str(T)):>9}" for T in threads))
        for (op,iss) in designs:
            line=f"{op}/{iss:<14}"
            for T in threads:
                r=R.get((op,iss,T,N)); b=R.get((op,iss,1,N))
                if not r or not b: line+=f"{'-':>9}"; continue
                if title.startswith("Parallel efficiency"): line+=f"{100*b['t']/r['t']/T:9.1f}"
                else: line+=fn(r,b)
            print(line)
    print("\nBest design (shortest time) per thread count:")
    for T in threads:
        c=[((R[(op,iss,T,N)]['t']),op,iss) for (op,iss) in designs if (op,iss,T,N) in R]
        if c:
            c.sort(); worst=c[-1]
            print(f"  T={T}: {c[0][1]}/{c[0][2]} at {c[0][0]:.1f} us  (slowest {worst[1]}/{worst[2]} at {worst[0]:.1f} us, spread {100*(worst[0]-c[0][0])/c[0][0]:.1f}%)")
    for (op,iss) in designs:
        for T in threads:
            r=R.get((op,iss,T,N)); b=R.get((op,iss,1,N))
            if r and b: rows.append([N,op,iss,T,round(r['t'],2),round(b['t']/r['t'],3),round(100*b['t']/r['t']/T,2),round(r['ipc'],4),round(r['cpi'],4),round(r['util'],2),int(r['tot'])])
with open("phase6/results.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["N","opLat","issueLat","threads","time_us","speedup","efficiency_pct","ipc_per_thread","cpi_per_thread","fu_util_pct","total_insts"]); w.writerows(rows)
print("\nwrote phase6/results.csv (",len(rows),"rows )")
