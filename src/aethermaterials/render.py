"""CPU canonical publication renderer and explicit sample-index animation."""
from pathlib import Path
import math, json, csv, io, shutil, subprocess, tempfile
import numpy as np
import matplotlib
matplotlib.use("Agg")
matplotlib.rcParams["svg.hashsalt"]="aethermaterials-v1"
from matplotlib.figure import Figure
from itertools import product
from .models import Structure,Invalid,Unsupported
from .storage import atomic,canonical,digest,save_npz
from .scene import geometry,sample_index
def figure(record,azimuth=35,elevation=25,step=None,width=1920,height=1080,deform=0.,normalized=False,broaden=False,theme="light",slice_fraction=None):
    if theme not in {"light","dark","mono"}:raise Invalid("figure theme")
    if "result" not in record: raise Invalid("no scientific result to render")
    if not 200<=width<=3840 or not 200<=height<=3840: raise Invalid("figure dimensions")
    r=record["result"];d=r["data"];s=Structure.model_validate(r["structure"])
    fig=Figure(figsize=(width/120,height/120),dpi=120,layout="constrained")
    layout=(211,212) if height>width else (121,122)
    ax=fig.add_subplot(layout[0],projection="3d");ax.set_proj_type("ortho");ax.view_init(elev=elevation,azim=azimuth)
    scene=geometry(record,step or 0,deform);pos=np.asarray([p["position"] for p in scene["points"]])
    indices=np.arange(len(pos))
    if slice_fraction is not None:
        if s.mode!="periodic" or not math.isfinite(slice_fraction) or not 0<=slice_fraction<=1:raise Invalid("fractional c presentation slice requires periodic structure")
        indices=indices[(np.linalg.solve(np.asarray(scene["basis"]).T,pos.T).T[:,2]%1)<=slice_fraction+1e-12]
    indices=indices[:2000];n=len(indices)
    ax.scatter(*pos[indices].T,c=[s.sites[i].Z for i in indices],cmap="gray" if theme=="mono" else "viridis",s=[35*s.sites[i].occupancy for i in indices],depthshade=False,edgecolors="black",linewidths=.3)
    if s.mode=="periodic":
        verts=np.array(list(product([0,1],repeat=3)));pts=verts@np.array(scene["basis"])
        for i,j in product(range(8),repeat=2):
            if i<j and np.count_nonzero(verts[i]-verts[j])==1: ax.plot(*pts[[i,j]].T,color="#64748b",lw=.8)
        ax.set_box_aspect(np.maximum(np.ptp(np.vstack([pos,pts]),axis=0),.1))
        for label,v in zip("abc",scene["basis"]):
            ax.plot(*np.array([[0,0,0],v]).T,lw=1.5);ax.text(*v,label)
        if "plane" in d:
            from mpl_toolkits.mplot3d.art3d import Poly3DCollection
            for poly in d["plane"]["polygons"]: ax.add_collection3d(Poly3DCollection([poly["vertices_A"]],alpha=.2,facecolor="orange"))
    ax.set(xlabel="x (Å)",ylabel="y (Å)",zlabel="z (Å)",title=f"{s.label} | {n}/{len(pos)} sites")
    if slice_fraction is not None:ax.set_title(f"Presentation c slice ≤ {slice_fraction:.2f} | {n}/{len(pos)} sites")
    if not s.ordered:ax.text2D(.02,.02,"Marker area proportional to occupancy",transform=ax.transAxes,fontsize=8)
    plot=fig.add_subplot(layout[1])
    if "peaks" in d:
        y=np.array([p["I_raw"] for p in d["peaks"]]);scale=max(y,default=0) if normalized else 1
        plot.vlines([p["two_theta_deg"] for p in d["peaks"]],0,y/(scale or 1))
        if broaden:
            from .crystals import broaden_diffraction
            curve=broaden_diffraction(d,normalized=normalized)
            twin=plot.twinx();twin.plot(curve["two_theta_deg"],curve["intensity"],color="orange",alpha=.7);twin.set_ylabel("Gaussian display density")
        plot.set(xlabel="2θ (degrees)",ylabel="Normalized teaching intensity" if normalized else "Raw teaching intensity",title="Unit scatterer — not physical XRD")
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
    if "samples" in d and step is not None:ax.set_title(f"{s.label} | t={d['samples'][step]['time_fs']:.3g} fs")
    if "F" in d:ax.set_title(f"{s.label} | physical load fraction {deform:.3f}")
    if theme=="dark":
        fig.set_facecolor("#101b2c")
        for a in fig.axes:
            a.set_facecolor("#101b2c");a.tick_params(colors="#e5edf6")
            for label in (a.title,a.xaxis.label,a.yaxis.label,*([a.zaxis.label] if hasattr(a,"zaxis") else []),*a.texts):label.set_color("#e5edf6")
            if hasattr(a,"zaxis"):a.zaxis.set_tick_params(colors="#e5edf6")
            for spine in a.spines.values():spine.set_color("#74849a")
    fig.suptitle("AetherMaterials | "+record["classification"]+" | "+record["status"],color="#e5edf6" if theme=="dark" else "black")
    return fig
def export(record,path,format=None,width=1920,height=1080,transparent=False,theme="light",normalized=False,broaden=False):
    p=Path(path);fmt=format or p.suffix[1:]
    if fmt in {"png","svg"}:
        b=io.BytesIO();figure(record,width=width,height=height,theme=theme,normalized=normalized,broaden=broaden,deform=1.).savefig(b,format=fmt,transparent=transparent,metadata={"Date":None} if fmt=="svg" else {"Software":"AetherMaterials"});raw=b.getvalue()
    elif fmt=="json":raw=canonical(record)
    elif fmt=="csv":
        d=record["result"]["data"];table=next((d[k] for k in ("reflections","neighbors","samples","directional","trace") if k in d),[])
        if not table and "volumes_A3" in d:table=[{"volume_A3":v,"energy_eV":e} for v,e in zip(d["volumes_A3"],d["energies_eV"])]
        if not table and "forces_eV_A" in d:table=[{"site":t["id"],"fx_eV_A":v[0],"fy_eV_A":v[1],"fz_eV_A":v[2]} for t,v in zip(record["result"]["structure"]["sites"],d["forces_eV_A"])]
        if not table:table=[{"id":t["id"],"Z":t["Z"],"coordinates":t["coordinates"],"occupancy":t["occupancy"]} for t in record["result"]["structure"]["sites"]]
        b=io.StringIO();w=csv.DictWriter(b,fieldnames=list(table[0]));w.writeheader()
        for row in table:w.writerow({k:json.dumps(v,allow_nan=False) if isinstance(v,(list,dict)) else v for k,v in row.items()})
        raw=b.getvalue().encode()
    elif fmt=="npz":
        d=record["result"]["data"];arrays={"positions_A":Structure.model_validate(record["result"]["structure"]).cartesian}
        if "samples" in d:
            for k in ("step","time_fs","positions_A","velocity_A_fs","U_eV","K_eV","E_eV","T_K","fractional_wrapped","fractional_unwrapped","image"):
                if k in d["samples"][0] and d["samples"][0][k] is not None:arrays[k]=np.asarray([t[k] for t in d["samples"]])
        for k,v in d.items():
            if k in {"samples","trace"}:continue
            if isinstance(v,list):
                try:
                    a=np.asarray(v)
                    if a.dtype.kind in "biufc" and np.all(np.isfinite(a)):arrays[k]=a
                except (ValueError,TypeError):pass
        for group in ("rdf","broadened","analytic_reference"):
            for k,v in d.get(group,{}).items():
                if isinstance(v,list):
                    a=np.asarray(v)
                    if a.dtype.kind in "biufc" and np.all(np.isfinite(a)):arrays[group+"_"+k]=a
        for table_name in ("reflections","neighbors","directional","trace","load_path"):
            table=d.get(table_name,[])
            if table:
                for k in table[0]:
                    try:
                        a=np.asarray([row[k] for row in table])
                        if a.dtype.kind in "biufc" and np.all(np.isfinite(a)):arrays[table_name+"_"+k]=a
                    except (ValueError,TypeError):pass
        b=io.BytesIO();np.savez_compressed(b,**arrays);raw=b.getvalue()
    else:raise Unsupported("unknown export format")
    side=p.with_suffix(p.suffix+".manifest.json")
    if side.exists():side.unlink()
    atomic(p,raw)
    import hashlib
    manifest={"input_hash":record["input_hash"],"run_hash":digest(record),"sha256":hashlib.sha256(raw).hexdigest(),"format":fmt,"classification":record["classification"],"units":record.get("unit_conventions",{}),"environment":record.get("environment",{}),"validity":record["status"]}
    if fmt=="npz":manifest["arrays"]={k:{"shape":list(a.shape),"dtype":a.dtype.str} for k,a in arrays.items()}
    atomic(side,canonical(manifest))
    return p
def video(record,path,fps=30,frames=150,width=1920,height=1080,cancel=None,progress=None,view="auto"):
    if type(fps)!=int or not 1<=fps<=60 or type(frames)!=int or not 1<=frames<=600 or width%2 or height%2: raise Invalid("video bounds")
    data=record["result"]["data"];samples=data.get("samples",[]);trace=data.get("trace",[])
    if view=="auto":view="trajectory" if samples else "relaxation" if trace else "strain" if "F" in data else "orbit"
    if view not in {"trajectory","relaxation","strain","orbit","slice"}:raise Invalid("animation view")
    if view=="trajectory" and not samples or view=="relaxation" and not trace or view=="strain" and "F" not in data:raise Unsupported("requested animation needs corresponding stored scientific data")
    if view=="slice" and record["result"]["structure"]["mode"]!="periodic":raise Unsupported("fractional slice requires a periodic structure")
    sequence=samples if view=="trajectory" else trace if view=="relaxation" else []
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
    directory=p.with_suffix(".frames");directory.mkdir(exist_ok=False)
    mapping=[]
    for i in range(frames):
        if cancel is not None and cancel.is_set():
            atomic(directory/"mapping.json",canonical(mapping));raise InterruptedError("video cancelled; valid frames retained")
        idx=sample_index(i,frames,len(sequence)) if sequence else None
        fraction=i/max(1,frames-1)
        fig=figure(record,azimuth=35+360*i/frames if view=="orbit" else 35,step=idx,width=width,height=height,deform=fraction if view=="strain" else 0.,slice_fraction=fraction if view=="slice" else None)
        fig.savefig(directory/f"{i:06d}.png")
        mapping.append({"frame":i,"video_s":i/fps,"sample_index":idx,"physical_time_fs":samples[idx]["time_fs"] if view=="trajectory" else None,"solver_step":sequence[idx]["step"] if sequence else None,"load_fraction":fraction if view=="strain" else None,"slice_fraction":fraction if view=="slice" else None,"view":view})
        if progress:progress(i+1,frames)
    atomic(directory/"mapping.json",canonical(mapping))
    ffmpeg=shutil.which("ffmpeg");ffprobe=shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:raise Unsupported("FFmpeg/ffprobe unavailable; frames retained")
    with tempfile.TemporaryDirectory(dir=p.parent) as temp:
        dest=Path(temp)/"video.mp4"
        import time
        args=[ffmpeg,"-v","error","-framerate",str(fps),"-i",str(directory/"%06d.png"),"-frames:v",str(frames),"-c:v","libx264","-pix_fmt","yuv420p",str(dest)]
        proc=subprocess.Popen(args);deadline=time.monotonic()+300
        try:
            while proc.poll() is None:
                if cancel is not None and cancel.is_set():raise InterruptedError("encoding cancelled")
                if time.monotonic()>deadline:raise TimeoutError("encoding timeout")
                time.sleep(.1)
            if proc.returncode:raise subprocess.CalledProcessError(proc.returncode,args)
        finally:
            if proc.poll() is None:proc.kill();proc.wait()
        probe=json.loads(subprocess.check_output([ffprobe,"-v","error","-count_frames","-select_streams","v:0","-show_streams","-of","json",str(dest)],timeout=30))["streams"][0]
        if int(probe["nb_read_frames"])!=frames or probe["width"]!=width or probe["height"]!=height or probe["pix_fmt"]!="yuv420p" or abs(float(probe["duration"])-frames/fps)>1/fps:raise Invalid("encoded video qualification failed")
        from fractions import Fraction
        if Fraction(probe["avg_frame_rate"])!=fps or probe["codec_name"]!="h264":raise Invalid("video codec or frame rate mismatch")
        from .storage import file_sha
        side=p.with_suffix(".mp4.json")
        if side.exists():side.unlink()
        atomic(p,dest.read_bytes())
        for item in mapping:item["sha256"]=file_sha(directory/f"{item['frame']:06d}.png")
        atomic(side,canonical({"frames":mapping,"probe":probe,"run_hash":digest(record),"video_sha256":file_sha(p)}))
    return p
