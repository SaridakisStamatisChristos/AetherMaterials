"""Oracles use independent formulas, not duplicate calls to production adapters."""
import math,itertools
import numpy as np
import pytest
from hypothesis import given,settings,strategies as st
from aethermaterials.models import Invalid,Unsupported,Structure,Site
from aethermaterials.crystals import crystal,supercell,reciprocal,neighbors,plane,diffraction,symmetry
from aethermaterials.elastic import isotropic,cubic,apply,directional,aggregates,rotate,tensor
from aethermaterials.atomistic import evaluate_potential,fit_eos,relax,simulate,rdf,msd
from aethermaterials.cifio import parse_cif,export_cif

def pair(distance):
    return Structure(mode="isolated",sites=[Site(id="a",Z=18,coordinates=(0,0,0)),Site(id="b",Z=18,coordinates=(distance,0,0))])
P={"epsilon_eV":.2,"sigma_A":2.,"cutoff_A":6.,"cutoff_mode":"energy_shifted"}

@pytest.mark.parametrize("kind,count,nearest,multiplicity",[("sc",1,1,6),("bcc",2,3**.5/2,8),("fcc",4,2**-.5,12),("diamond",8,3**.5/4,4)])
def test_shell(kind,count,nearest,multiplicity):
    s=crystal(kind,4.,14)
    assert len(s.sites)==count
    rows=neighbors(s,4*nearest*1.01)
    assert len(rows)==count*multiplicity
    assert all(r["distance_A"]==pytest.approx(4*nearest,rel=1e-10) for r in rows)
    tuples={(r["i"],r["j"],tuple(r["image"])) for r in rows}
    assert all((j,i,tuple(-v for v in n)) in tuples for i,j,n in tuples)

@given(st.floats(1,10,allow_nan=False,allow_infinity=False),st.floats(-.8,.8,allow_nan=False,allow_infinity=False),st.floats(.5,2,allow_nan=False,allow_infinity=False))
@settings(max_examples=100,deadline=None)
def test_reciprocal_and_roundtrip(a,shear,b):
    s=Structure(mode="periodic",cell_A=((a,0,0),(shear,a*b,0),(.1,.2,3)),pbc=(True,True,True),sites=[Site(id="a",Z=14,coordinates=(.37,.29,.88))])
    np.testing.assert_allclose(s.cell@reciprocal(s).T,2*np.pi*np.eye(3),atol=1e-10,rtol=1e-10)
    np.testing.assert_allclose(np.linalg.solve(s.cell.T,s.cartesian.T).T,s.coordinates,atol=1e-10,rtol=1e-10)

def test_supercell():
    s=crystal("fcc",4.,29);t=supercell(s,(2,3,4))
    assert len(t.sites)==96
    assert t.volume==pytest.approx(24*s.volume)
    assert t.density_kg_m3==pytest.approx(s.density_kg_m3)
    assert len({(x.parent_id,x.image) for x in t.sites})==96
    assert crystal("fcc",4,primitive=True).volume==pytest.approx(16)
    assert crystal("bcc",4,primitive=True).volume==pytest.approx(32)

def test_skew_independent_images():
    s=Structure(mode="periodic",cell_A=((4,0,0),(3.8,1,0),(0,0,4)),pbc=(True,True,True),sites=[Site(id="a",Z=14,coordinates=(0,0,0)),Site(id="b",Z=14,coordinates=(.49,.49,.1))])
    cutoff=1.5;expected={}
    for i,j in itertools.product(range(2),repeat=2):
        for image in itertools.product(range(-5,6),repeat=3):
            if i==j and image==(0,0,0):continue
            d=(s.coordinates[j]-s.coordinates[i]+image)@s.cell
            if np.linalg.norm(d)<cutoff:expected[(s.sites[i].id,s.sites[j].id,image)]=d
    actual={(r["i"],r["j"],tuple(r["image"])):r["displacement_A"] for r in neighbors(s,cutoff)}
    assert actual.keys()==expected.keys()
    for k in actual:np.testing.assert_allclose(actual[k],expected[k],atol=1e-12)
    assert min(np.linalg.norm(d) for (i,j,n),d in expected.items() if i!=j)<np.linalg.norm(s.cartesian[1]-s.cartesian[0])

@pytest.mark.parametrize("kind,absent,allowed",[("bcc",(1,0,0),(1,1,0)),("fcc",(1,1,0),(1,1,1)),("diamond",(2,2,2),(2,2,0))])
def test_extinction(kind,absent,allowed):
    s=crystal(kind,4,14);d=diffraction(s,1.,120)
    raw={tuple(r["hkl"]):r["I_raw"] for r in d["reflections"]}
    assert raw[absent]<1e-20 and raw[allowed]>1
    assert sum(p["I_raw"] for p in d["peaks"])==pytest.approx(sum(raw.values()))
    assert plane(s,(1,1,1))["d_A"]==pytest.approx(4/3**.5)
    for p in plane(s,(1,1,1))["polygons"]:
        np.testing.assert_allclose(np.asarray(p["vertices_A"])@np.ones(3)/4,p["m"],atol=1e-12)

@pytest.mark.parametrize("kind,num",[("fcc",225),("bcc",229),("diamond",227)])
def test_symmetry_bijection(kind,num):
    s=crystal(kind,4,14);d=symmetry(s)
    assert d["number"]==num
    for R,t in zip(d["rotations"],d["translations"]):
        transformed=s.coordinates@np.array(R).T+t
        mapping=[]
        for p in transformed:
            delta=p-s.coordinates;delta-=np.round(delta)
            distances=np.linalg.norm(delta@s.cell,axis=1)
            assert min(distances)<1e-5
            mapping.append(int(np.argmin(distances)))
        assert len(set(mapping))==len(s.sites)

def test_cif_roundtrip_and_occupancy():
    s=crystal("fcc",4,29)
    t,meta=parse_cif(export_cif(s).encode())
    assert len(t.sites)==4
    np.testing.assert_allclose(t.cartesian,s.cartesian,atol=1e-8)
    raw=export_cif(s).replace(" 1\n"," 0.5\n").encode()
    o,_=parse_cif(raw)
    assert not o.ordered
    with pytest.raises(Unsupported):symmetry(o)

@given(st.floats(1e8,2e11,allow_nan=False,allow_infinity=False),st.floats(-.7,.45,allow_nan=False,allow_infinity=False),st.floats(0,6.28,allow_nan=False,allow_infinity=False))
@settings(max_examples=100,deadline=None)
def test_elastic_independent(E,nu,angle):
    C=isotropic(E,nu);mu=E/(2*(1+nu));lam=E*nu/((1+nu)*(1-2*nu))
    eps=np.array([[.001,.002,.0003],[.002,-.001,0],[.0003,0,.002]])
    sigma=lam*np.trace(eps)*np.eye(3)+2*mu*eps
    d=apply(C,strain=[.001,-.001,.002,0,.0006,.004])
    np.testing.assert_allclose(tensor(d["stress_Pa"]),sigma,atol=1e-6,rtol=1e-10)
    assert d["energy_J_m3"]==pytest.approx(.5*np.sum(sigma*eps),rel=1e-10)
    assert directional(C,[math.cos(angle),math.sin(angle),0])==pytest.approx(E,rel=1e-10)

def test_elastic_aggregates_and_load():
    C=cubic(200e9,100e9,50e9)
    assert aggregates(200e9,100e9,50e9)["E_H_Pa"]==pytest.approx(133.333333333e9)
    assert directional(C,[1,0,0])==pytest.approx(133.333333333e9)
    C=isotropic(200e9,.25)
    r=apply(C,strain=[.001,0,0,0,0,0]);assert r["stress_Pa"][:2]==pytest.approx([.24e9,.08e9])
    r=apply(C,strain=[0,0,0,0,0,.01]);assert r["von_mises_Pa"]==pytest.approx(3**.5*.8e9)
    r=apply(C,stress_Pa=[1e8,1e8,1e8,0,0,0]);assert r["von_mises_Pa"]<1e-6
    R=np.array([[0,-1,0],[1,0,0],[0,0,1]])
    np.testing.assert_allclose(rotate(C,R),C,atol=1e-5)
    with pytest.raises(Invalid):cubic(1,2,1)
    with pytest.raises(Invalid):isotropic(1,.5)

def analytic_lj(r):
    e,s,rc=P["epsilon_eV"],P["sigma_A"],P["cutoff_A"]
    u=lambda x:4*e*((s/x)**12-(s/x)**6)
    return u(r)-u(rc),24*e*((s/r)**6-2*(s/r)**12)/r

@pytest.mark.parametrize("r",[2.1,2*2**(1/6),2.8,4.0])
def test_lj_pair_independent(r):
    expected,force=analytic_lj(r);d=evaluate_potential(pair(r),P)
    assert d["energy_eV"]==pytest.approx(expected,abs=1e-12)
    assert d["forces_eV_A"][0][0]==pytest.approx(force,abs=1e-10)
    np.testing.assert_allclose(np.sum(d["forces_eV_A"],axis=0),0,atol=1e-12)
    h=1e-5
    fd=(evaluate_potential(pair(r+h),P)["energy_eV"]-evaluate_potential(pair(r-h),P)["energy_eV"])/(2*h)
    assert fd==pytest.approx(force,rel=1e-7,abs=1e-8)
    assert d["stress_eV_A3"] is None

def test_periodic_stress_derivative():
    s=crystal("sc",2.5,18)
    d=evaluate_potential(s,P)
    h=1e-5
    def E(e):
        t=Structure.model_validate({**s.model_dump(),"cell_A":(s.cell@np.diag([1+e,1,1])).tolist()})
        return evaluate_potential(t,P)["energy_eV"]
    assert d["stress_eV_A3"][0]==pytest.approx((E(h)-E(-h))/(2*h*s.volume),rel=1e-5)

def test_eos_and_relax():
    v=np.linspace(8,12,9);e=-5+.1*(v-10)**2
    for offset in (0,100):
        r=fit_eos(v,e+offset)
        assert r["V0_A3"]==pytest.approx(10)
        assert r["B0_eV_A3"]==pytest.approx(2)
    with pytest.raises(Invalid):fit_eos(v,-e)
    r=relax(pair(2.6),P,fmax=1e-5,steps=400)
    assert r["status"]=="OK"
    s=Structure.model_validate(r["structure"])
    assert np.linalg.norm(s.cartesian[1]-s.cartesian[0])==pytest.approx(2*2**(1/6),rel=1e-4)

def test_nve_replay_momentum_and_refinement():
    p={**P,"cutoff_mode":"smooth"}
    s=pair(2.4)
    a=simulate(s,p,dt_fs=2,steps=200,sample_stride=1,temperature_K=10,seed=12)
    b=simulate(s,p,dt_fs=1,steps=400,sample_stride=1,temperature_K=10,seed=12)
    c=simulate(s,p,dt_fs=2,steps=200,sample_stride=1,temperature_K=10,seed=12)
    assert a["drift"]<1e-3 and b["drift"]<a["drift"]
    np.testing.assert_allclose([r["positions_A"] for r in a["samples"]],[r["positions_A"] for r in c["samples"]],atol=1e-12)
    for r in a["samples"]:np.testing.assert_allclose(np.sum(np.asarray(r["velocity_A_fs"])*np.array([t.mass for t in s.sites])[:,None],axis=0),0,atol=1e-9)

def test_rdf_msd_independent():
    s=Structure(mode="periodic",cell_A=((10,0,0),(0,10,0),(0,0,10)),pbc=(True,True,True),sites=[Site(id="a",Z=18,coordinates=(.9,0,0)),Site(id="b",Z=18,coordinates=(.1,0,0))])
    samples=[{"positions_A":[[9,0,0],[1,0,0]]},{"positions_A":[[11,0,0],[1,0,0]]}]
    assert msd(samples)==pytest.approx([0,2])
    r=rdf(s,samples,4,4)
    assert sum(r["directed_counts"])==4
    assert r["directed_counts"][0]==2
