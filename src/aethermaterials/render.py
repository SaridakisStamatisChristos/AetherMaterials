"""CPU canonical publication renderer and explicit sample-index animation."""
from pathlib import Path
import math, json, csv, io, shutil, subprocess, tempfile
import numpy as np
import matplotlib
matplotlib.use("Agg")
from matplotlib.figure import Figure
from itertools import product
from .models import Structure,Invalid,Unsupported
from .storage import atomic,canonical,digest
def figure(record,azimuth=35,elevation=25,step=None,width=1920,height=1080):
    if "result" not in record: raise Invalid("no scientific result to render")
    if not 200<=width<=3840 or not 200<=height<=3840: raise Invalid("figure dimensions")
    r=record["result"];d=r["data"];s=Structure.model_validate(r["structure"])
    fig=Figure(figsize=(width/120,height/120),dpi=120,layout="constrained")
    ax=fig.add_subplot(121,projection="3d");ax.set_proj_type("ortho");ax.view_init(elev=elevation,azim=azimuth)
    pos=s.cartesian
    if step is not None and "samples" in d: pos=np.asarray(d["samples"][step]["positions_A"])
    n=min(len(pos),2000)
    ax.scatter(*pos[:n].T,c=[t.Z for t in s.sites[:n]],cmap="viridis",s=[35*t.occupancy for t in s.sites[:n]],depthshade=False,edgecolors="black",linewidths=.3)
    if s.mode=="periodic":
        verts=np.array(list(product([0,1],repeat=3)));pts=verts@s.cell
        for i,j in product(range(8),repeat=2):
            if i<j and np.count_nonzero(verts[i]-verts[j])==1: ax.plot(*pts[[i,j]].T,color="#64748b",lw=.8)
        ax.set_box_aspect(np.maximum(np.ptp(np.vstack([pos,pts]),axis=0),.1))
        if "plane" in d:
            from mpl_toolkits.mplot3d.art3d import Poly3DCollection
            for poly in d["plane"]["polygons"]: ax.add_collection3d(Poly3DCollection([poly["vertices_A"]],alpha=.2,facecolor="orange"))
    ax.set(xlabel="x (Å)",ylabel="y (Å)",zlabel="z (Å)",title=f"{s.label} | {n}/{len(pos)} sites")
    plot=fig.add_subplot(122)
    if "peaks" in d:
        plot.vlines([p["two_theta_deg"] for p in d["peaks"]],0,[p["I_raw"] for p in d["peaks"]]);plot.set(xlabel="2θ (degrees)",ylabel="Raw teaching intensity",title="Unit scatterer — not physical XRD")
    elif "samples" in d:
        for key,label in [("U_eV","Potential"),("K_eV","Kinetic"),("E_eV","Total")]:plot.plot([t["time_fs"] for t in d["samples"]],[t[key] for t in d["samples"]],label=label)
        plot.set(xlabel="Time (fs)",ylabel="Energy (eV)",title="Generic LJ trajectory");plot.legend()
    elif "directional" in d:
        plot.plot([t["angle_deg"] for t in d["directional"]],[t["E_Pa"]/1e9 for t in d["directional"]]);plot.set(xlabel="Direction in xy (degrees)",ylabel="Young modulus (GPa)",title="Model directional elasticity")
    elif "volumes_A3" in d:
        plot.plot(d["volumes_A3"],d["energies_eV"],"o-");plot.set(xlabel="Cell volume (Å³)",ylabel="Energy (eV)",title="Model EOS samples")
    elif "neighbors" in d:
        plot.hist([t["distance_A"] for t in d["neighbors"]],bins=30);plot.set(xlabel="Distance (Å)",ylabel="Directed images",title="Neighbor distances")
    elif "trace" in d:
        plot.plot([t["step"] for t in d["trace"]],[t["energy_eV"] for t in d["trace"]]);plot.set(xlabel="Iteration",ylabel="Energy (eV)",title="Fixed-cell relaxation")
    elif "forces_eV_A" in d:
        plot.bar(range(len(d["forces_eV_A"])),np.linalg.norm(d["forces_eV_A"],axis=1));plot.set(xlabel="Site index",ylabel="Force norm (eV/Å)",title="Generic LJ forces")
    else:
        plot.axis("off");plot.text(.05,.9,json.dumps(r["metadata"],indent=2),va="top",transform=plot.transAxes)
    fig.suptitle("AetherMaterials | "+record["classification"]+" | "+record["status"])
    return fig
def export(record,path,format=None,width=1920,height=1080):
    p=Path(path);fmt=format or p.suffix[1:]
    if fmt in {"png","svg"}:
        b=io.BytesIO();figure(record,width=width,height=height).savefig(b,format=fmt);raw=b.getvalue()
    elif fmt=="json":raw=canonical(record)
    elif fmt=="csv":
        d=record["result"]["data"];table=next((d[k] for k in ("reflections","neighbors","samples","directional","trace") if k in d),[])
        if not table: raise Unsupported("no tabular result")
        b=io.StringIO();w=csv.DictWriter(b,fieldnames=list(table[0]));w.writeheader()
        for row in table:w.writerow({k:json.dumps(v,allow_nan=False) if isinstance(v,(list,dict)) else v for k,v in row.items()})
        raw=b.getvalue().encode()
    elif fmt=="npz":
        d=record["result"]["data"];arrays={"positions_A":Structure.model_validate(record["result"]["structure"]).cartesian}
        if "samples" in d:
            for k in ("step","time_fs","positions_A","velocity_A_fs","U_eV","K_eV","E_eV","T_K"):arrays[k]=np.asarray([t[k] for t in d["samples"]])
        b=io.BytesIO();np.savez_compressed(b,**arrays);raw=b.getvalue()
    else:raise Unsupported("unknown export format")
    atomic(p,raw)
    import hashlib
    atomic(p.with_suffix(p.suffix+".manifest.json"),canonical({"input_hash":record["input_hash"],"run_hash":digest(record),"sha256":hashlib.sha256(raw).hexdigest(),"format":fmt,"classification":record["classification"]}))
    return p
def video(record,path,fps=30,frames=150,width=1920,height=1080):
    if type(fps)!=int or not 1<=fps<=60 or type(frames)!=int or not 1<=frames<=600 or width%2 or height%2: raise Invalid("video bounds")
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
    directory=p.with_suffix(".frames");directory.mkdir(exist_ok=False)
    samples=record["result"]["data"].get("samples",[]);mapping=[]
    for i in range(frames):
        idx=int(math.floor(i*(len(samples)-1)/max(1,frames-1)+.5-1e-12)) if samples else None
        fig=figure(record,azimuth=35+360*i/frames,step=idx,width=width,height=height)
        fig.savefig(directory/f"{i:06d}.png")
        mapping.append({"frame":i,"video_s":i/fps,"sample_index":idx,"physical_time_fs":samples[idx]["time_fs"] if samples else None})
    atomic(directory/"mapping.json",canonical(mapping))
    ffmpeg=shutil.which("ffmpeg");ffprobe=shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:raise Unsupported("FFmpeg/ffprobe unavailable; frames retained")
    with tempfile.TemporaryDirectory(dir=p.parent) as temp:
        dest=Path(temp)/"video.mp4"
        subprocess.run([ffmpeg,"-v","error","-framerate",str(fps),"-i",str(directory/"%06d.png"),"-frames:v",str(frames),"-c:v","libx264","-pix_fmt","yuv420p",str(dest)],check=True,timeout=300)
        probe=json.loads(subprocess.check_output([ffprobe,"-v","error","-count_frames","-select_streams","v:0","-show_streams","-of","json",str(dest)],timeout=30))["streams"][0]
        if int(probe["nb_read_frames"])!=frames or probe["width"]!=width or probe["height"]!=height or probe["pix_fmt"]!="yuv420p" or abs(float(probe["duration"])-frames/fps)>1/fps:raise Invalid("encoded video qualification failed")
        atomic(p,dest.read_bytes())
        atomic(p.with_suffix(".mp4.json"),canonical({"frames":mapping,"probe":probe,"run_hash":digest(record)}))
    return p
