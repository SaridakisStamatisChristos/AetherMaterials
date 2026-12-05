import sys,json
from pathlib import Path
from aethermaterials.contracts import schemas
target=Path(sys.argv[1] if len(sys.argv)>1 else "schemas");target.mkdir(parents=True,exist_ok=True)
for name,schema in schemas().items():
    (target/(name+".json")).write_text(json.dumps(schema,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
