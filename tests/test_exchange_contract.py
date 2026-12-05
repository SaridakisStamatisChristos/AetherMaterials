import copy
import pytest
from aethermaterials.gallery import gallery
from aethermaterials.service import run
from aethermaterials.storage import file_sha,digest
from aethermaterials.exchange import write_exchange,read_exchange,validate,adapter_capabilities
from aethermaterials.models import Invalid
from aethermaterials.render import export

def test_full_neutral_envelope(tmp_path):
    r=run(gallery()["fcc-cell"])
    p=export(r,tmp_path/"figure.png")
    packet=write_exchange(tmp_path/"structure.json","structure",r["result"]["structure"],run=r,artifacts=[{"path":p.name,"media_type":"image/png","sha256":file_sha(p),"bytes":p.stat().st_size,"units":{"length":"A"}}])
    assert packet["schema_version"]=="aether.exchange.v1" and packet["input_sha256"]==r["input_hash"]
    assert read_exchange(tmp_path/"structure.json",expected_units={"length":"A"},expected_frame="Cartesian row-cell A; fractional r=sA")==packet
    with pytest.raises(Invalid):validate(packet,tmp_path,expected_units={"length":"m"})
    with pytest.raises(Invalid):validate(packet,tmp_path,expected_frame="unrelated")
    forged=copy.deepcopy(packet);forged["artifacts"][0]["path"]="../figure.png"
    with pytest.raises(Invalid):validate(forged,tmp_path)
    p.write_bytes(b"corruption")
    with pytest.raises(Invalid):read_exchange(tmp_path/"structure.json")
    assert set(adapter_capabilities()["native"].values())=={"UNSUPPORTED"}

def test_experiment_evidence_identity(tmp_path):
    r=run(gallery()["fcc-cell"])
    for kind,payload in (("experiment",r["experiment"]),("evidence",r)):
        packet=write_exchange(tmp_path/(kind+".json"),kind,payload,run=r)
        assert read_exchange(tmp_path/(kind+".json"))["input_sha256"]==r["input_hash"]
        assert packet["provenance"]["run_sha256"]==digest(r)
    p=read_exchange(tmp_path/"evidence.json");p["input_sha256"]="0"*64
    with pytest.raises(Invalid):validate(p,tmp_path)
