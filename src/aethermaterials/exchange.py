"""Neutral aether.exchange.v1 packets; never a claim of native compatibility."""
from pathlib import Path
import re
from .models import Structure,PropertyRecord,Invalid,Unsupported
from .service import parse_experiment
from .storage import canonical,digest,atomic,read,file_sha,load_npz
from . import __version__

def _context(kind,payload):
    if kind=="structure":
        s=Structure.model_validate(payload)
        return {"units":{"length":"A"},"frame":"Cartesian row-cell A; fractional r=sA" if s.mode=="periodic" else "Cartesian","domain":s.mode,"source":s.provenance}
    if kind=="property":
        p=PropertyRecord.model_validate(payload)
        return {"units":{"value":p.unit},"frame":p.frame,"domain":p.valid_domain,"source":p.source,"convention":p.convention,"stress_sign":"tensile positive" if p.quantity=="elastic_stiffness" else None}
    if kind=="experiment":
        p=parse_experiment(payload)
        return {"units":{"length":"A","energy":"eV","stress":"Pa","time":"fs"},"frame":"as specified in experiment","domain":p.method,"source":"canonical experiment"}
    if kind=="evidence":
        from .contracts import RunManifest
        r=RunManifest.model_validate(payload)
        if r.input_hash is None:raise Invalid("evidence requires input checksum")
        return {"units":r.unit_conventions or {},"frame":"as specified in run","domain":r.experiment.method if r.experiment else "unavailable","source":"frozen run","environment":r.environment}
    raise Unsupported("unknown exchange kind")

def write_exchange(path,kind,payload,*,run=None,artifacts=(),parent_sha256=None,limitations=()):
    ctx=_context(kind,payload)
    if run is None and kind=="evidence":run=payload
    status=run["status"] if run else payload["status"] if kind=="property" else "OK"
    provenance={**ctx,"payload_sha256":digest(payload),"parent_sha256":parent_sha256}
    packet={"schema_version":"aether.exchange.v1","kind":kind,"producer":"AetherMaterials","producer_version":__version__,"run_id":run["id"] if run else None,"input_sha256":run["input_hash"] if run else digest(payload),"status":status,"payload":payload,"hash":digest(payload),"artifacts":list(artifacts),"provenance":provenance,"limitations":["Neutral interchange only; native consumers not qualified",*limitations]}
    if run:
        provenance["run_sha256"]=digest(run)
    validate(packet,Path(path).parent)
    atomic(path,canonical(packet));return packet

def _artifact(root,item):
    parts=item["path"].split("/")
    if not parts or any(not re.fullmatch(r"[a-zA-Z0-9_.-]{1,128}",p) or p in {".",".."} for p in parts):raise Invalid("unsafe exchange artifact path")
    path=Path(root).resolve()
    for part in parts:
        path=path/part
        if path.is_symlink():raise Invalid("exchange artifact symlink")
    if not path.is_file() or path.stat().st_size!=item["bytes"] or file_sha(path)!=item["sha256"]:raise Invalid("exchange artifact hash/size mismatch")
    if item.get("arrays") is not None:load_npz(path,item["arrays"])

def validate(packet,root=None,*,expected_units=None,expected_frame=None):
    from .contracts import ExchangeEnvelope
    ExchangeEnvelope.model_validate(packet)
    p=packet["payload"];k=packet["kind"]
    if digest(p)!=packet["hash"]:raise Invalid("payload hash mismatch")
    ctx=_context(k,p);prov=packet["provenance"]
    if any(prov.get(key)!=v for key,v in ctx.items()) or prov.get("payload_sha256")!=packet["hash"]:raise Invalid("scientific context mismatch")
    if expected_units is not None and expected_units!=ctx["units"]:raise Invalid("consumer unit mismatch")
    if expected_frame is not None and expected_frame!=ctx["frame"]:raise Invalid("consumer frame mismatch")
    if k=="evidence" and (packet["input_sha256"]!=p["input_hash"] or packet["run_id"]!=p["id"] or packet["status"]!=p["status"] or prov.get("run_sha256")!=digest(p)):raise Invalid("evidence/run identity mismatch")
    if packet["run_id"] is None and packet["input_sha256"]!=digest(p):raise Invalid("standalone input hash mismatch")
    if k=="property" and packet["run_id"] is None and packet["status"]!=p["status"]:raise Invalid("property status mismatch")
    seen=set()
    for item in packet["artifacts"]:
        if root is None:raise Invalid("artifact verification needs packet directory")
        if item["path"] in seen:raise Invalid("duplicate artifact")
        seen.add(item["path"]);_artifact(root,item)
    return packet

def read_exchange(path,**expected):return validate(read(path),Path(path).parent,**expected)

def adapter_capabilities():
    names=("AetherGrid","AetherMathStudio","AetherScholar","AetherMolecule","AetherPhysics","AetherGeometry","AetherQuantum","AetherThermo","AetherElectromagnetics","AetherOptimization","AetherStatistics","AetherNumerics")
    return {"neutral":{"structure":True,"property":True,"experiment":True,"evidence":True},"native":{n:"UNSUPPORTED" for n in names},"reason":"native consumer contracts not qualified; K5 deferred"}
