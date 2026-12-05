"""Schema generation and run/exchange envelope definitions, tied to runtime models."""
from typing import Literal,Annotated,Any
from pydantic import Field,model_validator
from .models import Strict,Structure,PropertyRecord,Invalid
from .service import Experiment,Project
class RunManifest(Strict):
    schema_version: Literal["1.0"]="1.0"
    id: Annotated[str,Field(pattern=r"^[a-zA-Z0-9_.-]{1,128}$")]
    status: Literal["OK","INVALID","UNSUPPORTED","NONCONVERGED","NUMERIC_FAILURE","RESOURCE_LIMIT","CANCELLED","PARTIAL"]
    input_hash: Annotated[str,Field(pattern=r"^[a-f0-9]{64}$")] | None=None
    experiment: Experiment | None=None
    environment: dict | None=None
    started: float | None=None
    ended: float | None=None
    result: dict | None=None
    classification: Literal["MODEL_COMPUTED","DERIVED_STRUCTURE"] | None=None
    diagnostic: str | None=None
    constants: dict | None=None
    environment_hash: str | None=None
    unit_conventions: dict | None=None
    estimated_payload_bytes: int | None=None
    @model_validator(mode="after")
    def validate_result(self):
        if self.status=="OK" and (self.result is None or self.experiment is None or self.input_hash is None or self.environment is None):raise Invalid("successful manifest requires result, inputs and environment")
        if self.experiment is not None and self.input_hash is not None:
            from .storage import digest
            if digest(self.experiment.model_dump(mode="json"))!=self.input_hash:raise Invalid("experiment hash mismatch")
        if self.environment_hash is not None:
            from .storage import digest
            if digest(self.environment)!=self.environment_hash:raise Invalid("environment hash mismatch")
        return self
class ExchangeEnvelope(Strict):
    schema_version: Literal["1.0"]="1.0"
    kind: Literal["structure","property","experiment","evidence"]
    payload: dict
    hash: Annotated[str,Field(pattern=r"^[a-f0-9]{64}$")]
def schemas():
    return {"structure-v1":Structure.model_json_schema(),"experiment-v1":Experiment.model_json_schema(),"project-v1":Project.model_json_schema(),"run-v1":RunManifest.model_json_schema(),"property-v1":PropertyRecord.model_json_schema(),"exchange-v1":ExchangeEnvelope.model_json_schema()}
