import json,shutil,threading,xml.etree.ElementTree as ET
import numpy as np
import pytest
from aethermaterials.gallery import gallery
from aethermaterials.service import run
from aethermaterials.render import export,video
from aethermaterials.storage import load_npz
from aethermaterials.models import Unsupported

def test_portrait_exports(tmp_path):
    r=run(gallery()["diamond"])
    p=export(r,tmp_path/"p.svg",width=1080,height=1920,transparent=True,normalized=True,broaden=True)
    assert ET.parse(p).getroot().tag.endswith("svg")
    p=export(r,tmp_path/"p.png",width=1080,height=1920)
    from PIL import Image
    assert Image.open(p).size==(1080,1920)
    p=export(r,tmp_path/"p.npz")
    meta=json.loads(p.with_suffix(".npz.manifest.json").read_text())
    a,d=load_npz(p,meta["arrays"])
    np.testing.assert_allclose(a["reflections_I_raw"],[row["I_raw"] for row in r["result"]["data"]["reflections"]])

def test_cancel_video_and_missing_encoder(tmp_path,monkeypatch):
    r=run(gallery()["nve-lj"])
    e=threading.Event();e.set()
    with pytest.raises(InterruptedError):video(r,tmp_path/"cancel.mp4",frames=2,width=320,height=240,cancel=e)
    assert not (tmp_path/"cancel.mp4").exists()
    monkeypatch.setattr(shutil,"which",lambda _:None)
    with pytest.raises(Unsupported):video(r,tmp_path/"missing.mp4",frames=2,width=320,height=240)
    assert (tmp_path/"missing.frames"/"000001.png").exists()
    assert not (tmp_path/"missing.mp4").exists()

def test_video_qualification(tmp_path):
    import os
    r=run(gallery()["nve-lj"])
    if os.environ.get("AETHER_RELEASE_QUALIFICATION")=="1":
        assert shutil.which("ffmpeg") and shutil.which("ffprobe")
        n,w,h=150,1920,1080
    else:
        if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
            pytest.skip("optional encoder not installed in scoped environment")
        n,w,h=5,320,240
    p=video(r,tmp_path/"trajectory.mp4",frames=n,width=w,height=h)
    m=json.loads(p.with_suffix(".mp4.json").read_text())
    assert len(m["frames"])==n
    assert m["frames"][0]["sample_index"]==0 and m["frames"][-1]["sample_index"]==len(r["result"]["data"]["samples"])-1
    assert m["probe"]["pix_fmt"]=="yuv420p"
    assert abs(float(m["probe"]["duration"])-n/30)<=1/30
    evidence=os.environ.get("AETHER_EVIDENCE_DIR")
    if evidence:shutil.copyfile(p,str(__import__("pathlib").Path(evidence)/"trajectory.mp4"));shutil.copyfile(p.with_suffix(".mp4.json"),str(__import__("pathlib").Path(evidence)/"trajectory.mp4.json"))

def test_frozen_svg_identical(tmp_path):
    r=run(gallery()["diamond"]);a=export(r,tmp_path/"a.svg");b=export(r,tmp_path/"b.svg")
    assert a.read_bytes()==b.read_bytes()
def test_encoder_failure_retains_frames(tmp_path,monkeypatch):
    import sys,subprocess
    r=run(gallery()["fcc-cell"])
    monkeypatch.setattr(shutil,"which",lambda _:sys.executable)
    with pytest.raises(subprocess.CalledProcessError):video(r,tmp_path/"broken.mp4",frames=2,width=320,height=240)
    assert (tmp_path/"broken.frames"/"mapping.json").is_file()
    assert not (tmp_path/"broken.mp4").exists()
