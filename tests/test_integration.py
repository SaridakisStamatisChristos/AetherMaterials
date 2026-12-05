import json,zipfile,threading,subprocess,sys
import numpy as np
import pytest
from fastapi.testclient import TestClient
from aethermaterials.gallery import gallery
from aethermaterials.service import run,bounded_run
from aethermaterials.storage import Session,decode,archive_members,digest
from aethermaterials.models import Invalid,Conflict
from aethermaterials.render import export
from aethermaterials.exchange import write_exchange,read_exchange
from aethermaterials.web import create_app

@pytest.mark.parametrize("name",list(gallery()))
def test_gallery(name):
    result=run(gallery()[name])
    assert result["status"]=="OK" or (name=="eos-lab" and result["status"]=="NONCONVERGED")
    assert result["result"]["metadata"]["site_count"]>0
    assert result["input_hash"]==digest(result["experiment"])

def test_revision_artifacts(tmp_path):
    s=Session(tmp_path/"project");e=gallery()["fcc-cell"].model_dump(mode="json")
    h=s.save_revision(None,e);r=run(e);s.publish(r)
    e["crystal"]["a_A"]=5
    h2=s.save_revision(h,e);assert h!=h2
    with pytest.raises(Conflict):s.save_revision(h,e)
    assert s.result(r["id"])["result"]["metadata"]["volume_A3"]==pytest.approx(64)
    assert run(s.current()["project"])["result"]["metadata"]["volume_A3"]==pytest.approx(125)
    for fmt in ("png","svg","csv","json","npz"):
        p=export(r,tmp_path/("figure."+fmt))
        assert p.stat().st_size>0
    with np.load(tmp_path/"figure.npz",allow_pickle=False) as data:assert data["positions_A"].shape==(4,3)
    from PIL import Image
    assert Image.open(tmp_path/"figure.png").size==(1920,1080)
    p=tmp_path/"exchange.json";write_exchange(p,"structure",r["result"]["structure"]);assert read_exchange(p)["payload"]==r["result"]["structure"]

def test_adversarial(tmp_path):
    for raw in (b'{"x":1,"x":2}',b'{"x":NaN}',b'{"x":1e999}'):
        with pytest.raises(ValueError):decode(raw)
    e=gallery()["fcc-cell"].model_dump(mode="json");e["parameters"]["unexpected"]=1
    with pytest.raises(ValueError):run(e)
    e=gallery()["fcc-cell"].model_dump(mode="json");e["crystal"]["repeat"]=[1000000,1000000,1000000]
    with pytest.raises(ValueError):run(e)
    z=tmp_path/"unsafe.zip"
    with zipfile.ZipFile(z,"w") as f:f.writestr("../escape","bad")
    with pytest.raises(Invalid):archive_members(z)

def test_worker_cancel_and_success():
    event=threading.Event();event.set()
    assert bounded_run(gallery()["fcc-cell"],event)["status"]=="CANCELLED"
    assert bounded_run(gallery()["fcc-cell"])["status"]=="OK"

def test_web_revisions(tmp_path):
    with TestClient(create_app(tmp_path)) as c:
        home=c.get("/");assert home.status_code==200
        import re
        token=re.search(r'name="aether-token" content="([^"]+)"',home.text).group(1)
        headers={"x-aether-token":token}
        e=c.get("/api/v1/examples").json()["fcc-cell"]
        assert c.post("/api/v1/projects",json=e).status_code==403
        p=c.post("/api/v1/projects",json=e,headers=headers).json();id=p["id"]
        e["crystal"]["a_A"]=5
        assert c.put("/api/v1/projects/"+id,json={"expected_revision":p["hash"],"project":e},headers=headers).status_code==200
        assert c.put("/api/v1/projects/"+id,json={"expected_revision":p["hash"],"project":e},headers=headers).status_code==409
        assert c.get("/api/v1/projects/"+id).json()["project"]["crystal"]["a_A"]==5
