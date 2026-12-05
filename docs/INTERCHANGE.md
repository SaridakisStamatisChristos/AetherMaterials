# Neutral interchange

Version 1.0 envelopes contain kind, payload, schema_version, and SHA-256 of canonical payload. Kinds: structure, property, experiment and evidence. Unknown schema versions, units and conventions are rejected. Numeric arrays in project archives use separate hashed NPZ and validated headers. Original CIF text is retained.

Native AetherMolecule, AetherPhysics, AetherThermo, AetherElectromagnetics and AetherScholar adapter availability has not been verified. This release offers neutral exchange only, and reports native consumers as unsupported instead of silently translating uncertain contracts. No neighboring repository changes.

Use `aethermaterials exchange RUN --kind structure --out structure.json`, or `aethermaterials.sdk.write_exchange`. Property records explicitly preserve status, source, frame, convention, valid domain, conditions, uncertainty and unknown reason. Converting units never changes classification.
