import itertools,math
import numpy as np
import pytest
from aethermaterials.models import Structure,Site,Invalid
from aethermaterials.crystals import crystal,neighbors,minimum_images,diffraction
from aethermaterials.atomistic import simulate,evaluate_potential,rdf,msd
from aethermaterials.elastic import isotropic,directional_shear,apply
from aethermaterials.cifio import parse_cif

def test_100_skew_cell_image_oracles():
    rng=np.random.default_rng(20261205)
    images=np.array(list(itertools.product(range(-5,6),repeat=3)))
    for _ in range(100):
        a=np.array([[3.,0,0],[rng.uniform(-2.8,2.8),rng.uniform(1,3),0],[rng.uniform(-1,1),rng.uniform(-1,1),3.]])
        s=Structure(mode="periodic",cell_A=a,sites=[Site(id="a",Z=14,coordinates=(0,0,0)),Site(id="b",Z=14,coordinates=rng.uniform(0,1,3))],pbc=(True,True,True))
        cutoff=1.3;expected={}
        for i,j in itertools.product(range(2),repeat=2):
            D=(s.coordinates[j]-s.coordinates[i]+images)@a
            for n,d in zip(images,D):
                if np.linalg.norm(d)<cutoff and not (i==j and np.all(n==0)):expected[(s.sites[i].id,s.sites[j].id,tuple(n))]=d
        actual={(r["i"],r["j"],tuple(r["image"])):r["displacement_A"] for r in neighbors(s,cutoff)}
        assert actual.keys()==expected.keys()
        for k in actual:np.testing.assert_allclose(actual[k],expected[k],atol=1e-10)
        _,_,r=minimum_images(s,s.cartesian[1]-s.cartesian[0])
        assert r==pytest.approx(min(np.linalg.norm((s.coordinates[1]+n)@a) for n in images),abs=1e-10)
        moved=Structure.model_validate({**s.model_dump(),"sites":[{**t.model_dump(),"coordinates":(np.array(t.coordinates)+[2,-1,3]).tolist()} for t in s.sites]})
        d1,d2=diffraction(s,1.5,50),diffraction(moved,1.5,50)
        np.testing.assert_allclose([r["I_raw"] for r in d1["reflections"]],[r["I_raw"] for r in d2["reflections"]],atol=1e-10)

def test_cutoff_and_tie():
    s=crystal("sc",4.)
    assert not neighbors(s,np.nextafter(4.,0))
    assert len(neighbors(s,np.nextafter(4.,np.inf)))==6
    ties,d,r=minimum_images(s,[2,0,0])
    assert ties==[(-1,0,0),(0,0,0)] and r==2
    assert d.tolist()==[-2,0,0]

def test_directional_shear_uniaxial():
    C=isotropic(200e9,.25)
    assert directional_shear(C,[1,0,0],[0,1,0])==pytest.approx(80e9)
    r=apply(C,stress_Pa=[1e8,0,0,0,0,0])
    assert r["strain_engineering"][1]==pytest.approx(-.25*r["strain_engineering"][0])
    with pytest.raises(Invalid):directional_shear(C,[1,0,0],[1,0,0])

def test_verlet_independent_si_step():
    s=Structure(mode="isolated",sites=[Site(id="a",Z=18,coordinates=(0,0,0)),Site(id="b",Z=18,coordinates=(2.6,0,0))])
    p={"epsilon_eV":.2,"sigma_A":2.,"cutoff_A":6.,"cutoff_mode":"energy_shifted"}
    r=simulate(s,p,dt_fs=.5,steps=1,sample_stride=1,seed=12,temperature_K=10)
    x=s.cartesian.copy();v=np.array(r["initial_velocity_A_fs"]);mass=np.array([t.mass for t in s.sites])[:,None]
    # Independent SI conversion (eV/A to A/fs² per atomic mass).
    k=1.602176634e-19/(1e-10*1.66053906660e-27)*1e-30/1e-10
    def force(x):
        d=x[1]-x[0];rr=np.linalg.norm(d);f=24*.2*((2/rr)**6-2*(2/rr)**12)/rr*d/rr
        return np.array([f,-f])
    vhalf=v+.25*k*force(x)/mass;y=x+.5*vhalf
    vnew=vhalf+.25*k*force(y)/mass
    np.testing.assert_allclose(r["samples"][1]["positions_A"],y,atol=2e-8,rtol=1e-8)
    np.testing.assert_allclose(r["samples"][1]["velocity_A_fs"],vnew,atol=2e-8,rtol=1e-8)

def test_species_rdf_and_mass_msd():
    s=Structure(mode="periodic",cell_A=((10,0,0),(0,10,0),(0,0,10)),pbc=(True,True,True),sites=[Site(id="a",Z=18,coordinates=(.1,0,0)),Site(id="b",Z=29,coordinates=(.2,0,0))])
    samples=[{"positions_A":[[1,0,0],[2,0,0]]},{"positions_A":[[2,0,0],[2,0,0]]}]
    q=rdf(s,samples,4,4,species_pair=(18,29));assert sum(q["directed_counts"])==2 and q["pair_normalization"]==1
    assert msd(samples,True,[1,3])==pytest.approx([0,.3125])

def test_malformed_cif_operation_rejected():
    from aethermaterials.gallery import CIF
    raw=CIF.replace("Cu1 Cu 0 0 0 0.5","Cu1 Cu 0 0 0 1")+"\nloop_\n_space_group_symop_operation_xyz\n'x,y,z'\n'x+1/3,y,z'\n"
    with pytest.raises(ValueError):parse_cif(raw.encode())
