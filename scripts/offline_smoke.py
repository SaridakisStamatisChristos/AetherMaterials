"""Installed package probe, explicitly deny nonloopback Python socket I/O."""
import json, socket, sys, tempfile, subprocess, os
from pathlib import Path
def audit(event,args):
    if event=="socket.connect":
        target=args[1]
        if isinstance(target,tuple) and target[0] not in {"localhost","127.0.0.1","::1"}:
            raise RuntimeError("external network denied: "+str(target))
    if event=="socket.getaddrinfo" and args[0] not in {"localhost","127.0.0.1","::1",None}:
        raise RuntimeError("external DNS denied: "+str(args[0]))
sys.addaudithook(audit)
from aethermaterials.gallery import gallery
from aethermaterials.service import doctor,run
from aethermaterials.storage import digest
from aethermaterials.web import create_app
from importlib.resources import files
assert files("aethermaterials").joinpath("static/index.html").is_file()
reports={}
for name,exp in gallery().items():
    r=run(exp)
    assert r["status"]=="OK" or (name=="eos-lab" and r["status"]=="NONCONVERGED"),(name,r["status"])
    reports[name]={"status":r["status"],"input_hash":r["input_hash"],"seconds":r["ended"]-r["started"],"structure_hash":r["result"]["metadata"]["structure_hash"]}
    assert reports[name]["seconds"]<=exp.budget.max_wall_s
a=run(gallery()["nve-lj"]);b=run(gallery()["nve-lj"])
assert digest(a["result"])==digest(b["result"])
print(json.dumps({"environment":doctor(),"examples":reports,"replay_hash":digest(a["result"]),"network_guard":"Python audit hook denies nonloopback connect and DNS; browser route separately denied"},indent=2))
