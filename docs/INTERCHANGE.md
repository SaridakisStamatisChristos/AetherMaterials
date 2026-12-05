# Neutral interchange

The `aether.exchange.v1` envelope contains schema version, kind, producer/version, nullable run ID, original input SHA-256, terminal status, canonical payload and hash, artifact descriptors, provenance, and limitations. Structure, property, experiment and evidence kinds are validated against the shared scientific models. Consumers can supply expected units and physical frame to reject mismatches rather than silently convert. Artifact entries are relative to the envelope directory; byte size, SHA-256 and optional numeric NPZ descriptors are verified before use. Derived transfers should preserve the parent SHA-256. A standalone payload has no invented run ID.

`aethermaterials exchange RUN --kind structure --out structure.json` emits the frozen run lineage. `aethermaterials.sdk.read_exchange(path, expected_units={"length":"A"}, expected_frame="Cartesian row-cell A; fractional r=sA")` verifies an explicitly expected context. Property records preserve conditions, provenance, tensor convention and unknowns. No native consumer contract is claimed; adapter_capabilities() returns unsupported for all unqualified neighboring projects. Actual adapters remain K5.

Earlier development-only packets with schema_version 1.0 are rejected rather than silently reinterpreted.
