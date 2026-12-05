"""Final explicit CLI, plotting, animation and provenance witnesses."""
import json,subprocess,sys
import numpy as np
import pytest
from aethermaterials.gallery import gallery
from aethermaterials.service import run
from aethermaterials.render import figure,video
from aethermaterials.models import Unsupported,PropertyRecord
from aethermaterials.scene import sample_index

def test_cli_contract(tmp_path):
    def cli(*args):
        return subprocess.run([sys.executable,"-m","aethermaterials",*map(str,args)],cwd=tmp_path,capture_output=True,text=True)
    s=tmp_path/"project"
    assert cli("validate",s).returncode==2
    assert cli("new",s,"--example","fcc-cell").returncode==0
    assert cli("run",s,"--experiment","primary","--out",tmp_path/"runs").returncode==0
    a=next((tmp_path/"runs").glob("*.json"))
    q=cli("compare",a,a,"--quantity","volume_A3")
    assert q.returncode==0 and json.loads(q.stdout)["delta"]==0
    assert cli("compare",a,a,"--quantity","unknown").returncode==3
    assert cli("video",a,"--view","trajectory","--out",tmp_path/"no.mp4").returncode==3
    assert cli("run",s,"--experiment","unknown").returncode==2

def test_publication_bounds_and_numeric_samples():
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    r=run(gallery()["diamond"])
    for w,h in [(1920,1080),(1080,1920)]:
        fig=figure(r,width=w,height=h,theme="dark",broaden=True)
        FigureCanvasAgg(fig);fig.canvas.draw();renderer=fig.canvas.get_renderer()
        labels=[fig._suptitle]
        for ax in fig.axes:labels.extend([ax.title,ax.xaxis.label,ax.yaxis.label])
        for label in labels:
            if not label.get_text():continue
            b=label.get_window_extent(renderer)
            assert b.x0>=-1 and b.y0>=-1 and b.x1<=w+1 and b.y1<=h+1,(label.get_text(),b.bounds,w,h)
        assert fig.axes[0].zaxis.label.get_color()=="#e5edf6"
        segments=fig.axes[1].collections[0].get_segments()
        np.testing.assert_allclose([seg[-1,1] for seg in segments],[p["I_raw"] for p in r["result"]["data"]["peaks"]])
    r=run(gallery()["cif-occupancy"])
    f=figure(r)
    assert any("occupancy" in t.get_text() for t in f.axes[0].texts)
    r=run(gallery()["nve-lj"]);f=figure(r,step=1)
    np.testing.assert_allclose(f.axes[1].lines[2].get_ydata(),[t["E_eV"] for t in r["result"]["data"]["samples"]])

def test_frame_semantics_and_encoder_modes(tmp_path,monkeypatch):
    import shutil
    monkeypatch.setattr(shutil,"which",lambda _:None)
    r=run(gallery()["relax-pair"])
    with pytest.raises(Unsupported):video(r,tmp_path/"relax.mp4",view="relaxation",frames=3,width=320,height=240)
    mapping=json.loads((tmp_path/"relax.frames"/"mapping.json").read_text())
    assert [v["sample_index"] for v in mapping]==[sample_index(i,3,len(r["result"]["data"]["trace"])) for i in range(3)]
    assert all(v["physical_time_fs"] is None and v["view"]=="relaxation" for v in mapping)
    r=run(gallery()["fcc-cell"])
    with pytest.raises(Unsupported):video(r,tmp_path/"slice.mp4",view="slice",frames=3,width=320,height=240)
    mapping=json.loads((tmp_path/"slice.frames"/"mapping.json").read_text())
    assert [v["slice_fraction"] for v in mapping]==[0,.5,1] and all(v["sample_index"] is None for v in mapping)

def test_property_conditions_and_orientation(tmp_path):
    from aethermaterials.exchange import write_exchange,read_exchange
    p=PropertyRecord(quantity="elastic_stiffness",value=tuple(np.eye(6).ravel()),unit="Pa",status="USER_ASSUMED",source="teaching",frame="Cartesian",convention="engineering_voigt_xx_yy_zz_yz_xz_xy",orientation=((1,0,0),(0,1,0),(0,0,1)),valid_domain="small strain",temperature_K=293.15,pressure_Pa=101325)
    payload=p.model_dump(mode="json")
    write_exchange(tmp_path/"p.json","property",payload)
    assert read_exchange(tmp_path/"p.json")["payload"]==payload
    for bad in ({"orientation":[[1,0,0],[0,2,0],[0,0,1]]},{"convention":""},{"unit":"m"},{"temperature_K":None}):
        with pytest.raises(ValueError):PropertyRecord.model_validate({**payload,**bad})


def test_invalid_nve_request_rejected_before_publication():
    from aethermaterials.service import parse_experiment
    e=gallery()["nve-lj"].model_dump(mode="json")
    e["parameters"]["sample_stride"]=e["parameters"]["steps"]+1
    with pytest.raises(ValueError):parse_experiment(e)
