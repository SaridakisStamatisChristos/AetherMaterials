# AGENTS.md — AetherMaterials

## Authority and source of truth
The Master Implementation Handoff is the requirements contract. Read the actual repository, current branch, history, local instructions and open evidence before editing. Work only in AetherMaterials unless explicitly authorized otherwise. Existing license and user work are protected. Do not publish, merge, delete branches, force-push or change licensing without authority. Do not claim execution or CI success without observed evidence.

## Mission
Build a local-first, offline, CPU-capable materials-science workstation on native Windows and Ubuntu. Implement A–F first, all 30 work packages, then G–L only when explicitly requested. Core-code-first: scientific kernel, contracts, tests, service and then real UI. Reuse ASE, spglib, Gemmi, NumPy/SciPy and mature optional backends. No mandatory GPU, Blender, paid API, cloud, account or runtime network access. No placeholder functions, fake data, synthetic screenshots presented as actual output, fabricated benchmark or weakened gate.

## Scientific invariants
Canonical atomistic units Å/eV/u/fs/K, continuum SI; every conversion explicit. Row cell A, r=sA, B=2π A^-T. Preserve stable site/image identity, occupancy, PBC and immutable input/output provenance. Skew-cell minimum image must not use componentwise rounding as a universal algorithm. Exclude only zero self neighbor; count periodic pair energies exactly once. Teaching diffraction is not calibrated XRD. Engineering Voigt order xx,yy,zz,yz,xz,xy with doubled shear strains; tensile-positive stress. Test stability, not just positive diagonals. Force equals negative Cartesian energy gradient, use declared cutoff model and explicit ASE time conversion. Keep wrapped/unwrapped trajectories distinct. Validate force/energy/temperature diagnostics and convergence; never label a generic potential as a measured property, classical potential as a DFT method, imaginary mode as stable, or a numerical result as certified real material performance.

## Engineering workflow
1. Inspect target and existing tests; reconstruct current scope and branch/head.
2. Select next open package whose prerequisites are available; record plan, requirement IDs and gates.
3. Implement small coherent slice, schema and tests; no arbitrary script imports or unbounded job allocations.
4. Execute scoped unit/reference/property/adversarial tests and capture exact commands, env, raw outputs and failures.
5. Independently validate mathematical results with formulas, enumeration or separately authored fixtures. A library calling itself is not independent validation.
6. Repair failing gates without changing acceptance thresholds after observing results; record failed witnesses and decisions.
7. Verify end-to-end CLI/SDK/browser equivalence and installed-wheel behavior; native CI before qualifying release.
8. Record evidence states VERIFIED/PARTIAL/UNVERIFIED/FAILED/N/A with reason; update the campaign checkpoint and handoff.

## Runtime and safety
Use typed strict schemas, finite inputs, explicit domains, versioned diagnostics. Never eval project expressions, load pickle, follow arbitrary filesystem paths or execute imported scripts. Bounds before allocation and parsing; no symlink or archive escape. Atomic revisions, expected-revision conflict, immutable result publication, explicit cancellation and partial states. Bind loopback only, validate Origin/Host and CSRF. Optional backends must not break core imports. Use pathlib and spawn-compatible workers, no platform-specific assumptions. No silently changed scientific method, hidden fallback or silent downcast. Missing values are null with reason, not zero. Preserve raw CIF bytes and transformations. Keep tests independent of working directory and network.

## Repository structure
Follow the documented src/aethermaterials layout: core does not depend on UI; adapters own translation, services own orchestration, storage owns persistence, render consumes immutable results. Package static assets and examples in wheel. All examples editable, executable and labeled analytic/model/synthetic/observed as appropriate. Add license and provenance for dependencies, data, fonts, potentials and binaries; no GPL bundle or incompatible license assumption. Keep evidence and docs synchronized with actual feature flags.

## Commands and gates
Use the actual repository commands after inspection. Intended interface: `python -m pytest`, `python -m aethermaterials doctor`, installed `aethermaterials validate PATH`, `aethermaterials run PATH --experiment ID`, `aethermaterials serve --workspace DIR`, `aethermaterials export RUN --format svg --out FILE`. Windows `install.ps1`/`materials.ps1`, Ubuntu `install.sh`/`materials.sh`. Provide precise commands in INSTALL.md. Use scoped tests per work package, core full suite and installed wheel on Python 3.11/3.12 Windows/Ubuntu at F3/F5; run optional matrix only for supported advanced features. FFmpeg gate actual frames/video/probe; no MP4 claim if unavailable. Record benchmark actual hardware, workload, precision and raw repeats; performance target is not measurement.

## Completion
F5 must account for A1–F5 and every applicable core requirement. L5 accounts for all 60. Do not mark a gate passed from source code presence or unexecuted tests. If blocked, deliver actual current result and explicit remaining gates. No industrial material qualification, SOTA claim, universal accuracy or experimental validation without independent evidence. Preserve prior evidence and regression cases; don't overwrite history. End each campaign with branch/head, work completed, tests and outcomes, remaining failures, next executable action and risk notes.
