import numpy as np
import pytest
from aethermaterials.scene import sample_index,project,geometry
from aethermaterials.service import run
from aethermaterials.gallery import gallery

def test_frame_map_and_projection():
    assert [sample_index(i,5,3) for i in range(5)]==[0,0,1,1,2]
    assert sample_index(149,150,11)==10
    p=np.array([[3.,2.,1.],[2.,-1.,4.]])
    q=project(p,37,29)
    np.testing.assert_allclose(np.linalg.norm(q[0]-q[1]),np.linalg.norm(p[0]-p[1]),rtol=1e-12)
    np.testing.assert_allclose(project([[1,2,3]],0,0),[[1,-3,2]],atol=1e-12)
    r=run(gallery()["miller-planes"])
    s=geometry(r)
    assert len(s["edges"])==12 and s["polygons"] and len(s["points"])==4

def test_deformation_and_trajectory():
    r=run(gallery()["isotropic-tension"])
    a,b=geometry(r,deform=0),geometry(r,deform=1)
    assert np.linalg.det(b["basis"])==pytest.approx(np.linalg.det(a["basis"])*np.linalg.det(r["result"]["data"]["F"]))
    r=run(gallery()["nve-lj"])
    p=geometry(r,sample=1)
    np.testing.assert_allclose([v["position"] for v in p["points"]],r["result"]["data"]["samples"][1]["positions_A"])
