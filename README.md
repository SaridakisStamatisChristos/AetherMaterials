# AetherMaterials

**Local-first computational materials-science workstation | development preview 0.1.0**

Crystal geometry · Crystallography · Teaching diffraction · Small-strain elasticity · Generic atomistic simulation

![Architecture](docs/architecture.svg)

AetherMaterials uses NumPy, SciPy, ASE, spglib and Gemmi. Generic Lennard-Jones outputs and teaching scattering factors are **model results, not measured properties or material certification**. No mandatory GPU or external API.

## Start

Ubuntu: `bash install.sh` then `bash materials.sh serve --workspace workspace`.

Windows: `powershell -ExecutionPolicy Bypass -File .\install.ps1` then `.\materials.ps1 serve --workspace workspace`.

Open the local URL printed by Uvicorn. Pick a gallery experiment, create a project, edit its canonical JSON, save a revision and run. The browser presents the saved revision, not unsaved edits.

CLI example:

    aethermaterials new workspace/fcc --example fcc-cell
    aethermaterials run workspace/fcc --out fcc-run.json
    aethermaterials export fcc-run.json --format png --out fcc.png

Video export requires separately installed FFmpeg and ffprobe. The initial renderer supports camera orbit and sampled NVE positions.

## Evidence and scope

This branch is not a qualified v1.0. See the [complete A–L master specification](docs/MASTER_IMPLEMENTATION_HANDOFF.md) and [campaign evidence ledger](evidence/campaigns.json). All unobserved qualification gates remain open or unverified. No experimental validation is claimed.
