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
class ExchangeArtifact(Strict):
    path: Annotated[str,Field(min_length=1,max_length=512)]
    media_type: str
    sha256: Annotated[str,Field(pattern=r"^[a-f0-9]{64}$")]
    bytes: Annotated[int,Field(strict=True,ge=0,le=200*1024**2)]
    arrays: dict | None=None
    units: dict
class ExchangeEnvelope(Strict):
    schema_version: Literal["aether.exchange.v1"]="aether.exchange.v1"
    kind: Literal["structure","property","experiment","evidence"]
    producer: str
    producer_version: str
    run_id: str | None=None
    input_sha256: Annotated[str,Field(pattern=r"^[a-f0-9]{64}$")]
    status: Literal["OK","INVALID","UNSUPPORTED","NONCONVERGED","NUMERIC_FAILURE","RESOURCE_LIMIT","CANCELLED","PARTIAL","USER_ASSUMED","MEASURED_REPORTED","MODEL_COMPUTED","SYNTHETIC","UNKNOWN"]
    payload: dict
    hash: Annotated[str,Field(pattern=r"^[a-f0-9]{64}$")]
    artifacts: tuple[ExchangeArtifact,...]=()
    provenance: dict
    limitations: tuple[str,...]
def schemas():
    return {"structure-v1":Structure.model_json_schema(),"experiment-v1":Experiment.model_json_schema(),"project-v1":Project.model_json_schema(),"run-v1":RunManifest.model_json_schema(),"property-v1":PropertyRecord.model_json_schema(),"exchange-v1":ExchangeEnvelope.model_json_schema()}
