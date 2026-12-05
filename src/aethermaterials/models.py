"""Canonical row-cell structure model; no backend serialization in public schema."""
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator, FiniteFloat
import numpy as np
from ase.data import atomic_masses

class Invalid(ValueError): pass
class Unsupported(ValueError): pass
class ResourceLimit(ValueError): pass
class Conflict(ValueError): pass

class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, allow_inf_nan=False)

Vec = tuple[FiniteFloat,FiniteFloat,FiniteFloat]
IVec = tuple[int,int,int]
Mat = tuple[Vec,Vec,Vec]

class Site(Strict):
    id: Annotated[str, Field(pattern=r"^[a-zA-Z0-9_.:-]{1,128}$")]
    Z: Annotated[int, Field(strict=True,ge=1,le=118)]
    coordinates: Vec
    occupancy: Annotated[FiniteFloat, Field(gt=0,le=1)] = 1.
    mass_u: Annotated[FiniteFloat, Field(gt=0)] | None = None
    disorder_group: str | None = None
    parent_id: str | None = None
    image: IVec = (0,0,0)

    @property
    def mass(self):
        return self.mass_u if self.mass_u is not None else float(atomic_masses[self.Z])

class Structure(Strict):
    schema_version: Literal["1.0"] = "1.0"
    mode: Literal["periodic","isolated"]
    cell_A: Mat | None = None
    pbc: tuple[bool,bool,bool] = (False,False,False)
    sites: Annotated[tuple[Site,...], Field(min_length=1,max_length=10000)]
    label: str = "structure"
    parent_hash: str | None = None
    provenance: str = "synthetic teaching structure"

    @model_validator(mode="after")
    def valid(self):
        if len({s.id for s in self.sites}) != len(self.sites):
            raise Invalid("duplicate site IDs")
        if self.mode == "periodic":
            if self.cell_A is None or not any(self.pbc):
                raise Invalid("periodic structure requires cell and periodic axis")
            a = self.cell
            if np.linalg.det(a)<=0 or np.linalg.cond(a)>1e8 or np.min(np.linalg.norm(a,axis=1))<1e-6 or np.max(np.abs(a))>1e6:
                raise Invalid("invalid cell geometry")
        elif self.cell_A is not None or any(self.pbc):
            raise Invalid("isolated coordinates are Cartesian, no authoritative cell")
        if np.max(np.abs(self.coordinates))>1e8:
            raise Invalid("coordinate bound")
        from scipy.spatial import cKDTree
        # exact coincident coordinates (periodic wrapped); near overlaps additionally
        # rejected by atomistic adapter's neighbor distances.
        x=self.coordinates.copy()
        if self.mode=="periodic":
            for i,b in enumerate(self.pbc):
                if b: x[:,i] %= 1
        if any(not np.isfinite(t.mass) or t.mass<=0 for t in self.sites):raise Invalid("invalid atomic mass")
        groups={};tree=cKDTree(x)
        if tree.count_neighbors(tree,1e-10)>2_000_000:raise ResourceLimit("coincident site pair bound")
        for i,j in tree.query_pairs(1e-10):
            a,b=self.sites[i],self.sites[j]
            if not a.disorder_group or a.disorder_group!=b.disorder_group:
                raise Invalid("coincident sites without occupational alternatives")
        group_origins={}
        for i,a in enumerate(self.sites):
            if a.disorder_group:
                origin=group_origins.setdefault(a.disorder_group,x[i])
                delta=x[i]-origin
                if self.mode=="periodic":
                    for j,p in enumerate(self.pbc):
                        if p:delta[j]-=round(delta[j])
                if np.linalg.norm(delta)>1e-8:raise Invalid("occupational alternatives must be coincident")
                groups[a.disorder_group]=groups.get(a.disorder_group,0)+a.occupancy
        if any(v>1+1e-8 for v in groups.values()):
            raise Invalid("occupational alternatives exceed unity")
        return self

    @property
    def coordinates(self):
        return np.asarray([s.coordinates for s in self.sites],dtype=float)
    @property
    def cell(self):
        if self.cell_A is None: raise Unsupported("no periodic cell")
        return np.asarray(self.cell_A,dtype=float)
    @property
    def cartesian(self):
        return self.coordinates @ self.cell if self.mode=="periodic" else self.coordinates
    @property
    def volume(self):
        return float(np.linalg.det(self.cell))
    @property
    def ordered(self):
        return all(s.occupancy==1 and s.disorder_group is None for s in self.sites)
    def require_ordered(self):
        if not self.ordered: raise Unsupported("occupational structures are inspection only")
    def require_bulk(self):
        if self.mode!="periodic" or not all(self.pbc): raise Unsupported("requires 3D periodicity")
    @property
    def density_kg_m3(self):
        self.require_bulk()
        return sum(s.mass*s.occupancy for s in self.sites)*1660.53906660/self.volume

class Budget(Strict):
    max_wall_s: Annotated[FiniteFloat,Field(gt=0,le=600)] = 90
    max_memory_MiB: Annotated[int,Field(strict=True,ge=16,le=512)] = 512

class PropertyRecord(Strict):
    quantity: str
    value: FiniteFloat | tuple[FiniteFloat,...] | None
    unit: str
    status: Literal["MEASURED_REPORTED","MODEL_COMPUTED","USER_ASSUMED","SYNTHETIC","UNKNOWN"]
    source: str
    frame: str
    convention: str
    orientation: Mat | None = None
    valid_domain: str
    temperature_K: Annotated[FiniteFloat,Field(ge=0)] | None = None
    pressure_Pa: FiniteFloat | None = None
    unknown_conditions_reason: str | None = None
    uncertainty: Annotated[FiniteFloat,Field(ge=0)] | None = None

    @model_validator(mode="after")
    def check(self):
        if not self.source or not self.frame or not self.valid_domain or not self.convention:
            raise Invalid("property provenance and convention required")
        if (self.temperature_K is None or self.pressure_Pa is None) and not self.unknown_conditions_reason:
            raise Invalid("missing conditions require reason")
        if (self.value is None)!=(self.status=="UNKNOWN"): raise Invalid("unknown value/status mismatch")
        if self.unit not in {"Pa","GPa","eV/A^3","J/m^3","kg/m^3","K","1"}: raise Invalid("unsupported unit")
        if self.orientation is not None:
            R=np.asarray(self.orientation)
            if not np.allclose(R.T@R,np.eye(3),atol=1e-10,rtol=0) or np.linalg.det(R)<=0:raise Invalid("property orientation must be a proper rotation")
        if isinstance(self.value,tuple):
            if self.convention not in {"engineering_voigt_xx_yy_zz_yz_xz_xy","cartesian_row_major","scalar_series"}:raise Invalid("explicit tensor convention required")
            if self.convention=="engineering_voigt_xx_yy_zz_yz_xz_xy" and len(self.value) not in (6,36):raise Invalid("Voigt tensor size")
            if self.convention=="cartesian_row_major" and len(self.value)!=9:raise Invalid("Cartesian tensor size")
        if self.status=="MEASURED_REPORTED" and self.source.lower().startswith(("generic lj","synthetic","model computed")):raise Invalid("modeled result cannot be labeled measured")
        return self
