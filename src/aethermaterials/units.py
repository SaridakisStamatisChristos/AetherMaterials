"""Explicit canonical physical constants and scalar/tensor unit conversion."""
import numpy as np
from ase.units import fs as ASE_FS
from .models import Invalid
EV_J=1.602176634e-19
ANGSTROM_M=1e-10
ATOMIC_MASS_KG=1.66053906660e-27
BOLTZMANN_J_K=1.380649e-23
CONSTANTS={"eV_J":EV_J,"angstrom_m":ANGSTROM_M,"atomic_mass_kg_CODATA2018":ATOMIC_MASS_KG,"kB_J_K":BOLTZMANN_J_K,"ASE_time_units_per_fs":ASE_FS}
UNITS={"Pa":("stress",1.),"GPa":("stress",1e9),"J/m^3":("stress",1.),"eV/A^3":("stress",EV_J/ANGSTROM_M**3),"A":("length",ANGSTROM_M),"m":("length",1.),"eV":("energy",EV_J),"J":("energy",1.),"fs":("time",1e-15),"s":("time",1.),"u":("mass",ATOMIC_MASS_KG),"kg":("mass",1.),"K":("temperature",1.),"1":("dimensionless",1.),"kg/m^3":("density",1.)}
def convert(value,source,target):
    if source not in UNITS or target not in UNITS or UNITS[source][0]!=UNITS[target][0]:raise Invalid("incompatible units")
    a=np.asarray(value,dtype=float)*UNITS[source][1]/UNITS[target][1]
    if not np.all(np.isfinite(a)):raise Invalid("nonfinite converted value")
    return float(a) if a.ndim==0 else a.tolist()
