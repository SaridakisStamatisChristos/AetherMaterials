"""Concrete missing acceptance witnesses from the master handoff."""
import csv,json,threading,zipfile
import numpy as np
import pytest
from aethermaterials.models import Invalid,Structure,Site,PropertyRecord
from aethermaterials.storage import Session,digest,load_npz,archive_members
from aethermaterials.gallery import gallery
from aethermaterials.service import run
from aethermaterials.crystals import crystal,supercell,plane,diffraction
from aethermaterials.elastic import isotropic,apply,directional,aggregates,tensor
from aethermaterials.atomistic import simulate,fit_eos,relax,evaluate_potential
from aethermaterials.render import export
from aethermaterials.scene import sample_index

def test_structure_rejections():
    s=crystal("fcc",4).model_dump(mode="json")
    for patch in ({"cell_A":[[-4,0,0],[0,4,0],[0,0,4]]},{"cell_A":[[4,0,0],[4,0,0],[0,0,4]]},{"schema_version":"2.0"},{"sites":[s["sites"][0],s["sites"][0]]},{"sites":[{**s["sites"][0],"occupancy":1.2}]},{"sites":[{**s["sites"][0],"coordinates":[float("nan"),0,0]}]}):
        with pytest.raises(ValueError):Structure.model_validate({**s,**patch})

def test_builders_all_counts():
    for kind,n in (("sc",1),("bcc",2),("fcc",4),("diamond",8),("rocksalt",8),("hcp",2)):
        s=crystal(kind,4);t=supercell(s,[2,3,4])
        assert len(s.sites)==n and len(t.sites)==24*n
        assert t.volume==pytest.approx(24*s.volume) and t.density_kg_m3==pytest.approx(s.density_kg_m3)
    for k,n in (("diamond",2),("rocksalt",2)):
        assert len(crystal(k,4,primitive=True).sites)==n
    s=crystal("fcc",4)
    assert plane(s,(1,0,0))["d_A"]==pytest.approx(4)
    d=diffraction(s,1.54,60)
    assert all(any(r["hkl"]) and r["two_theta_deg"]<=60+1e-10 for r in d["reflections"])
    with pytest.raises(Invalid):diffraction(s,0)

def test_full_3d_elastic_oracle():
    rng=np.random.default_rng(42);C=isotropic(200e9,.25)
    for _ in range(100):
        n=rng.normal(size=3);n/=np.linalg.norm(n)
        assert directional(C,n)==pytest.approx(200e9,rel=1e-10)
        e=rng.normal(size=(3,3))*.001;e=(e+e.T)/2
        sig=80e9*np.trace(e)*np.eye(3)+160e9*e
        from aethermaterials.elastic import voigt
        out=apply(C,strain=voigt(e,True))
        assert out["energy_J_m3"]==pytest.approx(.5*np.sum(sig*e),rel=1e-10)
    r=aggregates(200e9,100e9,50e9)
    assert r["Zener"]==1 and r["G_R_Pa"]<=r["G_H_Pa"]<=r["G_V_Pa"]
    with pytest.raises(Invalid):directional(C,[2,0,0])
    with pytest.raises(Invalid):apply(C,strain=[.1,0,0,0,0,0])

def test_model_negative_and_refinement():
    def pair(r):return Structure(mode="isolated",sites=[Site(id="a",Z=18,coordinates=(0,0,0)),Site(id="b",Z=18,coordinates=(r,0,0))])
    p={"epsilon_eV":.2,"sigma_A":2.,"cutoff_A":6.,"cutoff_mode":"energy_shifted"}
    exact=evaluate_potential(pair(2.6),p)["forces_eV_A"][0][0]
    errs=[]
    for h in (.02,.01,.005):
        fd=(evaluate_potential(pair(2.6+h),p)["energy_eV"]-evaluate_potential(pair(2.6-h),p)["energy_eV"])/(2*h)
        errs.append(abs(fd-exact))
    assert errs[2]<errs[1]<errs[0]
    with pytest.raises(Invalid):relax(pair(3),p,steps=0)
    with pytest.raises(Invalid):simulate(pair(3),p,dt_fs=100)
    with pytest.raises(Invalid):simulate(pair(.01),p)
    with pytest.raises(Invalid):fit_eos([1,2,3,4,5],[1,2,3,4,5])
    with pytest.raises(Invalid):fit_eos([1,2,2,4,5],[1,2,3,4,5])

def test_queue_cancel_and_retry(tmp_path,monkeypatch):
    from aethermaterials import service
    started=threading.Event();release=threading.Event()
    real=service.bounded_run
    def held(exp,cancel,rid):
        started.set()
        if not release.wait(5):raise RuntimeError("test synchronization failed")
        return real(exp,cancel,rid)
    monkeypatch.setattr(service,"bounded_run",held)
    s=Session(tmp_path/"p")
    try:
        e=gallery()["fcc-cell"];h=s.save_revision(None,e)
        a=s.submit();assert started.wait(5)
        b=s.submit();s.cancel(b)
        assert s.wait(b)["status"]=="CANCELLED"
        assert s.result(b)["input_hash"]==h
        revised=e.model_dump(mode="json");revised["crystal"]["a_A"]=5
        s.save_revision(h,revised)
        release.set()
        result=s.wait(a,timeout=30)
        assert result["status"]=="OK" and result["result"]["metadata"]["volume_A3"]==pytest.approx(64)
        c=s.submit();assert c not in {a,b};assert s.wait(c,timeout=30)["result"]["metadata"]["volume_A3"]==pytest.approx(125)
    finally:release.set();s.close()

def test_export_fault_and_csv(tmp_path,monkeypatch):
    from aethermaterials import render
    r=run(gallery()["diamond"])
    p=export(r,tmp_path/"data.csv")
    with p.open(newline="") as f:rows=list(csv.DictReader(f))
    np.testing.assert_allclose([float(x["I_raw"]) for x in rows],[x["I_raw"] for x in r["result"]["data"]["reflections"]])
    original=render.atomic
    def fail(path,data):
        if str(path).endswith(".manifest.json"):raise OSError("injected full disk")
        return original(path,data)
    monkeypatch.setattr(render,"atomic",fail)
    with pytest.raises(OSError):export(r,p)
    assert not p.with_suffix(".csv.manifest.json").exists()
    assert [sample_index(k,150,11) for k in range(150)]==[min(range(11),key=lambda j:(abs(j*149-k*10),j)) for k in range(150)]

def test_archive_and_npz_adversaries(tmp_path):
    z=tmp_path/"duplicate.zip"
    with zipfile.ZipFile(z,"w") as f:
        f.writestr("a","x")
        with pytest.warns(UserWarning):f.writestr("a","y")
    with pytest.raises(Invalid):archive_members(z)
    p=tmp_path/"nan.npz";np.savez(p,a=np.array([float("nan")]))
    with pytest.raises(Invalid):load_npz(p)
