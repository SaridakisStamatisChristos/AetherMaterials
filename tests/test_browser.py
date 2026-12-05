"""Real installed-browser journeys; external network requests are blocked and fail the test."""
import subprocess,sys,time,json,re
from pathlib import Path
import pytest
from playwright.sync_api import sync_playwright,expect

@pytest.fixture(scope="module")
def studio(tmp_path_factory):
    workspace=tmp_path_factory.mktemp("browser workspace")
    log=workspace/"server.log"
    stream=log.open("w",encoding="utf-8")
    p=subprocess.Popen([sys.executable,"-m","aethermaterials","serve","--workspace",str(workspace),"--port","0"],stdout=stream,stderr=subprocess.STDOUT,text=True)
    try:
        # CLI prints the actual loopback URL from its bound socket.
        url=""
        for _ in range(300):
            lines=log.read_text(encoding="utf-8",errors="replace").splitlines()
            if lines:url=lines[0].strip();break
            if p.poll() is not None:raise AssertionError(log.read_text(encoding="utf-8"))
            time.sleep(.1)
        assert re.fullmatch(r"http://127\.0\.0\.1:[0-9]+",url),url
        import urllib.request
        for _ in range(100):
            try:
                urllib.request.urlopen(url,timeout=.5).close();break
            except OSError:time.sleep(.1)
        else:raise AssertionError("studio did not start")
        yield url
    finally:
        p.terminate()
        try:p.wait(timeout=20)
        except subprocess.TimeoutExpired:p.kill();p.wait()
        stream.close()
        import os,shutil
        if os.environ.get("AETHER_EVIDENCE_DIR"):shutil.copyfile(log,Path(os.environ["AETHER_EVIDENCE_DIR"])/"browser-server.log")

def test_browser_journeys(studio,tmp_path):
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True)
        page=browser.new_page(viewport={"width":1280,"height":720},accept_downloads=True)
        external=[]
        def route(r):
            if r.request.url.startswith(studio+"/"):r.continue_()
            else:external.append(r.request.url);r.abort()
        page.route("**/*",route)
        errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
        page.goto(studio)
        expect(page.locator("#status")).to_contain_text("Ready")
        def create(name):
            before=page.locator("#projects").input_value() if page.locator("#projects option").count() else None
            page.select_option("#example",name)
            with page.expect_response(lambda r:r.request.method=="POST" and r.url.endswith("/api/v1/projects")) as created:
                page.click("#new")
            response=created.value
            assert response.ok,response.text()
            project=response.json()
            assert project["id"]!=before
            expect(page.locator("#projects")).to_have_value(project["id"])
            expect(page.locator("#status")).to_have_text("Created project")
            # Assert the exact new revision, even when creating the same
            # example twice; an old status string is not a completion signal.
            assert page.locator("#revision").inner_text()==project["hash"]
            from aethermaterials.gallery import gallery
            assert json.loads(page.locator("#editor").input_value())==gallery()[name].model_dump(mode="json")
            return project["id"]
        def run():
            pid=page.locator("#projects").input_value()
            with page.expect_response(lambda r:r.request.method=="POST" and r.url.split("?")[0].endswith("/projects/"+pid+"/runs")) as submitted:
                page.click("#run")
            response=submitted.value
            assert response.status==202,response.text()
            job=response.json()
            expect(page.locator("#status")).to_have_text("OK",timeout=60000)
            terminal=page.evaluate("() => record")
            assert terminal["id"]==job["id"] and terminal["status"]=="OK",terminal
            return terminal
        create("fcc-cell");run()
        expect(page.locator("#result")).to_contain_text('"site_count": 4')
        initial=json.loads(page.locator("#result").inner_text())
        assert initial["volume_A3"]==pytest.approx(64)
        page.locator('input[data-field="a_A"]').fill("5");page.locator('input[data-field="a_A"]').press("Tab")
        expect(page.locator("#validation")).to_contain_text("VALID")
        page.click("#save");expect(page.locator("#status")).to_have_text("Saved")
        run();assert json.loads(page.locator("#result").inner_text())["volume_A3"]==pytest.approx(125)
        pid=page.locator("#projects").input_value()
        page.reload();expect(page.locator("#status")).to_contain_text("Ready")
        page.select_option("#projects",pid);page.click("#open");expect(page.locator("#status")).to_have_text("Loaded revision")
        assert json.loads(page.locator("#editor").input_value())["crystal"]["a_A"]==5
        page.click("#loadrun");expect(page.locator("#status")).to_have_text("OK")
        page.select_option("#tablemode","sites");page.locator('#table tr[data-key]').first.click()
        expect(page.locator("#selection")).to_contain_text("s0")
        page.click("#export");expect(page.locator("#status")).to_have_text("Exported png")
        with page.expect_download() as dl:page.click("#downloadfile")
        f=tmp_path/"figure.png";dl.value.save_as(f)
        from PIL import Image
        assert Image.open(f).size==(1920,1080)
        page.screenshot(path=str(tmp_path/"studio.png"),full_page=True)
        # Two tabs prove compare-and-swap conflict is visible in the actual studio.
        other=browser.new_page();other.goto(studio);expect(other.locator("#status")).to_contain_text("Ready");other.select_option("#projects",pid);other.click("#open");expect(other.locator("#status")).to_have_text("Loaded revision")
        page.locator('input[data-field="a_A"]').fill("6");page.locator('input[data-field="a_A"]').press("Tab");page.click("#save");expect(page.locator("#status")).to_have_text("Saved")
        other.click("#save");expect(other.locator("#status")).to_contain_text("409");other.close()
        page.click("#duplicate");expect(page.locator("#status")).to_have_text("Duplicated experiment");assert page.locator("#experiments option").count()==2
        run()
        import os,shutil
        evidence=os.environ.get("AETHER_EVIDENCE_DIR")
        if evidence:
            shutil.copyfile(f,Path(evidence)/"browser-figure.png")
            shutil.copyfile(tmp_path/"studio.png",Path(evidence)/"browser-studio.png")
        for name in ("cif-occupancy","isotropic-tension","nve-lj","diamond"):
            create(name);run();expect(page.locator("#table")).not_to_be_empty()
        page.select_option("#space","reciprocal")
        page.select_option("#tablemode","reflections")
        page.locator('#table tr[data-key]').first.click()
        expect(page.locator("#selection")).to_contain_text(",")
        selected=page.locator("#table tr[data-key]").first.get_attribute("data-key")
        group=page.evaluate('(id) => record.result.data.reflections.find(x=>x.hkl.join(",")===id).peak_group',selected)
        expect(page.locator("#plot")).to_have_attribute("data-selected-peak",str(group))
        expect(page.locator("#scene")).not_to_have_attribute("data-selected-count","0")
        assert page.evaluate("() => plotSeries[0].y.every((y,i)=>y===record.result.data.peaks[i].I_raw)")
        unsupported_project=create("nve-lj")
        page.evaluate('() => {let e=JSON.parse(document.getElementById("editor").value);e.method="dft";document.getElementById("editor").value=JSON.stringify(e);document.getElementById("editor").dispatchEvent(new Event("change"))}')
        expect(page.locator("#validation")).to_contain_text("UNSUPPORTED")
        cancel_project=create("nve-lj")
        assert cancel_project!=unsupported_project
        expect(page.locator("#validation")).to_have_text("VALID — nve")
        # Submit a single coherent, valid scientific request, not two
        # separately committed numeric-field edits that can race on Chromium.
        exp=json.loads(page.locator("#editor").input_value())
        exp["parameters"].update(steps=20000,sample_stride=1000,temperature_K=0.,dt_fs=0.1)
        from aethermaterials.service import parse_experiment,estimate_bytes
        estimate_bytes(parse_experiment(exp))
        page.locator("#editor").fill(json.dumps(exp))
        page.locator("#editor").press("Tab")
        expect(page.locator("#validation")).to_contain_text("VALID — nve")
        with page.expect_response(lambda r:r.request.method=="PUT" and r.url.endswith("/projects/"+cancel_project)) as committed:
            page.click("#save")
        assert committed.value.ok,committed.value.text()
        expect(page.locator("#status")).to_have_text("Saved")
        pid=page.locator("#projects").input_value()
        assert pid==cancel_project
        persisted=page.evaluate("(id) => api('/projects/'+id)",pid)
        assert persisted["hash"]==committed.value.json()["hash"]
        saved=persisted["project"]
        assert saved["parameters"]==exp["parameters"] and saved["method"]=="nve",saved
        with page.expect_response(lambda response: response.request.method=="POST" and response.url.endswith("/projects/"+pid+"/runs")) as submitted:
            page.click("#run")
        job=submitted.value.json();assert submitted.value.status==202,job
        expect(page.locator("#status")).to_have_text(re.compile("Running saved revision|QUEUED|RUNNING"),timeout=10000)
        with page.expect_response(lambda r:r.request.method=="POST" and r.url.endswith("/runs/"+job["id"]+"/cancel")) as cancelled:
            page.click("#cancel")
        assert cancelled.value.ok,cancelled.value.text()
        try:
            expect(page.locator("#status")).to_have_text("CANCELLED",timeout=60000)
        except AssertionError as exc:
            terminal=page.evaluate("(id) => api('/runs/'+id)",job["id"])
            raise AssertionError(f"Cancellation failed: {terminal}") from exc
        terminal=page.evaluate("(id) => api('/runs/'+id)",job["id"])
        assert terminal["status"]=="CANCELLED" and "result" not in terminal
        assert terminal["experiment"]["parameters"]==saved["parameters"]
        expect(page.locator("#scene")).to_have_attribute("data-site-count","0")
        page.set_viewport_size({"width":800,"height":600})
        for control in ("new","save","run","cancel","export","video"):expect(page.locator("#"+control)).to_be_visible()
        assert not external,external
        assert not errors,errors
        browser.close()

def test_browser_performance(studio):
    import os,statistics,math
    evidence=os.environ.get("AETHER_EVIDENCE_DIR")
    if not evidence:return # measurements only; no functional gate skipped
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True)
        page=browser.new_page(viewport={"width":1280,"height":720})
        page.route("**/*",lambda r:r.continue_() if r.request.url.startswith(studio+"/") else r.abort())
        page.goto(studio)
        expect(page.locator("#status")).to_contain_text("Ready")
        page.select_option("#example","fcc-cell");page.click("#new")
        expect(page.locator("#status")).to_have_text("Created project")
        page.evaluate("""() => {let e=JSON.parse(document.getElementById('editor').value);e.crystal.repeat=[4,4,8];document.getElementById('editor').value=JSON.stringify(e);document.getElementById('editor').dispatchEvent(new Event('change'))}""")
        page.click("#save");expect(page.locator("#status")).to_have_text("Saved")
        page.click("#run");expect(page.locator("#status")).to_have_text("OK",timeout=60000)
        expect(page.locator("#result")).to_contain_text('"site_count": 512')
        expect(page.locator("#scene")).to_have_attribute("data-site-count","512")
        timings=page.evaluate("""async () => {const e=JSON.parse(document.getElementById('editor').value),v=[];for(let i=0;i<32;i++){const t=performance.now();await api('/validate','POST',e);if(i>=2)v.push(performance.now()-t)}let frame=[];for(let i=0;i<122;i++){const start=await new Promise(requestAnimationFrame);document.getElementById('azimuth').value=i*3%360;draw();const end=await new Promise(requestAnimationFrame);if(i>=2)frame.push(end-start)}return {validation_ms:v,frame_interval_ms:frame,sites:scene.points.length,edges:scene.edges.length}}""")
        p95=lambda x:sorted(x)[math.ceil(.95*len(x))-1]
        timings.update(validation_p95_ms=p95(timings["validation_ms"]),orbit_p95_fps=1000/p95(timings["frame_interval_ms"]),validation_target_ms=200,orbit_target_fps=20,browser=browser.version)
        timings["validation_meets_target"]=timings["validation_p95_ms"]<200
        timings["orbit_meets_target"]=timings["orbit_p95_fps"]>=20
        Path(evidence,"browser-benchmark.json").write_text(json.dumps(timings,indent=2))
        browser.close()
