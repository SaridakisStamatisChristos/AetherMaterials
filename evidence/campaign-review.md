# Consolidated A–F implementation review

Original acceptance criteria remain authoritative in [master handoff](../docs/MASTER_IMPLEMENTATION_HANDOFF.md). This is an evidence ledger, not a declaration that all acceptance gates passed. Source paths named without directory are under `src/aethermaterials/` unless otherwise indicated.

Prior exact qualified source: `b6a3003984735aebf6ae8053d5bb6dc6bd1cf420`. [Native run 47567911936](https://github.com/SaridakisStamatisChristos/AetherMaterials/actions/runs/47567911936) passed 80 tests on all four native Python/OS combinations, zero skips/failures; artifacts independently downloaded and checked. [Scoped run 47567908162](https://github.com/SaridakisStamatisChristos/AetherMaterials/actions/runs/47567908162) passed. This release-candidate patch changes application code, so these results are historical, not certification of the new source. See [final acceptance ledger](campaigns.json) and [qualification record](qualification-2026-12-05.md).

| Gate | Implementation mapping | Evidence and limitations |
|---|---|---|
| A1 — Platform and dependency baseline | pyproject.toml; scripts/wheelhouse.py; scripts/qualify.py; .github/workflows/release.yml | Scoped Linux installation passed; four clean installed-wheel targets passed on prior SHA. |
| A2 — Structure and experiment contracts | models.py; service.py; contracts.py; units.py; tests/test_reference.py; tests/test_integration.py | 100 coordinate/reciprocal cases, finite strict scientific fields, unit fixtures. |
| A3 — Revision and artifact store | storage.py; tests/test_closure.py; tests/test_integration.py; tests/test_project_contract.py | Revision CAS, immutable hashes and arrays, archive round-trip, injected disk failure, orphan lock guard. |
| A4 — Common service and SDK | service.py; sdk.py; cli.py; tests/test_project_contract.py | Collection-aware CLI parity, typed method dispatch, unsupported method rejection. |
| A5 — Worker and evidence lifecycle | service.py; storage.py; web.py; tests/test_project_contract.py | Active cancellation, killed child, bounded payload, immutable terminal record; queued cancellation implemented. |
| B1 — Canonical lattice and crystal builders | crystals.py; models.py; tests/test_reference.py | Conventional/primitive builders, volume, density and lineage, reciprocal identity. |
| B2 — Periodic neighbors and geometric measurements | crystals.py; tests/test_reference.py; tests/test_scientific_contracts.py | Directed ASE image lists, 100 independent skew enumerations, deterministic ties and cutoff boundaries. |
| B3 — CIF import/export and symmetry | cifio.py; crystals.py; tests/test_reference.py; tests/test_closure.py | Gemmi import/export, original tokens, occupancy, inversion expansion, ideal space groups and bijections. |
| B4 — Reciprocal lattice and teaching diffraction | crystals.py; tests/test_reference.py | Reciprocal/plane geometry, extinctions, grouped raw unit-scatterer intensities. |
| B5 — Crystallographic assurance and examples | gallery.py; tests/test_scientific_contracts.py; tests/test_closure.py; tests/test_integration.py | Nine gallery cases, translation invariance, malformed CIF, tolerance changes. |
| C1 — Elastic tensor and stress kernel | elastic.py; tests/test_reference.py | Independent isotropic stress/energy, cubic stability, engineering shear. |
| C2 — Directional and aggregate elasticity | elastic.py; service.py; tests/test_reference.py; tests/test_scientific_contracts.py | Directional Young/shear and aggregates; 100 directional isotropic cases. |
| C3 — Mechanical experiment and deformation | elastic.py; service.py; scene.py; tests/test_reference.py; tests/test_scene.py | Hydrostatic/shear and unit stress, load path and physical deformation. |
| C4 — Property records and mechanics exchange | properties.py; models.py; units.py; exchange.py; tests/test_closure.py | Property status/source, unknown conditions, SI conversion and explicit convention. |
| C5 — Independent elasticity verification | elastic.py; tests/test_reference.py; tests/test_closure.py; tests/test_browser.py | Independent energy contraction, 100 seeded rotations, Kelvin eigenvalues and mechanics gallery. |
| D1 — Potential adapter and force/stress diagnostics | atomistic.py; tests/test_reference.py; tests/test_closure.py | Pair force/energy, smooth switch, momentum balance and periodic stress finite differences. |
| D2 — Fixed-cell relaxation | atomistic.py; tests/test_reference.py; tests/test_closure.py | ASE FIRE/BFGS, fixed sites and overlap guard, pair relaxation. |
| D3 — Energy-volume and bulk modulus laboratory | atomistic.py; tests/test_reference.py; tests/test_integration.py | Analytic quadratic EOS, offset invariance, physical LJ sweep with nonconverged status. |
| D4 — NVE dynamics and observables | atomistic.py; tests/test_reference.py; tests/test_scientific_contracts.py | Seeded replay, timestep refinement, independent SI Verlet, unwrapped MSD and species RDF. |
| D5 — Atomistic falsification and gallery | atomistic.py; gallery.py; tests/test_reference.py; tests/test_integration.py | All atomistic examples and analytic oracles; outputs explicitly generic model. |
| E1 — Interactive project and experiment editor | web.py; static/app.js; tests/test_browser.py | Real browser edit/run/reload/conflict/duplicate, validation and cancellation controls; no external assets. |
| E2 — Crystal and scientific visualization | scene.py; render.py; static/app.js; tests/test_scene.py; tests/test_browser.py | Real/reciprocal selection, occupancy markers, physical scene geometry and plots. |
| E3 — Publication and data exports | render.py; storage.py; tests/test_publication.py; tests/test_integration.py | SVG parse, PNG dimensions, NPZ typed arrays, frozen SVG, hash sidecars. |
| E4 — Animation timeline and MP4 | render.py; scene.py; tests/test_publication.py | Scoped short real MP4 and encoder/cancel failures; exact 150-frame 1080p qualification verified on prior SHA. |
| E5 — Complete examples and usability evidence | gallery.py; tests/test_integration.py; tests/test_browser.py; scripts/offline_smoke.py | 16 examples, real browser journeys and two viewports; four installed targets passed on prior SHA. |
| F1 — Native install and packaging closure | scripts/wheelhouse.py; scripts/qualify.py; docs/INSTALL.md; THIRD_PARTY_NOTICES.md | Native exact hash locks/SBOM and offline installs passed on prior SHA; owner approved Apache-2.0, new wheel pending. |
| F2 — Portable interfaces and ecosystem handoffs | exchange.py; properties.py; sdk.py; tests/test_closure.py; docs/INTERCHANGE.md | Neutral portable contract; no native neighboring API claims. |
| F3 — Integrated science and adversarial qualification | .github/workflows/release.yml; tests/; scripts/qualify.py | prior four-platform integrated matrix and full media passed. |
| F4 — Performance and reproducibility baseline | benchmarks/run.py; tests/test_browser.py; scripts/offline_smoke.py | Measured protocol implemented; prior raw benchmark and browser evidence checked, shared runners not stable baseline. |
| F5 — Initial release evidence and handoff | evidence/campaigns.json; evidence/campaign-review.md; evidence/refutations.md; README.md | Implementation reviewed; release remains unqualified until hard gates and owner license close. |

## Qualification boundaries

- Test counts include parameterized cases; the independent seeded property loops are not separate pytest test counts.
- Scientific assurance is restricted to the declared small-strain, unit-scatterer and generic Lennard-Jones domains. No real material property certification or physical XRD intensity claim.
- Native qualification runs are recorded against a commit, with raw results, wheel hashes, dependency inventory, evidence artifacts and actual video probe. Native runner OS does not imply a separately tested desktop machine.
- Offline smoke denies non-loopback Python socket connections/DNS, Chromium routes reject external assets, and installation is `--no-index`. This is application-level isolation, not a claim of OS-wide network sandboxing.
- Original-work Apache-2.0 approved by owner on 2026-12-05. No combined offline bundle is published; dependencies are obtained from upstream and local tools are separately installed. G–L remain OPEN. Owner authorized regular merge and v1.0 designation after successful closure.
