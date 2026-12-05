"""Loopback studio, bounded background jobs with revision snapshots."""
from pathlib import Path
import secrets,threading,uuid
from concurrent.futures import ThreadPoolExecutor
from importlib.resources import files
from fastapi import FastAPI,Request,HTTPException
from fastapi.responses import HTMLResponse,JSONResponse,Response
from .storage import Session,safe,decode
from .service import Experiment,bounded_run,doctor,compare
from .gallery import gallery
from .models import Invalid,Conflict
from .render import export
def create_app(workspace):
    root=Path(workspace).resolve();root.mkdir(parents=True,exist_ok=True)
    app=FastAPI(title="AetherMaterials",version="0.1.0")
    token=secrets.token_urlsafe(32);jobs={};lock=threading.Lock();pool=ThreadPoolExecutor(max_workers=1)
    def project(id):return Session(safe(root,id))
    @app.middleware("http")
    async def local(request:Request,call_next):
        host=request.headers.get("host","").split(":")[0]
        if host not in {"127.0.0.1","localhost","testserver"}:return JSONResponse({"error":"local host only"},403)
        if request.method not in {"GET","HEAD"} and request.headers.get("x-aether-token")!=token:return JSONResponse({"error":"local token required"},403)
        return await call_next(request)
    async def body(request):
        raw=await request.body()
        try:return decode(raw)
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
    def submit(id:str):
        s=project(id);current=s.current()
        if current is None:raise HTTPException(404,"unknown project")
        with lock:
            if sum(j["status"] in {"QUEUED","RUNNING"} for j in jobs.values())>=3:raise HTTPException(429,"queue full")
            rid=uuid.uuid4().hex;j={"status":"QUEUED","cancel":threading.Event(),"project":id};jobs[rid]=j
        def execute():
            j["status"]="RUNNING"
            try:
                r=bounded_run(current["project"],j["cancel"],rid);s.publish(r);j["status"]=r["status"]
            except Exception:j["status"]="NUMERIC_FAILURE"
        pool.submit(execute)
        return {"id":rid,"status":"QUEUED","revision":current["hash"]}
    @app.get("/api/v1/runs/{id}")
    def result(id:str):
        if id not in jobs:raise HTTPException(404,"unknown run")
        j=jobs[id]
        if j["status"] in {"QUEUED","RUNNING"}:return {"id":id,"status":j["status"]}
        try:return project(j["project"]).result(id)
        except Exception:return {"id":id,"status":j["status"]}
    @app.post("/api/v1/runs/{id}/cancel")
    def cancel(id:str):
        if id not in jobs:raise HTTPException(404,"unknown run")
        jobs[id]["cancel"].set();return {"id":id}
    @app.post("/api/v1/runs/{id}/exports")
    async def exports(id:str,req:Request):
        data=await body(req);fmt=data.get("format","png")
        if fmt not in {"png","svg","json","npz","csv"}:raise HTTPException(422,"unsupported format")
        r=result(id);p=safe(root,"exports");p.mkdir(exist_ok=True)
        dest=safe(p,id+"."+fmt);export(r,dest,fmt)
        return {"url":f"/api/v1/runs/{id}/artifacts/{fmt}"}
    @app.get("/api/v1/runs/{id}/artifacts/{fmt}")
    def artifact(id:str,fmt:str):
        from fastapi.responses import FileResponse
        p=safe(safe(root,"exports"),id+"."+fmt)
        if not p.is_file():raise HTTPException(404,"artifact absent")
        return FileResponse(p,filename=p.name)
    return app
