"""Row-cell geometry, ASE image lists, spglib symmetry, teaching diffraction."""
from itertools import product
import math
import numpy as np
from ase import Atoms
from ase.neighborlist import neighbor_list
import spglib
from .models import Structure,Site,Invalid,Unsupported,ResourceLimit
from .storage import digest

FCC=[(0,0,0),(0,.5,.5),(.5,0,.5),(.5,.5,0)]
def crystal(kind,a_A=4.,species=29,second_species=17,c_over_a=math.sqrt(8/3),primitive=False):
    if not math.isfinite(a_A) or not 1e-4<=a_A<=1e4: raise Invalid("invalid lattice parameter")
    a=np.eye(3)*a_A
    if kind=="sc": basis=[(0,0,0)]
    elif kind=="bcc": basis=[(0,0,0),(.5,.5,.5)]
    elif kind=="fcc": basis=FCC
    elif kind=="diamond": basis=FCC+[tuple((np.array(p)+.25)%1) for p in FCC]
    elif kind=="rocksalt": basis=FCC+[tuple((np.array(p)+[.5,0,0])%1) for p in FCC]
    elif kind=="hcp":
        if not math.isfinite(c_over_a) or not .1<=c_over_a<=10: raise Invalid("invalid c/a")
        a=a_A*np.array([[1,0,0],[-.5,math.sqrt(3)/2,0],[0,0,c_over_a]])
        basis=[(0,0,0),(2/3,1/3,.5)]
    else: raise Unsupported("unknown crystal")
    if primitive and kind in ("fcc","bcc","diamond","rocksalt"):
        a=a_A*(np.array([[0,1,1],[1,0,1],[1,1,0]]) if kind!="bcc" else np.array([[-1,1,1],[1,-1,1],[1,1,-1]]))*.5
        basis=[(0,0,0)] if kind in ("fcc","bcc") else [(0,0,0),(.25,.25,.25) if kind=="diamond" else (.5,.5,.5)]
    sites=[Site(id=f"s{i}",Z=second_species if kind=="rocksalt" and i>=(1 if primitive else 4) else species,coordinates=p) for i,p in enumerate(basis)]
    return Structure(mode="periodic",cell_A=a.tolist(),pbc=(True,True,True),sites=sites,label=kind+(" primitive" if primitive else " conventional"))

def supercell(s,repeat):
    s.require_bulk()
    if len(repeat)!=3 or any(type(n)!=int or n<=0 for n in repeat): raise Invalid("positive integer repeats required")
    if math.prod(repeat)*len(s.sites)>10000: raise ResourceLimit("supercell size")
    sites=[]
    for image in product(*(range(n) for n in repeat)):
        for t in s.sites:
            sites.append(Site(**{**t.model_dump(),"id":f"s{len(sites)}","parent_id":t.id,"image":image,"coordinates":((np.asarray(t.coordinates)+image)/repeat).tolist(),"disorder_group":None if t.disorder_group is None else f"{t.disorder_group}:{image}"}))
    return Structure(mode="periodic",cell_A=(np.diag(repeat)@s.cell).tolist(),pbc=s.pbc,sites=sites,label=s.label+" supercell",parent_hash=digest(s.model_dump(mode="json")))

def reciprocal(s):
    return 2*np.pi*np.linalg.inv(s.cell).T
def plane(s,hkl):
    if len(hkl)!=3 or any(not isinstance(x,(int,np.integer)) or isinstance(x,bool) for x in hkl) or not any(hkl):raise Invalid("nonzero integer hkl")
    if any(abs(x)>200 for x in hkl):raise ResourceLimit("plane index limit")
    h=np.asarray(hkl,dtype=np.int64)
    g=h@reciprocal(s)
    vertices=np.array(list(product([0,1],repeat=3)))
    vals=vertices@h; polygons=[]
    if vals.max()-vals.min()>200: raise ResourceLimit("plane count")
    for m in range(int(vals.min()),int(vals.max())+1):
        pts=[]
        for i,v in enumerate(vertices):
            for j in range(i+1,len(vertices)):
                w=vertices[j]
                if np.count_nonzero(v-w)!=1: continue
                x,y=vals[i]-m,vals[j]-m
                if x==0: pts.append(v)
                if y==0: pts.append(w)
                if x*y<0: pts.append(v+(w-v)*(-x)/(y-x))
        if not pts: continue
        p=np.unique(np.round(pts,14),axis=0)@s.cell
        if len(p)<3: continue
        center=p.mean(axis=0); e=p[0]-center; e/=np.linalg.norm(e); f=np.cross(g/np.linalg.norm(g),e)
        p=p[np.argsort(np.arctan2((p-center)@f,(p-center)@e))]
        polygons.append({"m":m,"vertices_A":p.tolist()})
    return {"hkl":h.tolist(),"G_A_inv":g.tolist(),"d_A":float(2*np.pi/np.linalg.norm(g)),"polygons":polygons}

def as_atoms(s,ordered=True):
    if ordered: s.require_ordered()
    return Atoms(numbers=[t.Z for t in s.sites],positions=s.cartesian,cell=s.cell_A,pbc=s.pbc,masses=[t.mass for t in s.sites])

def neighbors(s,cutoff_A):
    if not math.isfinite(cutoff_A) or not 0<cutoff_A<=100: raise Invalid("invalid cutoff")
    # Conservative image bound before ASE allocation.
    n=len(s.sites); copies=1
    if s.mode=="periodic":
        b=np.linalg.norm(np.linalg.inv(s.cell),axis=0)*cutoff_A
        copies=math.prod(2*math.ceil(x)+3 if p else 1 for x,p in zip(b,s.pbc))
    if n*n*copies>50_000_000: raise ResourceLimit("neighbor search bound")
    if n*n*copies>1_000_000:
        from scipy.spatial import cKDTree
        if s.mode=="periodic":
            f=s.coordinates.copy()
            for axis,p in enumerate(s.pbc):
                if p:f[:,axis]%=1
            x=f@s.cell
            ranges=[range(-math.ceil(v)-1,math.ceil(v)+2) if p else range(1) for v,p in zip(b,s.pbc)]
            translations=(np.array(k)@s.cell for k in product(*ranges))
        else:
            x=s.cartesian;translations=([0,0,0],)
        tree=cKDTree(x);count=0
        for t in translations:
            count+=tree.count_neighbors(cKDTree(x+t),cutoff_A)
            if count>1_000_000+n:raise ResourceLimit("neighbor preflight output bound")
    i,j,S,D,d=neighbor_list("ijSDd",as_atoms(s,False),cutoff_A,self_interaction=False)
    if len(i)>1_000_000: raise ResourceLimit("neighbor output bound")
    return [{"i":s.sites[x].id,"j":s.sites[y].id,"image":k.tolist(),"displacement_A":v.tolist(),"distance_A":float(r)} for x,y,k,v,r in sorted(zip(i,j,S,D,d),key=lambda a:(a[0],a[1],tuple(a[2])))]

def shells(s,cutoff_A,tolerance_A=1e-6):
    if not math.isfinite(tolerance_A) or tolerance_A<=0: raise Invalid("shell tolerance")
    groups={}
    for row in sorted(neighbors(s,cutoff_A),key=lambda r:(r["i"],r["distance_A"],r["j"],r["image"])):
        group=groups.setdefault(row["i"],[])
        if not group or row["distance_A"]-group[-1]["distance_A"]>tolerance_A:
            group.append({"distance_A":row["distance_A"],"multiplicity":0,"members":[]})
        group[-1]["multiplicity"]+=1
        group[-1]["members"].append({"site":row["j"],"image":row["image"]})
    return groups

def minimum_images(s,delta_A,atol_A=1e-10):
    """Bounded exact search using reciprocal column norms; ties sorted lexicographically."""
    d=np.asarray(delta_A,dtype=float)
    if d.shape!=(3,) or not np.all(np.isfinite(d)):raise Invalid("invalid displacement")
    if s.mode=="isolated":return [(0,0,0)],d,float(np.linalg.norm(d))
    inv=np.linalg.inv(s.cell);f=d@inv
    center=np.array([-round(v) if p else 0 for v,p in zip(f,s.pbc)],dtype=int)
    upper=float(np.linalg.norm((f+center)@s.cell))
    bound=(upper+atol_A)*np.linalg.norm(inv,axis=0)
    ranges=[range(math.ceil(-x-b-1e-12),math.floor(-x+b+1e-12)+1) if p else range(1) for x,b,p in zip(f,bound,s.pbc)]
    if math.prod(len(r) for r in ranges)>100000:raise ResourceLimit("minimum-image enumeration")
    candidates=[]
    for n in product(*ranges):
        v=(f+n)@s.cell;candidates.append((float(np.linalg.norm(v)),n,v))
    if not candidates:raise Invalid("minimum-image search failed")
    best=min(x[0] for x in candidates);ties=sorted((x for x in candidates if abs(x[0]-best)<=atol_A),key=lambda x:x[1])
    return [x[1] for x in ties],ties[0][2],best

def measure(s,first,second,third=None):
    """Minimum-image distance/angle with explicit selected image displacement."""
    index={t.id:i for i,t in enumerate(s.sites)}
    if first not in index or second not in index or (third is not None and third not in index):raise Invalid("unknown site")
    def displacement(a,b):
        d=s.cartesian[index[b]]-s.cartesian[index[a]]
        return minimum_images(s,d)
    images,u,dist=displacement(second,first);out={"distance_A":dist,"displacement_A":u.tolist(),"tied_images":[list(n) for n in images],"selected_image":list(images[0])}
    if third is not None:
        images2,v,_=displacement(second,third);den=np.linalg.norm(u)*np.linalg.norm(v)
        if den==0:raise Invalid("zero angle arm")
        out["angle_deg"]=float(np.degrees(np.arccos(np.clip(u@v/den,-1,1))))
        out["second_displacement_A"]=v.tolist();out["second_selected_image"]=list(images2[0])
    return out

def symmetry(s,symprec=1e-5,angle_tolerance=-1.):
    s.require_bulk(); s.require_ordered()
    if not math.isfinite(symprec) or not 0<symprec<=.5 or not math.isfinite(angle_tolerance): raise Invalid("invalid symmetry tolerance")
    types=[t.Z for t in s.sites]; cell=(s.cell,s.coordinates,types)
    ds=spglib.get_symmetry_dataset(cell,symprec=symprec,angle_tolerance=angle_tolerance)
    if ds is None: raise Invalid("symmetry detection failed")
    # Verify a species-preserving bijection for every operation in the original basis.
    from scipy.optimize import linear_sum_assignment
    from ase.geometry import find_mic
    if len(s.sites)**2*len(ds.rotations)>20_000_000:raise ResourceLimit("symmetry mapping verification bound")
    mappings=[]
    for R,t in zip(ds.rotations,ds.translations):
        transformed=s.coordinates@R.T+t
        mapping=np.full(len(types),-1,dtype=int)
        for z in sorted(set(types)):
            ids=np.flatnonzero(np.asarray(types)==z)
            delta=(transformed[ids,None,:]-s.coordinates[None,ids,:])@s.cell
            _,dist=find_mic(delta.reshape(-1,3),s.cell,pbc=True)
            cost=dist.reshape(len(ids),len(ids))
            # A feasible perfect matching, not minimum sum with an invalid long edge.
            row,col=linear_sum_assignment(cost>symprec+1e-10)
            if np.any(cost[row,col]>symprec+1e-10):raise Invalid("symmetry operation fails bijection tolerance")
            mapping[ids[row]]=ids[col]
        mappings.append(mapping.tolist())
    return {"operation_site_mappings":mappings,"number":int(ds.number),"international":ds.international,"hall":ds.hall,"symprec_A":symprec,"angle_tolerance_deg":angle_tolerance,"rotations":ds.rotations.tolist(),"translations":ds.translations.tolist(),"transformation_matrix":ds.transformation_matrix.tolist(),"origin_shift":ds.origin_shift.tolist(),"mapping_to_primitive":ds.mapping_to_primitive.tolist(),"mass_policy":"atomic number only"}

def diffraction(s,wavelength_A=1.5406,max_two_theta_deg=90.,mode="unit_scatterer",group_tol_deg=1e-7):
    s.require_bulk()
    if mode!="unit_scatterer": raise Unsupported("only teaching unit scatterers available")
    if not math.isfinite(wavelength_A) or wavelength_A<=0 or not 0<max_two_theta_deg<=180 or not 0<group_tol_deg<=.01: raise Invalid("invalid diffraction range")
    scale=2*math.sin(math.radians(max_two_theta_deg/2))/wavelength_A
    if not math.isfinite(scale) or scale*max(np.linalg.norm(s.cell,axis=1))>50000:raise ResourceLimit("hkl enumeration limit")
    bounds=[math.ceil(scale*x) for x in np.linalg.norm(s.cell,axis=1)]
    if math.prod(2*x+1 for x in bounds)>100001: raise ResourceLimit("hkl enumeration limit")
    h=np.array(list(product(*(range(-n,n+1) for n in bounds))),dtype=int)
    h=h[np.any(h!=0,axis=1)]
    norms=np.linalg.norm(h@reciprocal(s),axis=1)
    sine=norms*wavelength_A/(4*np.pi)
    keep=sine<=math.sin(math.radians(max_two_theta_deg/2))+1e-14
    h,norms,sine=h[keep],norms[keep],sine[keep]
    if len(h)*len(s.sites)>10_000_000: raise ResourceLimit("structure factor budget")
    wrapped=s.coordinates%1
    factors=np.exp(2j*np.pi*(h@wrapped.T))@np.array([t.occupancy for t in s.sites])
    angles=np.degrees(2*np.arcsin(np.minimum(sine,1)))
    rows=[]; peaks=[]
    for i in sorted(range(len(h)),key=lambda i:(angles[i],tuple(h[i]))):
        a=float(angles[i]); raw=float(abs(factors[i])**2)
        if not peaks or a-peaks[-1]["two_theta_deg"]>group_tol_deg:
            peaks.append({"two_theta_deg":a,"I_raw":0.,"multiplicity":0})
        p=peaks[-1]; p["I_raw"]+=raw;p["multiplicity"]+=1
        rows.append({"hkl":h[i].tolist(),"d_A":float(2*np.pi/norms[i]),"two_theta_deg":a,"F_real":float(factors[i].real),"F_imag":float(factors[i].imag),"I_raw":raw,"peak_group":len(peaks)-1})
    return {"mode":mode,"wavelength_A":wavelength_A,"warning":"Unit scatterer teaching intensities; not physical X-ray intensities","reflections":rows,"peaks":peaks}

def broaden_diffraction(result,fwhm_deg=.2,points=1200,normalized=False):
    """Area-preserving Gaussian presentation kernel; not an instrument model."""
    if not math.isfinite(fwhm_deg) or not 0<fwhm_deg<=10 or type(points)!=int or not 2<=points<=10000:raise Invalid("broadening domain")
    if len(result["peaks"])*points>10_000_000:raise ResourceLimit("broadening budget")
    sigma=fwhm_deg/(2*math.sqrt(2*math.log(2)))
    x=np.linspace(0,180,points);y=np.zeros_like(x)
    for p in result["peaks"]:
        y+=p["I_raw"]*np.exp(-.5*((x-p["two_theta_deg"])/sigma)**2)/(sigma*math.sqrt(2*math.pi))
    if normalized and np.max(y)>0:y/=np.max(y)
    return {"two_theta_deg":x.tolist(),"intensity":y.tolist(),"kernel":"Gaussian display only","fwhm_deg":fwhm_deg,"normalized":normalized}
