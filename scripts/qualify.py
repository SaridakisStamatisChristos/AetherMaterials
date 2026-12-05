"""Run installed, hash-locked native-platform qualification and capture evidence."""
import os,sys,subprocess,tempfile,json,time
from pathlib import Path
from wheelhouse import prepare,install

def main():
    root=Path(__file__).resolve().parent.parent
    output=root/"qualification";output.mkdir(exist_ok=True)
    core=root/"wheelhouse-core";dev=root/"wheelhouse-test"
    prepare(core);prepare(dev,test=True)
    runtime=install(core,root/".qualification-core")
    test=install(dev,root/".qualification-test")
    env=dict(os.environ,PYTHONNOUSERSITE="1",OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1",MPLBACKEND="Agg",AETHER_EVIDENCE_DIR=str(output),AETHER_RELEASE_QUALIFICATION="1")
    def capture(python,args,name,cwd):
        with (output/name).open("w",encoding="utf-8") as f:
            p=subprocess.run([str(python),*map(str,args)],cwd=cwd,env=env,stdout=f,stderr=subprocess.STDOUT)
        print((output/name).read_text(encoding="utf-8",errors="replace"),flush=True)
        if p.returncode:raise SystemExit(p.returncode)
    with tempfile.TemporaryDirectory(prefix="Aether materials Ω ") as tmp:
        cwd=Path(tmp)
        capture(runtime,["-m","aethermaterials","doctor","--json"],"doctor.json",cwd)
        capture(runtime,[root/"scripts/offline_smoke.py"],"offline-smoke.json",cwd)
        capture(runtime,[root/"scripts/write_schemas.py",output/"schemas"],"schema-generation.log",cwd)
        capture(runtime,["-m","aethermaterials","new",cwd/"test project","--example","fcc-cell"],"cli-new.json",cwd)
        capture(runtime,["-m","aethermaterials","run",cwd/"test project","--out",cwd/"result.json"],"cli-run.json",cwd)
        capture(test,["-m","playwright","install","chromium"],"browser-install.log",cwd)
        capture(test,["-m","pytest","-q",root/"tests","--junitxml",output/"junit.xml"],"pytest.log",cwd)
        capture(test,[root/"benchmarks/run.py"],"benchmarks.json",cwd)
    import shutil
    for name,p in (("core",core),("test",dev)):
        for f in ("requirements.lock","sbom.cdx.json","platform.json","licenses.json"):shutil.copyfile(p/f,output/(name+"-"+f))
if __name__=="__main__":main()
