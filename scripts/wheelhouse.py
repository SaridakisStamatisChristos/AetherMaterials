"""Native platform wheelhouse and reproducible hash lock generation.

Preparation may use the network. Installation consumes an existing wheelhouse,
verifies its hashes and never consults an index. No third-party wheel is copied
into the source repository.
"""
import argparse,hashlib,json,os,platform,subprocess,sys,venv,zipfile
from pathlib import Path
from email.parser import BytesParser

def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    return h.hexdigest()
def metadata(wheel):
    with zipfile.ZipFile(wheel) as z:
        matches=[n for n in z.namelist() if n.endswith(".dist-info/METADATA")]
        if len(matches)!=1:raise RuntimeError("invalid wheel metadata "+wheel.name)
        m=BytesParser().parsebytes(z.read(matches[0]))
        license_files=[n for n in z.namelist() if ".dist-info/licenses/" in n or n.lower().endswith(("/license","/license.txt","/copying","/copying.txt"))]
        return {"name":m["Name"],"version":m["Version"],"license_expression":m["License-Expression"],"license":m["License"],"classifiers":m.get_all("Classifier",[]),"project_urls":m.get_all("Project-URL",[]),"license_files":license_files}
def lock(directory):
    directory=Path(directory)
    wheels=sorted(directory.glob("*.whl"));seen=set();rows=[];components=[]
    for p in wheels:
        m=metadata(p);key=m["name"].lower().replace("_","-")
        if key in seen:raise RuntimeError("multiple wheels for "+key)
        seen.add(key);h=sha(p);rows.append(f"{m['name']}=={m['version']} --hash=sha256:{h}")
        components.append({"type":"library","name":m["name"],"version":m["version"],"hashes":[{"alg":"SHA-256","content":h}],"properties":[{"name":"aether:wheel","value":p.name},{"name":"aether:license-metadata","value":json.dumps(m,ensure_ascii=False)}]})
    if not wheels:raise RuntimeError("empty wheelhouse")
    (directory/"requirements.lock").write_text("\n".join(sorted(rows))+"\n",encoding="utf-8")
    (directory/"licenses.json").write_text(json.dumps([metadata(p) for p in wheels],indent=2,ensure_ascii=False),encoding="utf-8")
    (directory/"sbom.cdx.json").write_text(json.dumps({"bomFormat":"CycloneDX","specVersion":"1.5","version":1,"components":components},indent=2),encoding="utf-8")
    (directory/"platform.json").write_text(json.dumps({"python":platform.python_version(),"machine":platform.machine(),"system":platform.system(),"platform":platform.platform(),"wheels":{p.name:sha(p) for p in wheels}},indent=2),encoding="utf-8")
def prepare(directory,test=False):
    root=Path(__file__).resolve().parent.parent;directory=Path(directory).resolve()
    directory.mkdir(parents=True,exist_ok=True)
    if list(directory.glob("*.whl")):raise RuntimeError("wheelhouse must be empty")
    dist=root/"dist";dist.mkdir(exist_ok=True)
    wheels=list(dist.glob("aethermaterials-*.whl"))
    if not wheels:
        subprocess.run([sys.executable,"-m","build","--wheel","--sdist","--outdir",str(dist)],cwd=root,check=True)
        wheels=list(dist.glob("aethermaterials-*.whl"))
    if len(wheels)!=1:raise RuntimeError("dist must contain exactly one AetherMaterials wheel")
    requirement=str(wheels[0])+("[test]" if test else "")
    cmd=[sys.executable,"-m","pip","download","--only-binary=:all:","--dest",str(directory),requirement]
    subprocess.run(cmd,check=True)
    lock(directory)
def install(directory,venv_path):
    directory=Path(directory).resolve();venv_path=Path(venv_path).resolve()
    info=json.loads((directory/"platform.json").read_text(encoding="utf-8"))
    if (info["system"],info["machine"].lower(),info["python"].split(".")[:2])!=(platform.system(),platform.machine().lower(),platform.python_version().split(".")[:2]):raise RuntimeError("wrong OS/ABI wheelhouse")
    for filename,h in info["wheels"].items():
        if Path(filename).name!=filename or not filename.endswith(".whl") or sha(directory/filename)!=h:raise RuntimeError("wheel hash mismatch")
    venv.EnvBuilder(with_pip=True,clear=False).create(venv_path)
    python=venv_path/("Scripts/python.exe" if os.name=="nt" else "bin/python")
    subprocess.run([str(python),"-m","pip","install","--disable-pip-version-check","--no-index","--find-links",str(directory),"--require-hashes","-r",str(directory/"requirements.lock")],check=True)
    subprocess.run([str(python),"-m","pip","check"],check=True)
    return python
def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest="action",required=True)
    x=sub.add_parser("prepare");x.add_argument("directory");x.add_argument("--test",action="store_true")
    x=sub.add_parser("install");x.add_argument("directory");x.add_argument("venv")
    x=sub.add_parser("lock");x.add_argument("directory")
    a=p.parse_args()
    if a.action=="prepare":prepare(a.directory,a.test)
    elif a.action=="lock":lock(a.directory)
    else:print(install(a.directory,a.venv))
if __name__=="__main__":main()
