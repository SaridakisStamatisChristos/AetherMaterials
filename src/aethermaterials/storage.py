"""Finite canonical JSON, optimistic revisions and atomic immutable results."""
import hashlib, json, os, tempfile, re, zipfile, io, shutil, threading, uuid
from pathlib import Path
from .models import Invalid, Conflict, ResourceLimit
MAX_JSON=20*1024**2

def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode("utf-8")
def digest(x):
    return hashlib.sha256(canonical(x)).hexdigest()
def decode(raw,limit=MAX_JSON):
    if len(raw)>limit: raise ResourceLimit("JSON byte limit")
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
def read(path,limit=MAX_JSON):
    with open(path,"rb") as f: return decode(f.read(limit+1),limit)
def file_sha(path):
    h=hashlib.sha256()
    with open(path,"rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    return h.hexdigest()
def valid_hash(value):
    return isinstance(value,str) and re.fullmatch(r"[a-f0-9]{64}",value) is not None
def load_npz(path,expected=None,max_bytes=200*1024**2):
    """Reject object/oversize/header/traversal before NumPy materializes any array."""
    import numpy as np
    from numpy.lib import format as nf
    archive_members(path)
    descriptors={}
    total=0
    with zipfile.ZipFile(path) as z:
        for item in z.infolist():
            if not re.fullmatch(r"[a-zA-Z0-9_]+[.]npy",item.filename):raise Invalid("unexpected NPZ entry")
            with z.open(item) as f:
                version=nf.read_magic(f)
                if version==(1,0):shape,fortran,dtype=nf.read_array_header_1_0(f,max_header_size=10000)
                elif version==(2,0):shape,fortran,dtype=nf.read_array_header_2_0(f,max_header_size=10000)
                else:raise Invalid("unsupported NPY header version")
                if dtype.hasobject or dtype.kind not in "biufc" or len(shape)>4 or any(n<0 for n in shape):raise Invalid("unsafe NPY dtype or shape")
                import math
                size=math.prod(shape)*dtype.itemsize;total+=size
                if total>max_bytes or size!=item.file_size-f.tell():raise ResourceLimit("NPY array bytes")
                descriptors[item.filename[:-4]]={"shape":list(shape),"dtype":dtype.str}
    if expected is not None and descriptors!=expected:raise Invalid("NPZ descriptor mismatch")
    with np.load(path,allow_pickle=False,max_header_size=10000) as archive:
        arrays={k:archive[k] for k in archive.files}
    if any(not np.all(np.isfinite(a)) for a in arrays.values()):raise Invalid("nonfinite stored numeric array")
    return arrays,descriptors
def save_npz(path,arrays):
    import numpy as np
    buf=io.BytesIO();normalized={}
    for k,v in arrays.items():
        a=np.asarray(v)
        if a.dtype.hasobject or a.dtype.kind not in "biufc" or not np.all(np.isfinite(a)):raise Invalid("nonfinite or object array")
        normalized[k]=a
    np.savez_compressed(buf,**normalized)
    atomic(path,buf.getvalue())
    return {"sha256":file_sha(path),"arrays":{k:{"shape":list(a.shape),"dtype":a.dtype.str} for k,a in normalized.items()}}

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
        if Path(path).is_symlink():raise Invalid("workspace symlink")
        self.path=Path(path).resolve(); self.path.mkdir(parents=True,exist_ok=True)
        self._jobs={};self._job_lock=threading.Lock();self._worker=None
    @classmethod
    def open(cls,path): return cls(path)
    def current(self):
        p=safe(self.path,"project.json")
        if not p.exists(): return None
        record=read(p); revision=record["hash"]
        if set(record)!={"hash"} or not valid_hash(revision):raise Invalid("invalid project pointer")
        data=read(safe(safe(self.path,"revisions"),revision+".json"))
        if digest(data)!=revision: raise Invalid("revision hash mismatch")
        from .service import validate_project
        validate_project(data)
        return {"hash":revision,"project":data}
    def save_revision(self,expected_revision,project):
        from .service import validate_project,Project
        model=validate_project(project);p=model.model_dump(mode="json")
        lock=safe(self.path,"revision.lock")
        try: fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
        except FileExistsError: raise Conflict("workspace locked; recover after confirming owner exited")
        try:
            os.write(fd,str(os.getpid()).encode());os.fsync(fd)
            current=self.current()
            if (current["hash"] if current else None)!=expected_revision: raise Conflict("stale revision")
            h=digest(p); atomic(safe(safe(self.path,"revisions"),h+".json"),canonical(p))
            experiments=[x.experiment for x in model.experiments] if isinstance(model,Project) else [model]
            for exp in experiments:
                if exp.method=="cif":
                    raw=exp.parameters["text"].encode("utf-8");key=hashlib.sha256(raw).hexdigest()
                    atomic(safe(safe(self.path,"inputs"),key+".cif"),raw)
            atomic(safe(self.path,"project.json"),canonical({"hash":h}))
            return h
        finally:
            os.close(fd); lock.unlink()
    def recover_lock(self):
        """Remove only a proved-orphan revision lock, never an active writer."""
        lock=safe(self.path,"revision.lock")
        if not lock.exists():return False
        try:pid=int(lock.read_text(encoding="ascii"))
        except (ValueError,OSError) as exc:raise Conflict("lock owner unknown; manual recovery after inspection") from exc
        if pid<=0:raise Conflict("invalid lock owner")
        if os.name=="nt":
            import ctypes
            from ctypes import wintypes
            k=ctypes.WinDLL("kernel32",use_last_error=True)
            k.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD];k.OpenProcess.restype=wintypes.HANDLE
            k.CloseHandle.argtypes=[wintypes.HANDLE];k.CloseHandle.restype=wintypes.BOOL
            handle=k.OpenProcess(0x1000,False,pid)
            if handle:
                status=wintypes.DWORD();k.GetExitCodeProcess.argtypes=[wintypes.HANDLE,ctypes.POINTER(wintypes.DWORD)]
                try:
                    if not k.GetExitCodeProcess(handle,ctypes.byref(status)) or status.value==259:raise Conflict("lock owner still active or unknown")
                finally:k.CloseHandle(handle)
            elif ctypes.get_last_error()!=87:raise Conflict("lock owner cannot be proved inactive")
        else:
            try:os.kill(pid,0)
            except ProcessLookupError:pass
            except PermissionError as exc:raise Conflict("lock owner cannot be inspected") from exc
            else:raise Conflict("lock owner still active")
        lock.unlink();return True
    def recover_revision(self,revision,expected_revision):
        if not valid_hash(revision):raise Invalid("invalid recovery revision")
        p=read(safe(safe(self.path,"revisions"),revision+".json"))
        if digest(p)!=revision:raise Invalid("recovery hash mismatch")
        return self.save_revision(expected_revision,p)
    def publish(self,run):
        # Content-addressed artifact staged before a single terminal manifest commit.
        from .contracts import RunManifest
        RunManifest.model_validate(run)
        p=safe(safe(self.path,"runs"),run["id"]+".json")
        lock=safe(p.parent,run["id"]+".lock");lock.parent.mkdir(parents=True,exist_ok=True)
        try:fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
        except FileExistsError:raise Conflict("run publication locked")
        try:
            if p.exists(): raise Conflict("run already published")
            h=digest(run);stored=json.loads(canonical(run));artifact=None
            data=stored.get("result",{}).get("data",{})
            if data.get("samples"):
                import numpy as np
                rows=data.pop("samples");keys=list(rows[0]);arrays={}
                null_fields=[]
                for k in keys:
                    if all(r[k] is None for r in rows):null_fields.append(k);continue
                    arrays[k]=np.asarray([r[k] for r in rows])
                npz=safe(p.parent,run["id"]+".npz")
                artifact=save_npz(npz,arrays)
                artifact.update({"name":npz.name,"null_fields":null_fields,"rows":len(rows)})
            atomic(p,canonical({"hash":h,"run":stored,"trajectory":artifact}))
            return p
        finally:
            os.close(fd);lock.unlink()
    def result(self,id):
        root=safe(self.path,"runs");data=read(safe(root,id+".json"),200*1024**2)
        r=data["run"];artifact=data.get("trajectory")
        if artifact:
            path=safe(root,artifact["name"])
            if file_sha(path)!=artifact["sha256"]:raise Invalid("trajectory hash mismatch")
            arrays,_=load_npz(path,artifact["arrays"])
            values={k:v.tolist() for k,v in arrays.items()}
            rows=[{**{k:v[i] for k,v in values.items()},**{k:None for k in artifact["null_fields"]}} for i in range(artifact["rows"])]
            r["result"]["data"]["samples"]=rows
        if digest(r)!=data["hash"]: raise Invalid("run hash mismatch")
        return r
    def list_runs(self):
        p=safe(self.path,"runs")
        return sorted(x.stem for x in p.glob("*.json") if not x.is_symlink())
    def submit(self,experiment=None,experiment_id=None):
        from concurrent.futures import ThreadPoolExecutor
        from .service import bounded_run,project_experiment
        exp=project_experiment(experiment if experiment is not None else self.current()["project"],experiment_id)
        with self._job_lock:
            if sum(not f.done() for f,_,_ in self._jobs.values())>=3:raise ResourceLimit("job queue full")
            if self._worker is None:self._worker=ThreadPoolExecutor(max_workers=1)
            rid=uuid.uuid4().hex;cancel=threading.Event()
            snapshot=exp.model_dump(mode="json")
            def execute():
                from .models import Unsupported
                from .service import doctor
                try:r=bounded_run(snapshot,cancel,rid)
                except Exception as e:
                    status="RESOURCE_LIMIT" if isinstance(e,ResourceLimit) else "UNSUPPORTED" if isinstance(e,Unsupported) else "INVALID" if isinstance(e,ValueError) else "NUMERIC_FAILURE"
                    r={"id":rid,"status":status,"diagnostic":str(e),"experiment":snapshot,"input_hash":digest(snapshot),"environment":doctor()}
                self.publish(r);return r
            self._jobs[rid]=(self._worker.submit(execute),cancel,snapshot)
        return rid
    def wait(self,id,timeout=None):
        if id not in self._jobs:return self.result(id)
        with self._job_lock:
            future=self._jobs[id][0]
            if future.cancelled():return self.result(id)
        return future.result(timeout=timeout)
    def cancel(self,id):
        if id in self._jobs:
            from .service import doctor
            with self._job_lock:
                future,event,snapshot=self._jobs[id];event.set()
                if not future.done() and future.cancel():self.publish({"id":id,"status":"CANCELLED","diagnostic":"cancelled before execution","experiment":snapshot,"input_hash":digest(snapshot),"environment":doctor()})
    def close(self):
        if self._worker:self._worker.shutdown(wait=True,cancel_futures=False)
    def archive(self,destination):
        root=self.path;entries=[]
        for directory in ("revisions","inputs","runs"):
            sub=safe(root,directory)
            if sub.exists():
                for p in sub.iterdir():
                    if p.is_symlink():raise Invalid("workspace symlink")
                    if p.is_file() and not p.name.endswith(".lock") and not p.name.startswith(".pending-"):entries.append(p)
        entries.append(safe(root,"project.json"))
        if len(entries)>1999 or sum(p.stat().st_size for p in entries)>190*1024**2:raise ResourceLimit("archive size")
        manifest={p.relative_to(root).as_posix():file_sha(p) for p in entries}
        b=io.BytesIO()
        with zipfile.ZipFile(b,"w",compression=zipfile.ZIP_DEFLATED) as z:
            for p in entries:z.write(p,p.relative_to(root).as_posix())
            z.writestr("manifest.json",canonical(manifest))
        atomic(destination,b.getvalue())
    @classmethod
    def restore_archive(cls,source,destination):
        names=archive_members(source);dest=Path(destination)
        if dest.exists():raise Conflict("archive destination already exists")
        dest.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=dest.parent) as temp:
            stage=Path(temp)/"project";stage.mkdir()
            with zipfile.ZipFile(source) as z:
                if "manifest.json" not in names:raise Invalid("missing archive manifest")
                manifest=decode(z.read("manifest.json"))
                if set(manifest)!=set(names)-{"manifest.json"}:raise Invalid("archive member mismatch")
                for name,h in manifest.items():
                    parts=name.split("/")
                    if len(parts)==1 and name=="project.json":p=stage/name
                    elif len(parts)==2 and parts[0] in {"revisions","inputs","runs"}:p=safe(stage/parts[0],parts[1])
                    else:raise Invalid("unexpected project archive member")
                    raw=z.read(name)
                    if hashlib.sha256(raw).hexdigest()!=h:raise Invalid("archive hash mismatch")
                    atomic(p,raw)
            session=cls(stage)
            if session.current() is None:raise Invalid("missing project")
            from .service import validate_project
            for rev in (stage/"revisions").glob("*.json"):
                data=read(rev)
                if not valid_hash(rev.stem) or digest(data)!=rev.stem:raise Invalid("archive revision identity mismatch")
                validate_project(data)
            for source_file in (stage/"inputs").glob("*.cif"):
                if not valid_hash(source_file.stem) or file_sha(source_file)!=source_file.stem:raise Invalid("archive CIF identity mismatch")
            for rid in session.list_runs():session.result(rid)
            os.replace(stage,dest)
        return cls(dest)
