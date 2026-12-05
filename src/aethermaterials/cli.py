import argparse,json,sys
from pathlib import Path
from .storage import Session,read,atomic,canonical
from .gallery import gallery
from .service import Experiment,run,bounded_run,doctor,compare,project_experiment
from .render import export,video
from .exchange import write_exchange
from .models import Invalid,Unsupported,ResourceLimit,Conflict
def main(argv=None):
    parser=argparse.ArgumentParser(prog="aethermaterials")
    sub=parser.add_subparsers(dest="cmd",required=True)
    p=sub.add_parser("doctor");p.add_argument("--json",action="store_true")
    p=sub.add_parser("gallery");p.add_argument("action",choices=["list"])
    p=sub.add_parser("new");p.add_argument("path");p.add_argument("--example",choices=list(gallery()),required=True)
    p=sub.add_parser("validate");p.add_argument("path")
    p=sub.add_parser("import-cif");p.add_argument("file");p.add_argument("--block");p.add_argument("--out",required=True)
    p=sub.add_parser("run");p.add_argument("path");p.add_argument("--experiment");p.add_argument("--out")
    p=sub.add_parser("compare");p.add_argument("a");p.add_argument("b");p.add_argument("--quantity")
    p=sub.add_parser("export");p.add_argument("run");p.add_argument("--format",choices=["svg","png","csv","json","npz"]);p.add_argument("--out",required=True)
    p=sub.add_parser("video");p.add_argument("run");p.add_argument("--view",choices=["auto","orbit","trajectory","relaxation","strain","slice"],default="auto");p.add_argument("--fps",type=int,default=30);p.add_argument("--frames",type=int,default=150);p.add_argument("--out",required=True)
    p=sub.add_parser("exchange");p.add_argument("run");p.add_argument("--kind",choices=["structure","property","experiment","evidence"],required=True);p.add_argument("--out",required=True)
    p=sub.add_parser("archive");p.add_argument("path");p.add_argument("--out",required=True)
    p=sub.add_parser("restore");p.add_argument("file");p.add_argument("--out",required=True)
    p=sub.add_parser("recover-lock");p.add_argument("path")
    p=sub.add_parser("serve");p.add_argument("--workspace",default="workspace");p.add_argument("--port",type=int,default=8766)
    a=parser.parse_args(argv)
    try:
        if a.cmd=="doctor":out=doctor()
        elif a.cmd=="gallery":out=list(gallery())
        elif a.cmd=="new":
            s=Session(a.path);out={"revision":s.save_revision(None,gallery()[a.example].model_dump(mode="json"))}
        elif a.cmd=="validate":
            out=Session(a.path).current()
            if out is None:raise Invalid("empty project")
        elif a.cmd=="import-cif":
            with open(a.file,"rb") as f:raw=f.read(20*1024**2+1)
            from .cifio import parse_cif
            parse_cif(raw,a.block)
            e=Experiment(name=Path(a.file).stem,method="cif",parameters={"text":raw.decode(),"block":a.block})
            out={"revision":Session(a.out).save_revision(None,e.model_dump(mode="json"))}
        elif a.cmd=="run":
            s=Session(a.path);current=s.current()
            if current is None:raise Invalid("empty project")
            out=bounded_run(project_experiment(current["project"],a.experiment));p=s.publish(out)
            if a.out:
                dest=Path(a.out)
                if dest.is_dir() or not dest.suffix:dest.mkdir(parents=True,exist_ok=True);dest=dest/(out["id"]+".json")
                atomic(dest,canonical(out))
            print(json.dumps({"id":out["id"],"path":str(p),"status":out["status"]}));return {"OK":0,"INVALID":2,"UNSUPPORTED":3,"RESOURCE_LIMIT":5,"CANCELLED":5}.get(out["status"],4)
        elif a.cmd=="compare":
            out=compare(_record(a.a),_record(a.b))
            if a.quantity:
                values={**out["metadata_delta"],**out["quantity_delta"]}
                if a.quantity not in values:raise Unsupported("quantity is absent or not comparable")
                out={"quantity":a.quantity,"delta":values[a.quantity],"input_hashes":out["input_hashes"]}
        elif a.cmd=="export":out={"path":str(export(_record(a.run),a.out,a.format))}
        elif a.cmd=="video":out={"path":str(video(_record(a.run),a.out,a.fps,a.frames,view=a.view))}
        elif a.cmd=="exchange":
            r=_record(a.run)
            if a.kind=="property":
                from .models import PropertyRecord
                d=r["result"]["data"]
                if "stiffness_Pa" not in d:raise Unsupported("no qualified elastic property in run")
                prov=d["property_provenance"]
                payload=PropertyRecord(quantity="elastic_stiffness",value=tuple(x for row in d["stiffness_Pa"] for x in row),unit="Pa",status="USER_ASSUMED",source=prov["source"]+"; run "+r["input_hash"],frame=prov["frame"],convention="engineering_voigt_xx_yy_zz_yz_xz_xy",orientation=((1,0,0),(0,1,0),(0,0,1)),valid_domain="small strain linear elasticity",temperature_K=prov["temperature_K"],pressure_Pa=prov["pressure_Pa"],unknown_conditions_reason=prov["unknown_conditions_reason"]).model_dump(mode="json")
            else:payload={"structure":r["result"]["structure"],"experiment":r["experiment"],"evidence":r}[a.kind]
            out=write_exchange(a.out,a.kind,payload,run=r)
        elif a.cmd=="archive":
            Session(a.path).archive(a.out);out={"path":a.out}
        elif a.cmd=="restore":
            s=Session.restore_archive(a.file,a.out);out=s.current()
        elif a.cmd=="recover-lock":out={"recovered":Session(a.path).recover_lock()}
        elif a.cmd=="serve":
            import uvicorn
            from .web import create_app
            import socket
            sock=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
            try:
                sock.bind(("127.0.0.1",a.port));sock.listen(128)
                print("http://127.0.0.1:"+str(sock.getsockname()[1]),flush=True)
                uvicorn.Server(uvicorn.Config(create_app(a.workspace),host="127.0.0.1",port=a.port)).run(sockets=[sock])
            finally:sock.close()
            return 0
        print(json.dumps(out,allow_nan=False));return 0
    except Unsupported as e:code=3;message=str(e)
    except ResourceLimit as e:code=5;message=str(e)
    except (OSError,Conflict) as e:code=6;message=str(e)
    except (ValueError,TypeError) as e:code=2;message=str(e)
    print(message,file=sys.stderr);return code
def _record(path):
    r=read(path,200*1024**2)
    if "run" in r:
        if r.get("trajectory"):
            return Session(Path(path).parent.parent).result(r["run"]["id"])
        from .storage import digest
        if digest(r["run"])!=r["hash"]:raise Invalid("run hash mismatch")
        return r["run"]
    return r
