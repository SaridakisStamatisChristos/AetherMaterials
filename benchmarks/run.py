"""Executable baseline; timings are shared-runner observations, never SOTA claims."""
import json,platform,time,statistics,os,sys,io,math

import numpy as np
from aethermaterials.crystals import crystal,supercell,neighbors,diffraction,as_atoms
from aethermaterials.atomistic import simulate
from aethermaterials.service import doctor,run
from aethermaterials.gallery import gallery
from aethermaterials.render import figure
from ase.neighborlist import neighbor_list
def rss():
    if os.name=="nt":
        import ctypes
        from ctypes import wintypes
        class PMC(ctypes.Structure):
            _fields_=[("cb",wintypes.DWORD),("PageFaultCount",wintypes.DWORD)]+[(k,ctypes.c_size_t) for k in ("PeakWorkingSetSize","WorkingSetSize","QuotaPeakPagedPoolUsage","QuotaPagedPoolUsage","QuotaPeakNonPagedPoolUsage","QuotaNonPagedPoolUsage","PagefileUsage","PeakPagefileUsage")]
        c=PMC();c.cb=ctypes.sizeof(c)
        get_process=ctypes.windll.kernel32.GetCurrentProcess;get_process.restype=wintypes.HANDLE
        get_memory=ctypes.windll.psapi.GetProcessMemoryInfo;get_memory.argtypes=[wintypes.HANDLE,ctypes.POINTER(PMC),wintypes.DWORD];get_memory.restype=wintypes.BOOL
        if not get_memory(get_process(),ctypes.byref(c),c.cb):raise OSError("GetProcessMemoryInfo failed")
        return c.PeakWorkingSetSize
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1024 if sys.platform!="darwin" else 1)
def measure(name,fn,n=7,warm=2,meta=None,target=None):
    for _ in range(warm):fn()
    raw=[];result=None
    for _ in range(n):
        t=time.perf_counter();result=fn();raw.append(time.perf_counter()-t)
    p95=sorted(raw)[math.ceil(.95*len(raw))-1]
    return {"name":name,"workload":meta or {},"seconds":raw,"median_s":statistics.median(raw),"p95_nearest_rank_s":p95,"process_peak_rss_bytes":rss(),"target_s":target,"meets_target":None if target is None else p95<=target}
def main():
    s=supercell(crystal("fcc",4),[4,4,8]);q=supercell(crystal("fcc",4),[2,2,4])
    count=len(neighbors(s,3))
    ase_result=neighbor_list("ijSDd",as_atoms(s),3.,self_interaction=False)
    assert count==len(ase_result[0])
    ids=[t.id for t in s.sites]
    direct={(ids[i],ids[j],tuple(n)):(D,d) for i,j,n,D,d in zip(*ase_result)}
    wrapped={(r["i"],r["j"],tuple(r["image"])):(r["displacement_A"],r["distance_A"]) for r in neighbors(s,3)}
    assert direct.keys()==wrapped.keys()
    for key in direct:
        np.testing.assert_allclose(direct[key][0],wrapped[key][0],atol=1e-12,rtol=1e-12)
        np.testing.assert_allclose(direct[key][1],wrapped[key][1],atol=1e-12,rtol=1e-12)
    # Equivalent numerical neighbor arrays; wrapper additionally serializes rows.
    w=[measure("512-site directed neighbor list wrapper",lambda:neighbors(s,3),meta={"sites":512,"cutoff_A":3,"directed_images":count},target=3),measure("direct ASE neighbor arrays",lambda:neighbor_list("ijSDd",as_atoms(s),3.,self_interaction=False),meta={"sites":512,"cutoff_A":3,"directed_images":count,"output":"numeric arrays; no row materialization"})]
    d=diffraction(q,1.05,90)
    w.append(measure("64-site teaching diffraction",lambda:diffraction(q,1.05,90),meta={"sites":64,"hkl":len(d["reflections"]),"wavelength_A":1.05,"max_two_theta_deg":90},target=2))
    from aethermaterials.service import Experiment
    r=run(Experiment(name="128-atom plate",method="geometry",structure=supercell(crystal("fcc",4),[4,4,2]),parameters={"cutoff_A":3.}))
    def render():
        b=io.BytesIO();figure(r,width=1920,height=1080).savefig(b,format="png");return b.tell()
    w.append(measure("1080p crystal publication",render,meta={"sites":128,"width":1920,"height":1080},target=1))
    md=supercell(crystal("fcc",3.9,18),[4,4,4]);p={"epsilon_eV":.01,"sigma_A":2.5,"cutoff_A":6.25,"cutoff_mode":"smooth"}
    w.append(measure("256-site 1000-step NVE",lambda:simulate(md,p,dt_fs=1,steps=1000,sample_stride=10,seed=123),n=3,warm=0,meta={"sites":256,"steps":1000,"sample_stride":10,"seed":123,"dt_fs":1,"potential":p},target=90))
    from aethermaterials.render import video
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as d:
        i=0
        def movie():
            nonlocal i
            i+=1
            phases={}
            start=time.perf_counter()
            def progress(k,n):
                if k==n:phases["render_seconds"]=time.perf_counter()-start
            out=video(run(gallery()["nve-lj"]),Path(d)/f"movie{i}.mp4",width=1280,height=720,frames=150,fps=30,progress=progress)
            phases["total_seconds"]=time.perf_counter()-start
            phases["post_render_seconds"]=phases["total_seconds"]-phases["render_seconds"]
            phases["bytes"]=out.stat().st_size
            return phases
        raw=[];phases=[]
        for _ in range(3):
            t=time.perf_counter();phases.append(movie());raw.append(time.perf_counter()-t)
        w.append({"name":"720p 150-frame NVE publication","workload":{"sites":32,"frames":150,"fps":30,"width":1280,"height":720},"seconds":raw,"phases":phases,"median_s":statistics.median(raw),"p95_nearest_rank_s":max(raw),"target_s":120,"meets_target":max(raw)<=120,"process_peak_rss_bytes":rss()})
    print(json.dumps({"environment":doctor(),"cpu":platform.processor(),"logical_cpus":os.cpu_count(),"blas_threads":os.environ.get("OPENBLAS_NUM_THREADS"),"workloads":w,"caveat":"shared CI timings, cumulative process peak RSS; no speedup claim"},indent=2))
if __name__=="__main__":main()
