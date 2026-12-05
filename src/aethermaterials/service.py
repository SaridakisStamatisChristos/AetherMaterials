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
    repeat: tuple[int,int,int]=(1,1,1)
    def build(self):
        d=self.model_dump();r=d.pop("repeat");s=crystal(**d)
        return supercell(s,r) if r!=(1,1,1) else s
class Geometry(Strict):
    cutoff_A: FiniteFloat=3.
    hkl: tuple[int,int,int]=(1,1,1)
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
    steps: int=300
    fixed: tuple[str,...]=()
class EOS(Pair):
    scales: tuple[FiniteFloat,...]=(.85,.925,1.,1.075,1.15)
    relax_internal: bool=False
    fmax: FiniteFloat=.001
    relax_steps: int=200
class Dynamics(Pair):
    dt_fs: FiniteFloat=1.
    steps: int=100
    sample_stride: int=10
    seed: int=1
    temperature_K: FiniteFloat=20.
    remove_com: bool=True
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
    name: str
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
    exp=Experiment.model_validate(exp); start=time.time()
    data=compute(exp)
    status=data["data"].get("status")
    status=status if status in {"NONCONVERGED","NUMERIC_FAILURE"} else "OK"
    record={"id":run_id or uuid.uuid4().hex,"schema_version":"1.0","status":status,"input_hash":digest(exp.model_dump(mode="json")),"experiment":exp.model_dump(mode="json"),"environment":doctor(),"started":start,"ended":time.time(),"result":data,"classification":"MODEL_COMPUTED" if exp.method in {"mechanics","potential","relax","eos","nve","rdf-msd","diffraction"} else "DERIVED_STRUCTURE"}
    from .units import CONSTANTS
    record["constants"]=CONSTANTS;record["environment_hash"]=digest(record["environment"])
    record["unit_conventions"]={"length":"A","energy":"eV","time":"fs","stress":"tensile positive","elastic_stress":"Pa","atomistic_stress":"eV/A^3","strain":"engineering Voigt xx yy zz yz xz xy"}
    canonical(record)
    return record

def _worker(payload,id,out):
    try:
        record=run(Experiment.model_validate(decode(payload)),id)
        out.put(("OK",canonical(record)))
    except Unsupported as e:out.put(("UNSUPPORTED",str(e)))
    except ResourceLimit as e:out.put(("RESOURCE_LIMIT",str(e)))
    except ValueError as e:out.put(("INVALID",str(e)))
    except Exception as e:out.put(("NUMERIC_FAILURE",str(e)))

def bounded_run(exp,cancel=None,run_id=None):
    """Spawn child with timeout, cancellation and parent-owned publication."""
    exp=Experiment.model_validate(exp); id=run_id or uuid.uuid4().hex
    payload=canonical(exp.model_dump(mode="json"))
    if exp.method in {"nve","rdf-msd"}:
        p=METHODS[exp.method].model_validate(exp.parameters);n=len(exp.structure.sites) if exp.structure else len(exp.crystal.build().sites)
        if n*(p.steps//max(1,p.sample_stride)+2)*1024>exp.budget.max_memory_MiB*1024**2:raise ResourceLimit("estimated trajectory object memory")
    ctx=mp.get_context("spawn"); q=ctx.Queue(maxsize=1);p=ctx.Process(target=_worker,args=(payload,id,q))
    start=time.monotonic()
    if cancel is not None and cancel.is_set():return {"id":id,"status":"CANCELLED","input_hash":digest(exp.model_dump(mode="json"))}
    p.start()
    try:
        while True:
            if cancel is not None and cancel.is_set(): return {"id":id,"status":"CANCELLED"}
            if time.monotonic()-start>exp.budget.max_wall_s: return {"id":id,"status":"RESOURCE_LIMIT","diagnostic":"wall clock budget"}
            try: kind,result=q.get(timeout=.1)
            except queue.Empty:
                if not p.is_alive(): return {"id":id,"status":"NUMERIC_FAILURE","diagnostic":"worker exited without result"}
                continue
            if kind!="OK": return {"id":id,"status":kind,"diagnostic":result,"input_hash":digest(exp.model_dump(mode="json"))}
            if len(result)>exp.budget.max_memory_MiB*1024**2: return {"id":id,"status":"RESOURCE_LIMIT","diagnostic":"result byte budget"}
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
