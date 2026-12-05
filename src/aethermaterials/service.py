"""Shared experiment dispatch and bounded, immutable run publication."""
import importlib.metadata as md
import platform, time, uuid, traceback, multiprocessing as mp, queue
from typing import Literal, Annotated
from pydantic import Field, FiniteFloat, model_validator
import numpy as np
from .models import Strict,Structure,Budget,Invalid,Unsupported,ResourceLimit
from .storage import digest,canonical,decode
from .crystals import crystal,supercell,neighbors,shells,symmetry,reciprocal,diffraction,plane,broaden_diffraction
from .elastic import isotropic,cubic,apply,directional,directional_shear,aggregates
from .atomistic import Potential,evaluate_potential,relax,eos,fit_eos,simulate,rdf,msd
from .cifio import parse_cif
from . import __version__

class CrystalInput(Strict):
    kind: Literal["sc","bcc","fcc","diamond","rocksalt","hcp"]
    a_A: Annotated[FiniteFloat,Field(gt=0)] = 4.
    species: Annotated[int,Field(strict=True,ge=1,le=118)] = 29
    second_species: Annotated[int,Field(strict=True,ge=1,le=118)] = 17
    c_over_a: FiniteFloat = 1.632993161855452
    primitive: bool=False
    repeat: tuple[Annotated[int,Field(strict=True,ge=1)],Annotated[int,Field(strict=True,ge=1)],Annotated[int,Field(strict=True,ge=1)]]=(1,1,1)
    def build(self):
        d=self.model_dump();r=d.pop("repeat");s=crystal(**d)
        return supercell(s,r) if r!=(1,1,1) else s
class Geometry(Strict):
    cutoff_A: FiniteFloat=3.
    hkl: tuple[Annotated[int,Field(strict=True)],Annotated[int,Field(strict=True)],Annotated[int,Field(strict=True)]]=(1,1,1)
class Diffraction(Strict):
    wavelength_A: FiniteFloat=1.5406
    max_two_theta_deg: FiniteFloat=90.
    mode: Literal["unit_scatterer"]="unit_scatterer"
class Symmetry(Strict):
    tolerances_A: tuple[FiniteFloat,...]=(1e-5,1e-3,.01)
    angle_tolerance: FiniteFloat=-1.
class Mechanics(Strict):
    model: Literal["isotropic","cubic"]="isotropic"
    E_Pa: FiniteFloat=200e9
    nu: FiniteFloat=.25
    C11: FiniteFloat=200e9
    C12: FiniteFloat=100e9
    C44: FiniteFloat=50e9
    strain: tuple[FiniteFloat,...] | None=(.001,0,0,0,0,0)
    stress_Pa: tuple[FiniteFloat,...] | None=None
    load_fractions: tuple[FiniteFloat,...]=tuple(i/20 for i in range(21))
    source: str="User-assumed teaching constitutive model"
    temperature_K: FiniteFloat | None=None
    pressure_Pa: FiniteFloat | None=None
    @model_validator(mode="after")
    def load_path_valid(self):
        x=self.load_fractions
        if not 2<=len(x)<=500 or x[0]!=0 or x[-1]!=1 or any(b<=a for a,b in zip(x,x[1:])):raise Invalid("load path must increase from zero to one")
        if not self.source or (self.temperature_K is not None and self.temperature_K<0):raise Invalid("invalid property conditions")
        return self
class Pair(Strict):
    potential: Potential
class Relaxation(Pair):
    method: Literal["FIRE","BFGS"]="FIRE"
    fmax: FiniteFloat=.001
    steps: Annotated[int,Field(strict=True,ge=1,le=2000)]=300
    fixed: tuple[str,...]=()
class EOS(Pair):
    scales: tuple[FiniteFloat,...]=(.85,.925,1.,1.075,1.15)
    relax_internal: bool=False
    fmax: FiniteFloat=.001
    relax_steps: Annotated[int,Field(strict=True,ge=1,le=2000)]=200
class Dynamics(Pair):
    dt_fs: FiniteFloat=1.
    steps: Annotated[int,Field(strict=True,ge=1,le=20000)]=100
    sample_stride: Annotated[int,Field(strict=True,ge=1,le=20000)]=10
    seed: Annotated[int,Field(strict=True,ge=0,lt=2**64)]=1
    temperature_K: FiniteFloat=20.
    remove_com: bool=True
    @model_validator(mode="after")
    def valid_controls(self):
        if self.sample_stride>self.steps or not 0<self.dt_fs<=5 or not 0<=self.temperature_K<=5000:raise Invalid("invalid NVE controls")
        return self
class Observables(Dynamics):
    rmax: FiniteFloat=3.
    bins: int=40
    species_pair: tuple[int,int] | None=None
class CIFInput(Strict):
    text: str
    block: str | None=None

METHODS={"geometry":Geometry,"diffraction":Diffraction,"symmetry":Symmetry,"mechanics":Mechanics,"potential":Pair,"relax":Relaxation,"eos":EOS,"nve":Dynamics,"rdf-msd":Observables,"cif":CIFInput}
class Experiment(Strict):
    schema_version: Literal["1.0"]="1.0"
    name: Annotated[str,Field(min_length=1,max_length=256)]
    method: str
    structure: Structure | None=None
    crystal: CrystalInput | None=None
    parameters: dict
    budget: Budget=Budget()
    @model_validator(mode="after")
    def check(self):
        if self.method not in METHODS: raise Unsupported("unknown method")
        if self.method=="cif":
            if self.structure is not None or self.crystal is not None: raise Invalid("CIF source is authoritative")
        elif (self.structure is None)==(self.crystal is None): raise Invalid("choose one structure source")
        parsed=METHODS[self.method].model_validate(self.parameters)
        object.__setattr__(self,"parameters",parsed.model_dump(mode="json"))
        return self

class NamedExperiment(Strict):
    id: Annotated[str,Field(pattern=r"^[a-zA-Z0-9_.-]{1,128}$")]
    experiment: Experiment

class Project(Strict):
    schema_version: Literal["1.0"]="1.0"
    project_id: Annotated[str,Field(pattern=r"^[a-zA-Z0-9_.-]{1,128}$")]
    name: Annotated[str,Field(min_length=1,max_length=256)]
    experiments: Annotated[tuple[NamedExperiment,...],Field(min_length=1,max_length=100)]
    active_experiment: str
    @model_validator(mode="after")
    def check(self):
        ids=[e.id for e in self.experiments]
        if len(set(ids))!=len(ids) or self.active_experiment not in ids:raise Invalid("duplicate or unknown experiment ID")
        return self
    def select(self,id=None):
        target=id or self.active_experiment
        for e in self.experiments:
            if e.id==target:return e.experiment
        raise Invalid("unknown experiment ID")

def parse_experiment(data):
    if isinstance(data,Experiment):data=data.model_dump(mode="json")
    if isinstance(data,dict) and isinstance(data.get("method"),str) and data["method"] not in METHODS:raise Unsupported("unknown method: "+data["method"])
    return Experiment.model_validate(data)

def validate_project(data):
    if isinstance(data,Project):return Project.model_validate(data.model_dump(mode="json"))
    if isinstance(data,Experiment):return parse_experiment(data)
    if isinstance(data,dict) and "experiments" in data:
        if isinstance(data["experiments"],(list,tuple)):
            for item in data["experiments"]:
                if isinstance(item,dict):parse_experiment(item.get("experiment"))
        return Project.model_validate(data)
    return parse_experiment(data)

def project_experiment(data,id=None):
    p=validate_project(data)
    if isinstance(p,Project):return p.select(id)
    if id is not None and id not in {p.name,"primary"}:raise Invalid("unknown experiment")
    return p

def estimate_bytes(exp):
    """Conservative Python/array payload estimate for bounded execution."""
    import math
    n=len(exp.structure.sites) if exp.structure else (8*math.prod(exp.crystal.repeat) if exp.crystal else 1)
    if exp.crystal is not None:
        c=exp.crystal
        counts={"sc":1,"bcc":2,"fcc":4,"diamond":8,"rocksalt":8,"hcp":2}
        primitives={"bcc":1,"fcc":1,"diamond":2,"rocksalt":2}
        n=(primitives.get(c.kind,counts[c.kind]) if c.primitive else counts[c.kind])*math.prod(c.repeat)
        if n>10000:raise ResourceLimit("supercell site preflight")
    p=METHODS[exp.method].model_validate(exp.parameters)
    # Objects, arrays and serialization; no promise of OS-wide process RSS cap.
    size=1024*n+1024**2
    if exp.method in {"nve","rdf-msd"}:
        if p.sample_stride>p.steps:raise Invalid("sample stride exceeds steps")
        if n>512 or n*(p.steps//p.sample_stride+2)>2_000_000:raise ResourceLimit("trajectory budget")
        size+=n*(p.steps//p.sample_stride+2)*1536
    elif exp.method=="relax":size+=n*(p.steps+1)*256
    elif exp.method=="symmetry":size+=n*n*32
    elif exp.method=="cif":size+=len(p.text.encode("utf-8"))*4
    if size>exp.budget.max_memory_MiB*1024**2:raise ResourceLimit("estimated scientific payload exceeds budget")
    return size

def doctor():
    import shutil
    deps={k:md.version(k) for k in ("numpy","scipy","ase","spglib","gemmi","pydantic","fastapi","matplotlib")}
    return {"version":__version__,"python":platform.python_version(),"platform":platform.platform(),"dependencies":deps,"ffmpeg":shutil.which("ffmpeg"),"ffprobe":shutil.which("ffprobe"),"methods":sorted(METHODS),"runtime_network":False}
def compute(exp):
    exp=Experiment.model_validate(exp)
    p=METHODS[exp.method].model_validate(exp.parameters).model_dump()
    s=exp.structure or (exp.crystal.build() if exp.crystal else None)
    if exp.method=="cif":
        s,source=parse_cif(p["text"].encode(),p["block"])
        result={"source":source}
    elif exp.method=="geometry":
        result={"neighbors":neighbors(s,p["cutoff_A"]),"shells":shells(s,p["cutoff_A"]),"reciprocal_A_inv":reciprocal(s).tolist(),"plane":plane(s,p["hkl"])}
    elif exp.method=="diffraction":
        result=diffraction(s,**p);result["broadened"]=broaden_diffraction(result)
    elif exp.method=="symmetry":
        if not 1<=len(p["tolerances_A"])<=20: raise ResourceLimit("tolerance sweep")
        result={"sweep":[symmetry(s,t,p["angle_tolerance"]) for t in p["tolerances_A"]]}
    elif exp.method=="mechanics":
        C=isotropic(p["E_Pa"],p["nu"]) if p["model"]=="isotropic" else cubic(p["C11"],p["C12"],p["C44"])
        result=apply(C,strain=p["strain"],stress_Pa=p["stress_Pa"])
        result["stiffness_Pa"]=C.tolist()
        result["directional"]=[]
        for t in np.linspace(0,360,181):
            c=np.cos(np.deg2rad(t));v=np.sin(np.deg2rad(t));n=[c,v,0];m=[-v,c,0]
            result["directional"].append({"angle_deg":float(t),"E_Pa":directional(C,n),"G_Pa":directional_shear(C,n,m)})
        result["property_provenance"]={"status":"USER_ASSUMED","source":p["source"],"temperature_K":p["temperature_K"],"pressure_Pa":p["pressure_Pa"],"frame":"Cartesian crystal","unknown_conditions_reason":"not supplied" if p["temperature_K"] is None or p["pressure_Pa"] is None else None}
        result["load_path"]=[{"fraction":float(t),**apply(C,strain=np.array(result["strain_engineering"])*t)} for t in p["load_fractions"]]
        if p["model"]=="cubic": result["aggregates"]=aggregates(p["C11"],p["C12"],p["C44"])
        if s.mode=="periodic": result["deformed_cell_A"]=(s.cell@np.array(result["F"]).T).tolist()
    elif exp.method=="potential": result=evaluate_potential(s,**p)
    elif exp.method=="relax": result=relax(s,**p)
    elif exp.method=="eos":
        result=eos(s,**p)
        v=np.linspace(8,12,9);e=-5+.1*(v-10)**2
        result["analytic_reference"]={"classification":"SYNTHETIC","volumes_A3":v.tolist(),"energies_eV":e.tolist(),"fit":fit_eos(v,e),"equation":"E=-5+0.1(V-10)^2"}
    elif exp.method=="nve": result=simulate(s,**p)
    elif exp.method=="rdf-msd":
        rmax=p.pop("rmax");bins=p.pop("bins");species=p.pop("species_pair");result=simulate(s,**p)
        result["rdf"]=rdf(s,result["samples"],rmax,bins,species_pair=species)
        result["msd_A2"]=msd(result["samples"])
    else: raise Unsupported("unknown method")
    meta={"site_count":len(s.sites),"structure_hash":digest(s.model_dump(mode="json")),"composition":{}}
    for t in s.sites: meta["composition"][str(t.Z)]=meta["composition"].get(str(t.Z),0)+t.occupancy
    if s.mode=="periodic":
        meta["volume_A3"]=s.volume
        if all(s.pbc): meta["density_kg_m3"]=s.density_kg_m3
    return {"structure":s.model_dump(mode="json"),"metadata":meta,"data":result}

def run(exp,run_id=None):
    exp=parse_experiment(exp); start=time.time()
    estimated=estimate_bytes(exp)
    data=compute(exp)
    status=data["data"].get("status")
    status=status if status in {"NONCONVERGED","NUMERIC_FAILURE"} else "OK"
    record={"id":run_id or uuid.uuid4().hex,"schema_version":"1.0","status":status,"input_hash":digest(exp.model_dump(mode="json")),"experiment":exp.model_dump(mode="json"),"environment":doctor(),"started":start,"ended":time.time(),"result":data,"classification":"MODEL_COMPUTED" if exp.method in {"mechanics","potential","relax","eos","nve","rdf-msd","diffraction"} else "DERIVED_STRUCTURE"}
    from .units import CONSTANTS
    record["constants"]=CONSTANTS;record["environment_hash"]=digest(record["environment"]);record["estimated_payload_bytes"]=estimated
    record["unit_conventions"]={"length":"A","energy":"eV","time":"fs","stress":"tensile positive","elastic_stress":"Pa","atomistic_stress":"eV/A^3","strain":"engineering Voigt xx yy zz yz xz xy"}
    canonical(record)
    return record

def _worker(payload,id,out):
    try:
        record=run(parse_experiment(decode(payload)),id)
        out.put(("OK",canonical(record)))
    except Unsupported as e:out.put(("UNSUPPORTED",str(e)))
    except ResourceLimit as e:out.put(("RESOURCE_LIMIT",str(e)))
    except ValueError as e:out.put(("INVALID",str(e)))
    except Exception as e:out.put(("NUMERIC_FAILURE",str(e)))

def bounded_run(exp,cancel=None,run_id=None,*,_worker_target=None):
    """Spawn child with timeout, cancellation and parent-owned publication."""
    exp=parse_experiment(exp); id=run_id or uuid.uuid4().hex
    estimate_bytes(exp)
    payload=canonical(exp.model_dump(mode="json"))
    ctx=mp.get_context("spawn"); q=ctx.Queue(maxsize=1);p=ctx.Process(target=_worker if _worker_target is None else _worker_target,args=(payload,id,q))
    start=time.monotonic()
    def failure(status,diagnostic=None):
        return {"id":id,"schema_version":"1.0","status":status,"diagnostic":diagnostic,"input_hash":digest(exp.model_dump(mode="json")),"experiment":exp.model_dump(mode="json"),"environment":doctor()}
    if cancel is not None and cancel.is_set():return failure("CANCELLED")
    p.start()
    try:
        while True:
            if cancel is not None and cancel.is_set(): return failure("CANCELLED")
            if time.monotonic()-start>exp.budget.max_wall_s: return failure("RESOURCE_LIMIT","wall clock budget")
            try: kind,result=q.get(timeout=.1)
            except queue.Empty:
                if not p.is_alive(): return failure("NUMERIC_FAILURE","worker exited without result")
                continue
            if kind!="OK": return failure(kind,result)
            if len(result)>exp.budget.max_memory_MiB*1024**2: return failure("RESOURCE_LIMIT","result byte budget")
            if cancel is not None and cancel.is_set():return failure("CANCELLED")
            return decode(result,exp.budget.max_memory_MiB*1024**2)
    finally:
        if p.is_alive(): p.terminate()
        p.join(); q.close()

def compare(a,b):
    if a["status"]!="OK" or b["status"]!="OK": raise Invalid("comparison needs completed runs")
    x=a["result"]["metadata"];y=b["result"]["metadata"]
    ad=a["result"]["data"];bd=b["result"]["data"]
    comparable=a["experiment"]["method"]==b["experiment"]["method"]
    return {"input_hashes":[a["input_hash"],b["input_hash"]],"metadata_delta":{k:y[k]-x[k] for k in x.keys()&y.keys() if isinstance(x[k],(int,float)) and isinstance(y[k],(int,float))},"quantity_delta":{k:bd[k]-ad[k] for k in ad.keys()&bd.keys() if comparable and isinstance(ad[k],(int,float)) and isinstance(bd[k],(int,float)) and not isinstance(ad[k],bool)},"methods":[a["experiment"]["method"],b["experiment"]["method"]],"warning":None if comparable else "Different methods: only structure metadata compared"}
