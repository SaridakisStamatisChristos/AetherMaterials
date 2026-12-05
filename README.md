# AetherMaterials

**Local-first computational materials-science workstation · A–F release candidate · 0.1.0**

![Architecture](docs/architecture.svg)

A scientific laboratory for crystallography, reciprocal geometry, teaching diffraction, linear elasticity, generic atomistic dynamics and publication. CPU-first; no mandatory Node, GPU, external API or runtime asset download.

| Laboratory | Implemented capabilities |
|---|---|
| Crystal | SC, BCC, FCC, diamond, rocksalt, HCP, primitive/conventional cells, diagonal supercells, periodic images, shells, Miller planes |
| Crystallography | CIF block import/export, occupancy, declared/detected symmetry, tolerance sweeps, operation mappings |
| Mechanics | Isotropic/cubic stiffness, engineering Voigt stress/strain, direction-dependent Young/shear modulus, aggregates, load paths |
| Atomistic | ASE LJ pair energy/forces/stress, fixed-cell relaxation, energy-volume fitting, seeded NVE, species RDF, unwrapped MSD |
| Workstation | 16 editable experiments, collections, revision recovery, bounded cancellable jobs, real/reciprocal scenes, linked charts/tables |
| Publishing | SVG, PNG, CSV, JSON, NPZ, actual H.264 MP4, numbered frames, checksummed manifests |

**Scientific scope:** generic Lennard-Jones simulations and teaching scattering factors are model results, not measured properties or material certification. Elasticity is small-strain linear elasticity. No physical X-ray intensity, yield strength, DFT or advanced G–L capability is implied.

## Start

Ubuntu: `bash install.sh` then `bash materials.sh serve --workspace workspace`.

Windows: `powershell -ExecutionPolicy Bypass -File .\install.ps1` then `.\materials.ps1 serve --workspace workspace`.

Open the local URL printed by Uvicorn. Pick a gallery experiment, create a project, edit its canonical JSON or numeric controls, save a revision and run. The browser presents the saved revision, not unsaved edits. FFmpeg and ffprobe are separately installed for video; core science does not require either.

```bash
aethermaterials new workspace/fcc --example fcc-cell
aethermaterials run workspace/fcc --out fcc-run.json
aethermaterials export fcc-run.json --format png --out fcc.png
```

## Verification and documentation

- [Installation and offline wheels](docs/INSTALL.md)
- [Scientific conventions](docs/SCIENCE.md)
- [Studio guide](docs/USER_GUIDE.md)
- [Neutral exchange](docs/INTERCHANGE.md)
- [Full A–L master handoff](docs/MASTER_IMPLEMENTATION_HANDOFF.md)
- [30-gate review and evidence](evidence/campaign-review.md)
- [Falsification log](evidence/refutations.md)
- [Native CI evidence](https://github.com/SaridakisStamatisChristos/AetherMaterials/actions/workflows/release.yml)

All A–F implementation areas have concrete code; acceptance and full native release qualification are tracked independently. This is not a qualified v1.0. G–L research expansion remains preserved and open. Original-code license selection requires owner approval (proposed Apache-2.0); see [third-party notices](THIRD_PARTY_NOTICES.md).
