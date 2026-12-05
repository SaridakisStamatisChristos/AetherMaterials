import json, math, zipfile
import numpy as np
import pytest
from aethermaterials.models import Structure,Site,PropertyRecord,Invalid,Conflict,ResourceLimit
from aethermaterials.crystals import crystal,neighbors,shells,measure,symmetry,diffraction
from aethermaterials.atomistic import simulate,evaluate_potential,relax,fit_eos
from aethermaterials.gallery import gallery
from aethermaterials.service import run
from aethermaterials.storage import Session,load_npz,digest
from aethermaterials.units import convert
from aethermaterials.properties import si,export_property,import_property
from aethermaterials.cifio import parse_cif
from aethermaterials.elastic import cubic,apply,rotate,tensor,voigt

def test_units_and_property(tmp_path):
    assert convert(1,"eV/A^3","GPa")==pytest.approx(160.2176634,rel=1e-10)
    assert convert(1,"A","m")==1e-10
    assert convert(1,"fs","s")==1e-15
    with pytest.raises(Invalid):convert(1,"A","Pa")
    p=PropertyRecord(quantity="stiffness",value=(1,2,3,4,5,6),unit="GPa",status="MODEL_COMPUTED",source="generic LJ",frame="crystal Cartesian",convention="engineering_voigt_xx_yy_zz_yz_xz_xy",valid_domain="small strain",unknown_conditions_reason="not specified")
    assert si(p).value==(1e9,2e9,3e9,4e9,5e9,6e9)
    f=tmp_path/"property.json";export_property(p,f);assert import_property(f)==si(p)
    with pytest.raises(ValueError):PropertyRecord.model_validate({**p.model_dump(),"status":"MEASURED_REPORTED"})

def test_archival_trajectory_recovery(tmp_path):
    s=Session(tmp_path/"p");e=gallery()["nve-lj"].model_dump(mode="json")
    h=s.save_revision(None,e);r=run(e);s.publish(r)
    assert digest(s.result(r["id"]))==digest(r)
    assert (s.path/"runs"/(r["id"]+".npz")).exists()
    with pytest.raises(Conflict):s.publish(r)
    e["parameters"]["seed"]=456
    h2=s.save_revision(h,e);assert h!=h2
    assert s.recover_revision(h,h2)==h
    archive=tmp_path/"p.zip";s.archive(archive)
    restored=Session.restore_archive(archive,tmp_path/"copy")
    assert restored.current()["hash"]==h
    assert digest(restored.result(r["id"]))==digest(r)

def test_fault_atomic_revision(tmp_path,monkeypatch):
    s=Session(tmp_path/"p");e=gallery()["fcc-cell"].model_dump(mode="json");h=s.save_revision(None,e)
    import aethermaterials.storage as storage
    original=storage.atomic
    def fail(path,data):
        if path.name=="project.json":raise OSError("injected full disk")
        return original(path,data)
    monkeypatch.setattr(storage,"atomic",fail)
    e["crystal"]["a_A"]=5
    with pytest.raises(OSError):s.save_revision(h,e)
    assert s.current()["hash"]==h

def test_npz_object_rejected(tmp_path):
    p=tmp_path/"object.npz";np.savez(p,a=np.array([{"unsafe":True}],dtype=object))
    with pytest.raises(ValueError):load_npz(p)

def test_symmetry_sweep_and_shell():
    s=crystal("fcc",4)
    assert shells(s,3)["s0"][0]["multiplicity"]==12
    assert measure(s,"s0","s1")["distance_A"]==pytest.approx(2*math.sqrt(2))
    r=run(gallery()["symmetry-tolerance"])
    sweep=r["result"]["data"]["sweep"]
    assert sweep[0]["number"]!=sweep[-1]["number"]
    assert sweep[-1]["number"]==225
    for ds in sweep:
        for m in ds["operation_site_mappings"]:assert sorted(m)==list(range(4))

def test_inversion_and_tokens():
    from aethermaterials.gallery import CIF
    raw=CIF.replace("4.0","4.0(2)").replace("'P 1'","'P -1'").replace("Cu1 Cu 0 0 0 0.5","Cu1 Cu 0 0 0 1\nCu2 Cu 0.1 0.2 0.3 1")
    s,d=parse_cif(raw.encode())
    assert len(s.sites)==3 and d["original_tokens"]["_cell_length_a"]=="4.0(2)"
    assert d["detected_symmetry"] is not None

def test_smooth_cutoff_and_constraints():
    def pair(r):return Structure(mode="isolated",sites=[Site(id="a",Z=18,coordinates=(0,0,0)),Site(id="b",Z=18,coordinates=(r,0,0))])
    p={"epsilon_eV":.2,"sigma_A":2.,"cutoff_A":6.,"switch_A":4.,"cutoff_mode":"smooth"}
    for r in [3.9,4.1,5.5,5.9]:
        h=1e-5;f=(evaluate_potential(pair(r+h),p)["energy_eV"]-evaluate_potential(pair(r-h),p)["energy_eV"])/(2*h)
        assert f==pytest.approx(evaluate_potential(pair(r),p)["forces_eV_A"][0][0],rel=1e-6,abs=1e-9)
    r=relax(pair(2.6),p,fixed=["a"],steps=500,fmax=1e-5)
    assert r["status"]=="OK"
    assert r["structure"]["sites"][0]["coordinates"]==[0,0,0]
    with pytest.raises(Invalid):evaluate_potential(pair(.01),p)

def test_rotation_energy():
    rng=np.random.default_rng(42);C=cubic(200e9,110e9,70e9)
    for _ in range(100):
        Q,_=np.linalg.qr(rng.normal(size=(3,3)))
        if np.linalg.det(Q)<0:Q[:,0]*=-1
        e=rng.normal(size=(3,3))*.001;e=(e+e.T)/2
        a=apply(C,strain=voigt(e,True))
        Cr=rotate(C,Q)
        K=np.diag([1,1,1,2**.5,2**.5,2**.5])
        np.testing.assert_allclose(np.linalg.eigvalsh(K@C@K),np.linalg.eigvalsh(K@Cr@K),rtol=1e-10)
        b=apply(Cr,strain=voigt(Q@e@Q.T,True))
        assert a["energy_J_m3"]==pytest.approx(b["energy_J_m3"],rel=1e-10)
        np.testing.assert_allclose(a["principal_Pa"],b["principal_Pa"],rtol=1e-9,atol=1e-5)
