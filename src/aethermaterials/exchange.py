from .models import Structure,PropertyRecord,Invalid
from .service import Experiment
from .storage import canonical,digest,atomic,read

def write_exchange(path,kind,payload):
    packet={"schema_version":"1.0","kind":kind,"payload":payload,"hash":digest(payload)}
    validate(packet);atomic(path,canonical(packet));return packet
def validate(packet):
    from .contracts import ExchangeEnvelope
    ExchangeEnvelope.model_validate(packet)
    if set(packet)!={"schema_version","kind","payload","hash"} or digest(packet["payload"])!=packet["hash"]:raise Invalid("invalid exchange envelope")
    p=packet["payload"];k=packet["kind"]
    if k=="structure":Structure.model_validate(p)
    elif k=="property":PropertyRecord.model_validate(p)
    elif k=="experiment":Experiment.model_validate(p)
    elif k=="evidence":
        if not isinstance(p,dict) or not {"input_hash","status","environment"}<=p.keys():raise Invalid("invalid evidence")
    else:raise Invalid("unknown exchange kind")
    return packet
def read_exchange(path):return validate(read(path))


def adapter_capabilities():
    return {"neutral":{"structure":True,"property":True,"experiment":True,"evidence":True},"native":{"AetherMolecule":"UNSUPPORTED","AetherPhysics":"UNSUPPORTED","AetherThermo":"UNSUPPORTED","AetherElectromagnetics":"UNSUPPORTED","AetherScholar":"UNSUPPORTED"},"reason":"native consumer contracts not qualified"}
