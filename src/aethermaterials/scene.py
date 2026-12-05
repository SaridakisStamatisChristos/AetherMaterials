"""Canonical orthographic scene geometry and integer sample mapping."""
import math
from itertools import product
import numpy as np
from .models import Structure,Invalid

def sample_index(frame,frames,samples):
    if not 0<=frame<frames or frames<=0 or samples<=0:raise Invalid("invalid frame or sample clock")
    if frames==1:return 0
    q,r=divmod(frame*(samples-1),frames-1)
    return q+int(2*r>frames-1)

def geometry(record,sample=0,deform=0.,space="real"):
    r=record["result"];d=r["data"];s=Structure.model_validate(r["structure"])
    if space not in {"real","reciprocal"}:raise Invalid("scene space")
    if space=="reciprocal":
        if s.mode!="periodic":raise Invalid("reciprocal view needs periodic cell")
        from .crystals import reciprocal
        basis=reciprocal(s)
        rows=d.get("reflections",[])
        points=[{"id":",".join(map(str,row["hkl"])),"position":(np.array(row["hkl"])@basis).tolist(),"occupancy":1.,"Z":0,"I_raw":row["I_raw"],"peak_group":row["peak_group"]} for row in rows]
        return {"space":space,"unit":"A^-1","basis":basis.tolist(),"points":points,"polygons":[],"edges":[]}
    if not math.isfinite(deform) or not 0<=deform<=1:raise Invalid("deformation fraction")
    cell=s.cell if s.mode=="periodic" else None
    pos=s.cartesian
    if "samples" in d:
        if not 0<=sample<len(d["samples"]):raise Invalid("sample range")
        pos=np.asarray(d["samples"][sample]["positions_A"])
    elif "trace" in d:
        if not 0<=sample<len(d["trace"]):raise Invalid("relaxation sample range")
        pos=np.asarray(d["trace"][sample]["positions_A"])
    if "F" in d:
        F=np.eye(3)+deform*(np.array(d["F"])-np.eye(3))
        pos=pos@F.T
        if cell is not None:cell=cell@F.T
    edges=[]
    if cell is not None:
        verts=np.array(list(product([0,1],repeat=3)));pts=verts@cell
        for i,j in product(range(8),repeat=2):
            if i<j and np.count_nonzero(verts[i]-verts[j])==1:edges.append([pts[i].tolist(),pts[j].tolist()])
    points=[{"id":t.id,"position":p.tolist(),"Z":t.Z,"occupancy":t.occupancy} for t,p in zip(s.sites,pos)]
    return {"space":"real","unit":"A","basis":cell.tolist() if cell is not None else [],"points":points,"edges":edges,"polygons":d.get("plane",{}).get("polygons",[])}
def project(points,azimuth=35,elevation=25):
    """Right-handed orthographic camera with explicit depth; no perspective."""
    a,e=np.radians([azimuth,elevation])
    M=np.array([[np.cos(a),np.sin(a)*np.sin(e),np.sin(a)*np.cos(e)],[-np.sin(a),np.cos(a)*np.sin(e),np.cos(a)*np.cos(e)],[0,-np.cos(e),np.sin(e)]])
    return np.asarray(points,dtype=float)@M
