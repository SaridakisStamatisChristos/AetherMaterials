import os,time,threading,subprocess,sys,json
import pytest
from aethermaterials.storage import Session,digest
from aethermaterials.service import Project,NamedExperiment,project_experiment,bounded_run,run
from aethermaterials.gallery import gallery
from aethermaterials.models import Invalid,ResourceLimit
from aethermaterials.contracts import RunManifest,schemas

def crash_worker(payload,id,out):
    os._exit(73)
def slow_worker(payload,id,out):
    time.sleep(30)
def test_worker_failure_is_terminal(tmp_path):
    e=gallery()["fcc-cell"];s=Session(tmp_path/"p")
    r=bounded_run(e,_worker_target=crash_worker)
    assert r["status"]=="NUMERIC_FAILURE" and "result" not in r
    s.publish(r);assert s.result(r["id"])["status"]=="NUMERIC_FAILURE"
    event=threading.Event();timer=threading.Timer(.6,event.set);timer.start()
    try:
        r=bounded_run(e,event,_worker_target=slow_worker)
        assert r["status"]=="CANCELLED"
    finally:timer.cancel()
    s.publish(r);assert len(s.list_runs())==2

def test_collection_and_cli_parity(tmp_path):
    a=gallery()["fcc-cell"];b=gallery()["isotropic-tension"]
    p=Project(project_id="collection",name="Lab",active_experiment="a",experiments=[NamedExperiment(id="a",experiment=a),NamedExperiment(id="b",experiment=b)])
    s=Session(tmp_path/"p");s.save_revision(None,p)
    assert project_experiment(s.current()["project"],"b").method=="mechanics"
    with pytest.raises(Invalid):project_experiment(s.current()["project"],"missing")
    f=tmp_path/"result.json"
    ret=subprocess.run([sys.executable,"-m","aethermaterials","run",str(s.path),"--experiment","a","--out",str(f)],check=True,capture_output=True,text=True,cwd=tmp_path)
    r=json.loads(f.read_text());direct=run(a)
    assert r["input_hash"]==direct["input_hash"] and digest(r["result"])==digest(direct["result"])
    assert RunManifest.model_validate(r).status=="OK"
    assert set(schemas())=={"structure-v1","experiment-v1","project-v1","run-v1","property-v1","exchange-v1"}

def test_memory_rejection_and_manifest():
    e=gallery()["nve-lj"].model_dump(mode="json");e["parameters"]["steps"]=20000;e["parameters"]["sample_stride"]=1;e["budget"]["max_memory_MiB"]=16
    with pytest.raises(ResourceLimit):bounded_run(e)
    with pytest.raises(ValueError):RunManifest(id="fake",status="OK")

def test_unsupported_method_and_orphan_guard(tmp_path):
    from aethermaterials.models import Unsupported,Conflict
    from aethermaterials.service import parse_experiment
    data=gallery()["fcc-cell"].model_dump(mode="json");data["method"]="future-dft"
    with pytest.raises(Unsupported):parse_experiment(data)
    s=Session(tmp_path/"p");p=s.path/"revision.lock";p.write_text(str(os.getpid()))
    with pytest.raises(Conflict):s.recover_lock()
    assert p.exists()
