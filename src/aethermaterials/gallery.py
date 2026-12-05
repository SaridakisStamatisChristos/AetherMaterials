"""Sixteen editable bounded example experiments, never measured properties."""
from .service import Experiment
from .models import Structure,Site
from .crystals import crystal
P={"epsilon_eV":.01,"sigma_A":2.5,"cutoff_A":6.25,"cutoff_mode":"smooth"}
PAIR=Structure(mode="isolated",sites=[Site(id="a",Z=18,coordinates=(0,0,0)),Site(id="b",Z=18,coordinates=(3.5,0,0))],label="generic LJ pair")
CIF="""data_teaching
_cell_length_a 4.0
_cell_length_b 4.0
_cell_length_c 4.0
_cell_angle_alpha 90
_cell_angle_beta 90
_cell_angle_gamma 90
_space_group_name_H-M_alt 'P 1'
loop_
_atom_site_label
_atom_site_type_symbol
_atom_site_fract_x
_atom_site_fract_y
_atom_site_fract_z
_atom_site_occupancy
Cu1 Cu 0 0 0 0.5
"""
def gallery():
    def c(kind="fcc",a=4.,repeat=(1,1,1)): return {"kind":kind,"a_A":a,"species":18,"repeat":repeat}
    f=c()
    skew=Structure(mode="periodic",cell_A=((4,0,0),(3.8,1,0),(0,0,4)),pbc=(True,True,True),sites=[Site(id="a",Z=14,coordinates=(0,0,0)),Site(id="b",Z=14,coordinates=(.49,.49,.1))],label="skew teaching cell")
    cases={
      "fcc-cell":("geometry",f,{"cutoff_A":3.}),
      "bcc-cell":("geometry",c("bcc"),{"cutoff_A":3.6}),
      "diamond":("diffraction",c("diamond"),{}),
      "rocksalt":("diffraction",c("rocksalt"),{}),
      "hcp":("geometry",c("hcp"),{"cutoff_A":4.1}),
      "skew-neighbor":("geometry",skew,{"cutoff_A":2.}),
      "cif-occupancy":("cif",None,{"text":CIF}),
      "miller-planes":("geometry",f,{"hkl":[1,1,1]}),
      "symmetry-tolerance":("symmetry",Structure.model_validate({**crystal("fcc",4.,18).model_dump(),"sites":[{**t.model_dump(),"coordinates":(0.0004,0,0) if i==0 else t.coordinates} for i,t in enumerate(crystal("fcc",4.,18).sites)]}),{"tolerances_A":[1e-5,.001,.01]}),
      "isotropic-tension":("mechanics",f,{}),
      "cubic-anisotropy":("mechanics",f,{"model":"cubic","C44":75e9}),
      "lj-pair":("potential",PAIR,{"potential":P}),
      "relax-pair":("relax",PAIR,{"potential":P,"fmax":.00001}),
      "eos-lab":("eos",c("fcc",3.9),{"potential":P}),
      "nve-lj":("nve",c("fcc",3.9,(2,2,2)),{"potential":P,"steps":100,"seed":123}),
      "rdf-msd":("rdf-msd",c("fcc",3.9,(2,2,2)),{"potential":P,"steps":50,"sample_stride":5,"rmax":3.})
    }
    out={}
    for name,(method,source,params) in cases.items():
        out[name]=Experiment(name=name,method=method,structure=source if isinstance(source,Structure) else None,crystal=source if isinstance(source,dict) else None,parameters=params)
    return out
