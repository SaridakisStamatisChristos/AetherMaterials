"""Property import/export without promotion of a model to measurement."""
import csv, json
from .models import PropertyRecord,Invalid
from .units import convert
from .storage import read,atomic,canonical

def si(record):
    r=PropertyRecord.model_validate(record)
    unit={"GPa":"Pa","eV/A^3":"Pa","J/m^3":"Pa"}.get(r.unit,r.unit)
    value=convert(r.value,r.unit,unit) if r.value is not None else None
    uncertainty=convert(r.uncertainty,r.unit,unit) if r.uncertainty is not None else None
    return PropertyRecord.model_validate({**r.model_dump(),"unit":unit,"value":value,"uncertainty":uncertainty})
def import_property(path):
    if str(path).lower().endswith(".json"):return PropertyRecord.model_validate(read(path))
    with open(path,encoding="utf-8",newline="") as f:
        rows=list(csv.DictReader(f))
    if len(rows)!=1:raise Invalid("expected one property CSV record")
    d={k:v for k,v in rows[0].items() if v not in (None,"")}
    for k in ("value","temperature_K","pressure_Pa","uncertainty"):
        if k in d:d[k]=json.loads(d[k])
    d.setdefault("value",None)
    return PropertyRecord.model_validate(d)
def export_property(record,path):
    atomic(path,canonical(si(record).model_dump(mode="json")))
