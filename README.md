# AetherMaterials

**Computational materials science · local-first · offline CPU workstation**

![Architecture](docs/architecture.svg)

[![Native qualification](https://github.com/SaridakisStamatisChristos/AetherMaterials/actions/workflows/release.yml/badge.svg)](https://github.com/SaridakisStamatisChristos/AetherMaterials/actions/workflows/release.yml)
[![License](https://img.shields.io/badge/license-Apache--2.0-176b9b)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12-315c86)](pyproject.toml)

Explore crystal structures, crystallography, constitutive mechanics and atomistic dynamics using real numerical solvers and editable experiments. A single scientific service powers the browser, SDK and CLI. No mandatory GPU, account, cloud, Node or external runtime assets.

## Native qualification

![Measured performance on the prior four-target qualified source](docs/qualification-performance.svg)

The chart uses actual run [47567911936](https://github.com/SaridakisStamatisChristos/AetherMaterials/actions/runs/47567911936), not estimates. 80 tests passed on each of Ubuntu 24.04 / Windows Server 2022 × Python 3.11/3.12; all 16 examples and 150-frame H.264 media qualified. Version 1.0.0 source is a release candidate until its final qualification and acceptance ledger close.

**Real output:** the [Ubuntu qualification archive](https://github.com/SaridakisStamatisChristos/AetherMaterials/actions/runs/47567911936/artifacts/15952359168) contains `browser-studio.png`, `browser-figure.png`, `trajectory.mp4`, exact frame map, benchmarks, environment, JUnit and dependency evidence. These are captured from the running app, not illustrative mockups. [Full evidence record](evidence/qualification-2026-12-05.md).

## Six laboratories

| Laboratory | Capabilities |
|---|---|
| Crystal geometry | SC, BCC, FCC, diamond, rocksalt, HCP, primitive/conventional cells, diagonal supercells, skew-cell minimum images, periodic shells, Miller plane polygons |
| Crystallography | CIF import/export and occupational alternatives, declared/detected symmetry, spglib operation mappings, reciprocal space, teaching diffraction, raw/normalized intensities |
| Mechanical science | Stable isotropic/cubic stiffness, engineering Voigt stress/strain, directional Young/shear modulus, Voigt/Reuss/Hill, load paths, deformation and property records |
| Atomistic physics | ASE LJ pair energies, forces and stress, FIRE/BFGS fixed-cell relaxation, EOS, seeded NVE, species RDF, unwrapped MSD |
| Workstation | 16 editable experiments, collections, immutable revisions, recovery, bounded cancellable jobs, linked scene/plot/table selection, comparison, responsive local browser |
| Publication | SVG, PNG, CSV, JSON, typed NPZ, actual H.264 MP4, numbered frames, checksummed manifests; orbit, trajectory, relaxation, physical strain and presentation slice |

## Quick start

**Ubuntu**:

```bash
bash install.sh
bash materials.sh serve --workspace workspace
```

**Windows PowerShell**:

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
.\materials.ps1 serve --workspace workspace
```

Open the loopback URL printed by the server. Select a gallery experiment, create a project, edit the exact parameters, save a revision and run. The browser displays the frozen run, not an unsaved hypothetical result. FFmpeg and ffprobe are separately installed for video; core science does not require either.

```bash
aethermaterials doctor --json
aethermaterials gallery list
aethermaterials new workspace/fcc --example fcc-cell
aethermaterials run workspace/fcc --experiment primary --out fcc-run.json
aethermaterials export fcc-run.json --format png --out fcc.png
aethermaterials video fcc-run.json --view orbit --fps 30 --out fcc.mp4
```

Python SDK:

```python
from aethermaterials.sdk import crystal, neighbors, diffraction
s = crystal("fcc", 4.0, 29)
assert len(s.sites) == 4
edges = neighbors(s, 3.0)  # directed periodic images
pattern = diffraction(s, 1.5406, 90)
print(s.volume, len(edges), len(pattern["peaks"]))
```

## Scientific boundaries

Generic Lennard-Jones results are modeled, not measured properties. Teaching diffraction uses unit scattering amplitudes, not physical X-ray intensities. Mechanics is stable small-strain linear elasticity, not plasticity or material certification. Native neighboring Aether APIs are not claimed. Source distributions are Apache-2.0; independently installed scientific packages retain their own licenses.

## Documentation and future work

- [Installation and offline wheels](docs/INSTALL.md) · [Scientific conventions](docs/SCIENCE.md) · [Studio guide](docs/USER_GUIDE.md)
- [Neutral exchange contract](docs/INTERCHANGE.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)
- [Full A–L master handoff](docs/MASTER_IMPLEMENTATION_HANDOFF.md) · [30-gate review](evidence/campaign-review.md) · [Machine-readable ledger](evidence/campaigns.json) · [Falsification log](evidence/refutations.md)

G–L are preserved in full as future work: advanced crystallography/disorder, mechanics, defects, phase/phonon/external solvers and ecosystem/performance expansion. None is advertised as implemented. 
