"""ASE-backed explicit Lennard-Jones model; never an elemental certification."""
import math
import numpy as np
from ase.calculators.lj import LennardJones
from ase.constraints import FixAtoms
from ase.optimize import FIRE,BFGS
from ase.md.verlet import VelocityVerlet
from ase import units
from ase.geometry import find_mic
from .models import Strict,Structure,Invalid,ResourceLimit,Unsupported
from .crystals import as_atoms,neighbors
from pydantic import Field,FiniteFloat,model_validator
from typing import Annotated,Literal

class GuardedLJ(LennardJones):
    """Reject overlaps on every calculator call, not merely the input geometry."""
    def calculate(self,atoms=None,properties=None,system_changes=None):
        from ase.neighborlist import neighbor_list
        from ase.calculators.calculator import all_changes
        if atoms is not None:
            d=neighbor_list("d",atoms,.2*self.parameters.sigma,self_interaction=False)
            if len(d):raise Invalid("LJ overlap during calculation")
        return super().calculate(atoms,properties if properties is not None else ["energy"],system_changes if system_changes is not None else all_changes)

class Potential(Strict):
    epsilon_eV: Annotated[FiniteFloat,Field(gt=0,le=100)]
    sigma_A: Annotated[FiniteFloat,Field(gt=0,le=100)]
    cutoff_A: Annotated[FiniteFloat,Field(gt=0,le=100)]
    cutoff_mode: Literal["energy_shifted","smooth"]="smooth"
    switch_A: FiniteFloat | None=None
    @model_validator(mode="after")
    def check(self):
        if self.cutoff_A<=self.sigma_A: raise Invalid("cutoff must exceed sigma")
        if self.cutoff_mode=="smooth" and not 0<(self.switch_A if self.switch_A is not None else .66*self.cutoff_A)<self.cutoff_A: raise Invalid("invalid switch radius")
        if self.cutoff_mode=="energy_shifted" and self.switch_A is not None: raise Invalid("switch incompatible with shifted mode")
        return self

def setup(s,p):
    p=Potential.model_validate(p); s.require_ordered()
    a=as_atoms(s)
    for row in neighbors(s,p.cutoff_A):
        if row["distance_A"]<.2*p.sigma_A: raise Invalid("near-overlap before LJ calculation")
    a.calc=GuardedLJ(epsilon=p.epsilon_eV,sigma=p.sigma_A,rc=p.cutoff_A,ro=p.switch_A if p.switch_A is not None else .66*p.cutoff_A,smooth=p.cutoff_mode=="smooth")
    return a,p
def snapshot(a):
    energy=float(a.get_potential_energy());forces=a.get_forces()
    if not np.isfinite(energy) or not np.all(np.isfinite(forces)): raise Invalid("nonfinite model result")
    return {"energy_eV":energy,"forces_eV_A":forces.tolist()}
def evaluate_potential(s,potential):
    a,p=setup(s,potential); d=snapshot(a)
    d.update({"potential":p.model_dump(),"status":"MODEL_COMPUTED","warning":"Generic LJ model, not validated elemental material"})
    d["stress_eV_A3"]=a.get_stress().tolist() if s.mode=="periodic" and all(s.pbc) else None
    if d["stress_eV_A3"] is not None and not np.all(np.isfinite(d["stress_eV_A3"])):raise Invalid("nonfinite stress")
    d["stress_convention"]="configurational tensile-positive Voigt xx yy zz yz xz xy"
    return d
def derived(s,a):
    pos=a.get_positions() if s.mode=="isolated" else a.get_scaled_positions(wrap=False)
    return Structure.model_validate({**s.model_dump(),"sites":[{**t.model_dump(),"coordinates":x.tolist()} for t,x in zip(s.sites,pos)]})
def relax(s,potential,method="FIRE",fmax=.001,steps=300,fixed=()):
    if method not in {"FIRE","BFGS"} or not 0<fmax<=1 or type(steps)!=int or not 0<steps<=2000: raise Invalid("invalid relaxation controls")
    a,p=setup(s,potential)
    ids=[t.id for t in s.sites]
    if set(fixed)-set(ids) or len(set(fixed))==len(ids): raise Invalid("invalid fixed site set")
    if fixed: a.set_constraint(FixAtoms(indices=[ids.index(x) for x in fixed]))
    trace=[]
    def record():
        f=a.get_forces();energy=float(a.get_potential_energy())
        if not np.all(np.isfinite(f)) or not np.isfinite(energy) or not np.all(np.isfinite(a.positions)):raise Invalid("nonfinite relaxation state")
        trace.append({"step":len(trace),"energy_eV":energy,"max_force_eV_A":float(np.max(np.linalg.norm(f,axis=1))),"positions_A":a.positions.tolist()})
    opt=(FIRE if method=="FIRE" else BFGS)(a,logfile=None)
    opt.attach(record,interval=1)
    try:opt.run(fmax=fmax,steps=steps)
    except (Invalid,FloatingPointError,OverflowError) as e:
        return {"status":"NUMERIC_FAILURE","model_status":"MODEL_COMPUTED","trace":trace,"last_valid_index":len(trace)-1,"diagnostic":str(e),"potential":p.model_dump(),"warning":"Invalid relaxation step; only last valid states retained"}
    result=derived(s,a); f,_=setup(result,p)
    if fixed: f.set_constraint(a.constraints)
    max_force=float(np.max(np.linalg.norm(f.get_forces(),axis=1)))
    return {"status":"OK" if max_force<=fmax else "NONCONVERGED","model_status":"MODEL_COMPUTED","structure":result.model_dump(mode="json"),"trace":trace,"max_force_eV_A":max_force,"potential":p.model_dump(),"warning":"Local relaxation of generic LJ model"}
def fit_eos(volumes,energies):
    v=np.asarray(volumes,float); e=np.asarray(energies,float)
    if v.ndim!=1 or v.shape!=e.shape or len(v)<5 or len(np.unique(v))!=len(v) or not np.all(np.isfinite(v)) or not np.all(np.isfinite(e)) or np.any(v<=0): raise Invalid("invalid EOS data")
    mid=v.mean(); scale=np.ptp(v); x=(v-mid)/scale
    X=np.column_stack([x*x,x,np.ones(len(x))]); c,_,rank,_=np.linalg.lstsq(X,e-e.mean(),rcond=None)
    if rank!=3 or np.linalg.cond(X)>1e8:raise Invalid("ill-conditioned EOS fit")
    if np.argmin(e) in (np.argmin(v),np.argmax(v)):raise Invalid("sampled minimum not bracketed")
    if c[0]<=0: raise Invalid("nonconvex EOS")
    v0=mid-scale*c[1]/(2*c[0])
    if not v.min()<v0<v.max(): raise Invalid("unbracketed minimum")
    return {"V0_A3":float(v0),"B0_eV_A3":float(v0*2*c[0]/scale**2),"residual_eV":(e-e.mean()-X@c).tolist(),"condition":float(np.linalg.cond(X))}
def eos(s,potential,scales=(.85,.925,1.,1.075,1.15),relax_internal=False,fmax=.001,relax_steps=200):
    s.require_bulk(); volumes=[]; energies=[]
    if not 5<=len(scales)<=30 or len(set(scales))!=len(scales): raise Invalid("EOS scales")
    for scale in scales:
        if not .5<=scale<=2: raise Invalid("volume scale")
        d=Structure.model_validate({**s.model_dump(),"cell_A":(s.cell*scale**(1/3)).tolist()})
        if relax_internal:
            rr=relax(d,potential,fmax=fmax,steps=relax_steps)
            if rr["status"]!="OK":return {"status":"NONCONVERGED","diagnostic":"internal relaxation did not converge","volumes_A3":volumes,"energies_eV":energies}
            d=Structure.model_validate(rr["structure"])
        volumes.append(d.volume); energies.append(evaluate_potential(d,potential)["energy_eV"])
    out={"volumes_A3":volumes,"energies_eV":energies,"model_status":"MODEL_COMPUTED","potential":Potential.model_validate(potential).model_dump()}
    try: out.update(fit_eos(volumes,energies));out["status"]="OK"
    except Invalid as exc: out.update(status="NONCONVERGED",diagnostic=str(exc))
    return out
def simulate(s,potential,dt_fs=1.,steps=100,sample_stride=10,seed=1,temperature_K=20.,remove_com=True):
    n=len(s.sites)
    if type(steps)!=int or type(sample_stride)!=int or not 1<=steps<=20000 or not 1<=sample_stride<=steps or not 0<dt_fs<=5 or not 0<=temperature_K<=5000 or type(seed)!=int or not 0<=seed<2**64: raise Invalid("invalid NVE controls")
    if n>512 or n*(steps//sample_stride+2)>2_000_000: raise ResourceLimit("trajectory budget")
    dof=3*n-3*bool(remove_com)
    if dof<=0: raise Invalid("invalid degrees of freedom")
    a,p=setup(s,potential); m=a.get_masses()
    vel=np.random.default_rng(seed).normal(size=(n,3))*np.sqrt(units.kB*temperature_K/m[:,None])
    if remove_com: vel-=np.sum(m[:,None]*vel,axis=0)/m.sum()
    a.set_velocities(vel);dyn=VelocityVerlet(a,dt_fs*units.fs,logfile=None)
    initial=vel*units.fs
    samples=[]
    def record(k):
        U=float(a.get_potential_energy()); K=float(a.get_kinetic_energy())
        if not np.isfinite(U+K) or not np.all(np.isfinite(a.positions)): raise Invalid("nonfinite trajectory")
        frac=a.get_scaled_positions(wrap=False) if s.mode=="periodic" else None
        image=np.zeros_like(frac,dtype=np.int64) if frac is not None else None
        if frac is not None:
            if np.max(np.abs(frac))>1e8:raise Invalid("trajectory image index limit")
            for axis,periodic in enumerate(s.pbc):
                if periodic:image[:,axis]=np.floor(frac[:,axis]).astype(np.int64)
        samples.append({"step":k,"time_fs":k*dt_fs,"positions_A":a.positions.tolist(),"fractional_wrapped":(frac-image).tolist() if frac is not None else None,"fractional_unwrapped":frac.tolist() if frac is not None else None,"image":image.tolist() if image is not None else None,"velocity_A_fs":(a.get_velocities()*units.fs).tolist(),"U_eV":U,"K_eV":K,"E_eV":U+K,"T_K":2*K/(dof*units.kB)})
    record(0)
    for k in range(1,steps+1):
        try:
            dyn.run(1)
            if k%sample_stride==0 or k==steps: record(k)
        except (Invalid,OverflowError,FloatingPointError) as exc:
            return {"status":"NUMERIC_FAILURE","samples":samples,"seed":seed,"initial_velocity_A_fs":initial.tolist(),"last_valid_index":len(samples)-1,"diagnostic":str(exc),"model_status":"MODEL_COMPUTED","potential":p.model_dump()}
    e=np.array([r["E_eV"] for r in samples]); denom=max(abs(e[0]),abs(samples[0]["U_eV"])+samples[0]["K_eV"],n*p.epsilon_eV*1e-12)
    drift=float(np.max(np.abs(e-e[0]))/denom)
    slope=float(np.polyfit([r["time_fs"] for r in samples],e-e[0],1)[0])
    return {"status":"OK" if drift<=.01 else "NUMERIC_FAILURE","drift_limit":.01,"drift_slope_eV_fs":slope,"absolute_drift_eV_per_atom":float(np.max(np.abs(e-e[0]))/n),"samples":samples,"seed":seed,"initial_velocity_A_fs":initial.tolist(),"dof":dof,"drift":float(np.max(np.abs(e-e[0]))/denom),"drift_denominator_eV":denom,"potential":p.model_dump(),"model_status":"MODEL_COMPUTED","warning":"Finite generic LJ NVE trajectory; not a measured material"}
def msd(samples,remove_com=False,masses=None):
    x=np.asarray([r["positions_A"] for r in samples],dtype=float)
    if x.ndim!=3 or x.shape[2]!=3 or x.shape[0]==0 or not np.all(np.isfinite(x)):raise Invalid("invalid MSD trajectory")
    d=x-x[0]
    if remove_com:
        if masses is None:raise Invalid("mass-weighted COM removal requires masses")
        m=np.asarray(masses,dtype=float)
        if m.shape!=(x.shape[1],) or not np.all(np.isfinite(m)) or np.any(m<=0):raise Invalid("invalid MSD masses")
        d-=np.average(d,axis=1,weights=m)[:,None,:]
    return np.mean(np.sum(d*d,axis=2),axis=1).tolist()
def rdf(s,samples,rmax,bins=40,species_pair=None):
    s.require_bulk();n=len(s.sites)
    # Conservative bound from perpendicular cell heights guarantees unique images.
    height=1/np.linalg.norm(np.linalg.inv(s.cell),axis=0)
    if n<2 or not 0<rmax<min(height)/2 or type(bins)!=int or not 1<=bins<=1000 or not samples: raise Invalid("RDF domain")
    edges=np.linspace(0,rmax,bins+1); counts=np.zeros(bins,dtype=int); i,j=np.triu_indices(n,1)
    normal_pairs=n*(n-1);factor=2
    if species_pair is not None:
        z=np.array([t.Z for t in s.sites]);a,b=species_pair
        if a==b:
            mask=(z[i]==a)&(z[j]==a);normal_pairs=int(np.sum(z==a))*(int(np.sum(z==a))-1)
        else:
            mask=((z[i]==a)&(z[j]==b))|((z[i]==b)&(z[j]==a));normal_pairs=int(np.sum(z==a))*int(np.sum(z==b));factor=1
        i,j=i[mask],j[mask]
        if normal_pairs<=0:raise Invalid("RDF species pair absent")
    for r in samples:
        x=np.array(r["positions_A"]); _,dist=find_mic(x[j]-x[i],s.cell,pbc=True)
        counts+=factor*np.histogram(dist,bins=edges)[0]
    normal=len(samples)*normal_pairs/s.volume*4*np.pi/3*np.diff(edges**3)
    return {"edges_A":edges.tolist(),"directed_counts":counts.tolist(),"g":(counts/normal).tolist(),"normalization":normal.tolist(),"species_pair":species_pair,"pair_normalization":normal_pairs}
