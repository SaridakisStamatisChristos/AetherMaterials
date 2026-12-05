"""Finite canonical JSON, optimistic revisions and atomic immutable results."""
import hashlib, json, os, tempfile, re, zipfile
from pathlib import Path
from .models import Invalid, Conflict, ResourceLimit
MAX_JSON=20*1024**2

def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode("utf-8")
def digest(x):
    return hashlib.sha256(canonical(x)).hexdigest()
def decode(raw):
    if len(raw)>MAX_JSON: raise ResourceLimit("JSON byte limit")
    def pairs(xs):
        d={}
        for k,v in xs:
            if k in d: raise Invalid("duplicate JSON key")
            d[k]=v
        return d
    def bad(x): raise Invalid("nonfinite JSON")
    x=json.loads(raw,object_pairs_hook=pairs,parse_constant=bad)
    canonical(x)
    return x
def atomic(path,data):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=path.parent,prefix=".pending-")
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(data); f.flush(); os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)
def safe(root,name):
    root=Path(root).resolve()
    if not re.fullmatch(r"[a-zA-Z0-9_.-]{1,128}",name) or name in {".",".."}: raise Invalid("unsafe identifier")
    p=root/name
    if p.is_symlink() or p.resolve().parent!=root: raise Invalid("path escape")
    return p
def read(path):
    with open(path,"rb") as f: return decode(f.read(MAX_JSON+1))
def archive_members(path):
    with zipfile.ZipFile(path) as z:
        names=set(); total=0
        for m in z.infolist():
            p=m.filename.replace("\\","/")
            if p.startswith("/") or ":" in p or ".." in p.split("/") or p in names or (m.external_attr>>16)&0o170000==0o120000:
                raise Invalid("unsafe archive member")
            names.add(p); total+=m.file_size
            if len(names)>2000 or total>200*1024**2: raise ResourceLimit("archive bounds")
        return sorted(names)
class Session:
    def __init__(self,path):
        self.path=Path(path).resolve(); self.path.mkdir(parents=True,exist_ok=True)
    @classmethod
    def open(cls,path): return cls(path)
    def current(self):
        p=safe(self.path,"project.json")
        if not p.exists(): return None
        record=read(p); revision=record["hash"]
        data=read(safe(safe(self.path,"revisions"),revision+".json"))
        if digest(data)!=revision: raise Invalid("revision hash mismatch")
        return {"hash":revision,"project":data}
    def save_revision(self,expected_revision,project):
        from .service import Experiment
        p=Experiment.model_validate(project).model_dump(mode="json")
        lock=safe(self.path,"revision.lock")
        try: fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
        except FileExistsError: raise Conflict("workspace locked; recover after confirming owner exited")
        try:
            current=self.current()
            if (current["hash"] if current else None)!=expected_revision: raise Conflict("stale revision")
            h=digest(p); atomic(safe(safe(self.path,"revisions"),h+".json"),canonical(p))
            atomic(safe(self.path,"project.json"),canonical({"hash":h}))
            return h
        finally:
            os.close(fd); lock.unlink()
    def publish(self,run):
        p=safe(safe(self.path,"runs"),run["id"]+".json")
        if p.exists(): raise Conflict("run already published")
        atomic(p,canonical({"hash":digest(run),"run":run}))
        return p
    def result(self,id):
        data=read(safe(safe(self.path,"runs"),id+".json"))
        if digest(data["run"])!=data["hash"]: raise Invalid("run hash mismatch")
        return data["run"]
