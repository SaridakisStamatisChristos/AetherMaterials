"""Actual timing samples, no asserted speedup. Run on a named reference host."""
import json,platform,time,statistics
from aethermaterials.crystals import crystal,supercell,neighbors,diffraction
from aethermaterials.service import doctor
def measure(name,fn,n=7):
    for _ in range(2):fn()
    raw=[]
    for _ in range(n):
        t=time.perf_counter();fn();raw.append(time.perf_counter()-t)
    return {"name":name,"seconds":raw,"median_s":statistics.median(raw),"p95_nearest_rank_s":sorted(raw)[-1]}
if __name__=="__main__":
    s=supercell(crystal("fcc",4),[4,4,8]);q=supercell(crystal("fcc",4),[2,2,4])
    print(json.dumps({"environment":doctor(),"processor":platform.processor(),"workloads":[measure("512-site directed neighbor list cutoff 3 Å",lambda:neighbors(s,3)),measure("64-site unit scatterer diffraction",lambda:diffraction(q,1.54,60))]},indent=2))
