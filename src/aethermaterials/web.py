"""Loopback studio, bounded background jobs with revision snapshots."""
from pathlib import Path
import secrets,threading,uuid
from contextlib import asynccontextmanager
from urllib.parse import urlparse
from concurrent.futures import ThreadPoolExecutor
from importlib.resources import files
from fastapi import FastAPI,Request,HTTPException
from fastapi.responses import HTMLResponse,JSONResponse,Response
from .storage import Session,safe,decode,digest,read,file_sha
from .service import Experiment,bounded_run,doctor,compare,project_experiment,validate_project,Project,NamedExperiment
from .gallery import gallery
from .models import Invalid,Conflict
from .render import export,video
from .scene import geometry
from . import __version__
def create_app(workspace):
    root=Path(workspace).resolve();root.mkdir(parents=True,exist_ok=True)
    token=secrets.token_urlsafe(32);jobs={};media={};lock=threading.Lock();pool=ThreadPoolExecutor(max_workers=1);media_pool=ThreadPoolExecutor(max_workers=1)
    @asynccontextmanager
    async def lifespan(app):
        yield
        for j in jobs.values():j["cancel"].set()
        for j in media.values():j["cancel"].set()
        pool.shutdown(wait=True);media_pool.shutdown(wait=True)
    app=FastAPI(title="AetherMaterials",version=__version__,lifespan=lifespan)
    def project(id):return Session(safe(root,id))
    @app.middleware("http")
    async def local(request:Request,call_next):
        host=request.headers.get("host","").split(":")[0]
        if host not in {"127.0.0.1","localhost","testserver"}:return JSONResponse({"error":"local host only"},403)
        if request.method not in {"GET","HEAD"} and request.headers.get("x-aether-token")!=token:return JSONResponse({"error":"local token required"},403)
        origin=request.headers.get("origin")
        if origin and urlparse(origin).netloc!=request.headers.get("host"):return JSONResponse({"error":"cross-origin denied"},403)
        response=await call_next(request)
        response.headers["Content-Security-Policy"]="default-src 'self'; img-src 'self' data:; object-src 'none'; frame-ancestors 'none'"
        response.headers["X-Content-Type-Options"]="nosniff"
        return response
    async def body(request):
        from .storage import MAX_JSON
        raw=bytearray()
        async for chunk in request.stream():
            if len(raw)+len(chunk)>MAX_JSON:raise HTTPException(413,"request exceeds byte budget")
            raw.extend(chunk)
        try:return decode(bytes(raw))
        except Exception as e:raise HTTPException(422,str(e))
    @app.get("/")
    def index():
        return HTMLResponse(files("aethermaterials").joinpath("static/index.html").read_text().replace("__TOKEN__",token))
    @app.get("/app.js")
    def js():return Response(files("aethermaterials").joinpath("static/app.js").read_text(),media_type="text/javascript")
    @app.get("/style.css")
    def css():return Response(files("aethermaterials").joinpath("static/style.css").read_text(),media_type="text/css")
    @app.get("/api/v1/capabilities")
    def caps():return doctor()
    @app.get("/api/v1/examples")
    def examples():return {k:v.model_dump(mode="json") for k,v in gallery().items()}
    @app.post("/api/v1/validate")
    async def validate(req:Request):
        from .service import parse_experiment,estimate_bytes
        from .models import Unsupported,ResourceLimit
        data=await body(req)
        try:
            exp=parse_experiment(data)
            estimate_bytes(exp)
            return {"status":"VALID","method":exp.method}
        except Unsupported as e:return JSONResponse({"status":"UNSUPPORTED","diagnostic":str(e)},422)
        except ResourceLimit as e:return JSONResponse({"status":"RESOURCE_LIMIT","diagnostic":str(e)},422)
        except ValueError as e:return JSONResponse({"status":"INVALID","diagnostic":str(e)},422)
    @app.post("/api/v1/projects")
    async def create(req:Request):
        data=await body(req);id=uuid.uuid4().hex
        try:h=project(id).save_revision(None,data)
        except Exception as e:raise HTTPException(422,str(e))
        return {"id":id,"hash":h}
    @app.get("/api/v1/projects")
    def projects():return [p.name for p in root.iterdir() if p.is_dir() and not p.is_symlink() and (p/"project.json").is_file()]
    @app.get("/api/v1/projects/{id}")
    def get(id:str):
        r=project(id).current()
        if r is None:raise HTTPException(404,"unknown project")
        return r
    @app.put("/api/v1/projects/{id}")
    async def save(id:str,req:Request):
        data=await body(req)
        try:h=project(id).save_revision(data["expected_revision"],data["project"])
        except Conflict as e:raise HTTPException(409,str(e))
        except Exception as e:raise HTTPException(422,str(e))
        return {"hash":h}
    @app.post("/api/v1/projects/{id}/runs",status_code=202)
    def submit(id:str,experiment_id:str|None=None):
        s=project(id);current=s.current()
        if current is None:raise HTTPException(404,"unknown project")
        try:exp=project_experiment(current["project"],experiment_id)
        except ValueError as e:raise HTTPException(422,str(e))
        with lock:
            if sum(j["status"] in {"QUEUED","RUNNING"} for j in jobs.values())>=3:raise HTTPException(429,"queue full")
            rid=uuid.uuid4().hex;j={"status":"QUEUED","cancel":threading.Event(),"project":id,"experiment":exp.model_dump(mode="json")};jobs[rid]=j
        def execute():
            j["status"]="RUNNING"
            try:
                r=bounded_run(exp,j["cancel"],rid)
            except Exception as e:
                from .models import ResourceLimit,Unsupported
                status="RESOURCE_LIMIT" if isinstance(e,ResourceLimit) else "UNSUPPORTED" if isinstance(e,Unsupported) else "INVALID" if isinstance(e,ValueError) else "NUMERIC_FAILURE"
                r={"id":rid,"status":status,"diagnostic":str(e),"input_hash":digest(j["experiment"]),"experiment":j["experiment"],"environment":doctor()}
            try:s.publish(r);j["status"]=r["status"]
            except Exception as e:j.update(status="NUMERIC_FAILURE",diagnostic="publication failed: "+str(e))
        j["future"]=pool.submit(execute)
        return {"id":rid,"status":"QUEUED","revision":current["hash"]}
    @app.get("/api/v1/projects/{id}/experiments")
    def experiments(id:str):
        current=project(id).current()
        if current is None:raise HTTPException(404,"unknown project")
        p=validate_project(current["project"])
        return {"active":p.active_experiment,"experiments":[x.model_dump(mode="json") for x in p.experiments]} if isinstance(p,Project) else {"active":"primary","experiments":[{"id":"primary","experiment":p.model_dump(mode="json")}]}
    @app.post("/api/v1/projects/{id}/experiments")
    async def add_experiment(id:str,req:Request):
        data=await body(req);session=project(id);current=session.current()
        if current is None:raise HTTPException(404,"unknown project")
        try:
            p=validate_project(current["project"])
            if not isinstance(p,Project):p=Project(project_id=id,name=p.name,experiments=[NamedExperiment(id="primary",experiment=p)],active_experiment="primary")
            new=NamedExperiment(id=uuid.uuid4().hex,experiment=Experiment.model_validate(data["experiment"]))
            proposed=Project.model_validate({**p.model_dump(mode="json"),"experiments":[*[x.model_dump(mode="json") for x in p.experiments],new.model_dump(mode="json")],"active_experiment":new.id})
            h=session.save_revision(data["expected_revision"],proposed)
            return {"hash":h,"experiment_id":new.id}
        except Conflict as e:raise HTTPException(409,str(e))
        except ValueError as e:raise HTTPException(422,str(e))
    @app.get("/api/v1/projects/{id}/runs")
    def history(id:str):return project(id).list_runs()
    @app.get("/api/v1/projects/{id}/revisions")
    def revisions(id:str):return sorted(p.stem for p in safe(project(id).path,"revisions").glob("*.json"))
    @app.post("/api/v1/projects/{id}/recover")
    async def recover(id:str,req:Request):
        d=await body(req)
        try:return {"hash":project(id).recover_revision(d["revision"],d["expected_revision"])}
        except Conflict as e:raise HTTPException(409,str(e))
        except ValueError as e:raise HTTPException(422,str(e))
    @app.get("/api/v1/compare/{a}/{b}")
    def comparison(a:str,b:str):
        try:return compare(result(a),result(b))
        except ValueError as e:raise HTTPException(422,str(e))
    @app.get("/api/v1/runs/{id}")
    def result(id:str):
        if id not in jobs:
            for pid in projects():
                s=project(pid)
                if id in s.list_runs():return s.result(id)
            raise HTTPException(404,"unknown run")
        j=jobs[id]
        if j["status"] in {"QUEUED","RUNNING"}:return {"id":id,"status":j["status"]}
        try:return project(j["project"]).result(id)
        except Exception as e:return {"id":id,"status":"NUMERIC_FAILURE","diagnostic":j.get("diagnostic",str(e))}
    @app.post("/api/v1/runs/{id}/cancel")
    def cancel(id:str):
        if id not in jobs:raise HTTPException(404,"unknown run")
        j=jobs[id];j["cancel"].set()
        with lock:
            if j.get("future") and not j["future"].done() and j["future"].cancel():
                project(j["project"]).publish({"id":id,"status":"CANCELLED","diagnostic":"cancelled before execution","experiment":j["experiment"],"input_hash":digest(j["experiment"]),"environment":doctor()});j["status"]="CANCELLED"
        return {"id":id}
    @app.get("/api/v1/runs/{id}/scene")
    def scene(id:str,sample:int=0,deform:float=0.,space:str="real"):
        r=result(id)
        if "result" not in r:raise HTTPException(422,"no scene")
        try:return geometry(r,sample,deform,space)
        except ValueError as e:raise HTTPException(422,str(e))
    @app.post("/api/v1/runs/{id}/video",status_code=202)
    async def start_video(id:str,req:Request):
        data=await body(req);r=result(id)
        if "result" not in r:raise HTTPException(422,"no scientific result")
        with lock:
            if any(j["status"] in {"QUEUED","RUNNING"} for j in media.values()):raise HTTPException(429,"media worker busy")
            vid=uuid.uuid4().hex;job={"status":"QUEUED","cancel":threading.Event(),"completed":0};media[vid]=job
        dest=safe(safe(root,"exports"),vid+".mp4")
        def encode():
            job["status"]="RUNNING"
            try:
                video(r,dest,fps=data.get("fps",30),frames=data.get("frames",150),width=data.get("width",1920),height=data.get("height",1080),cancel=job["cancel"],progress=lambda i,n:job.update(completed=i,total=n),view=data.get("view","auto"))
                job.update(status="OK",url=f"/api/v1/media/{vid}/file")
            except InterruptedError as e:job.update(status="CANCELLED",diagnostic=str(e))
            except Exception as e:
                from .models import Unsupported
                job.update(status="UNSUPPORTED" if isinstance(e,Unsupported) else "FAILED",diagnostic=str(e))
        media_pool.submit(encode);return {"id":vid}
    @app.get("/api/v1/media/{id}")
    def media_status(id:str):
        if id not in media:raise HTTPException(404,"unknown media job")
        return {k:v for k,v in media[id].items() if k!="cancel"}
    @app.post("/api/v1/media/{id}/cancel")
    def cancel_media(id:str):
        if id not in media:raise HTTPException(404,"unknown media job")
        media[id]["cancel"].set();return {"id":id}
    @app.get("/api/v1/media/{id}/file")
    def media_file(id:str):
        from fastapi.responses import FileResponse
        p=safe(safe(root,"exports"),id+".mp4")
        side=p.with_suffix(".mp4.json")
        if not p.is_file() or not side.is_file() or read(side).get("video_sha256")!=file_sha(p):raise HTTPException(404,"qualified video absent")
        return FileResponse(p,filename=p.name)
    @app.post("/api/v1/runs/{id}/exports")
    async def exports(id:str,req:Request):
        data=await body(req);fmt=data.get("format","png")
        if fmt not in {"png","svg","json","npz","csv"}:raise HTTPException(422,"unsupported format")
        r=result(id)
        if "result" not in r:raise HTTPException(422,"no scientific result to export")
        p=safe(root,"exports");p.mkdir(exist_ok=True)
        dest=safe(p,id+"."+fmt);export(r,dest,fmt,width=data.get("width",1920),height=data.get("height",1080),theme=data.get("theme","light"),transparent=bool(data.get("transparent",False)),normalized=bool(data.get("normalized",False)),broaden=bool(data.get("broaden",False)))
        return {"url":f"/api/v1/runs/{id}/artifacts/{fmt}"}
    @app.get("/api/v1/runs/{id}/artifacts/{fmt}")
    def artifact(id:str,fmt:str):
        from fastapi.responses import FileResponse
        p=safe(safe(root,"exports"),id+"."+fmt)
        side=p.with_suffix(p.suffix+".manifest.json")
        if not p.is_file() or not side.is_file() or read(side).get("sha256")!=file_sha(p):raise HTTPException(404,"complete artifact absent")
        return FileResponse(p,filename=p.name)
    return app
