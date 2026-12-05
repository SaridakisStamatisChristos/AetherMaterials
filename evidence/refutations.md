# Falsification log

- F-001 (CI run 47559602621, job 145797566979): anisotropic rotation rejected stiffness after componentwise comparison of roundoff near small off-diagonal elements. Repair: verify normwise major symmetry to 64 machine epsilons, then symmetrize the derived tensor; retain existing independent energy/principal-stress tests, add Kelvin eigenvalue invariant. Reverification required on repaired revision.
- F-002: initial CIF importer retained only unstructured text and had quadratic coincidence grouping. Repair: token preservation, bounded KD-tree candidates and periodic metric filtering; inversion and occupancy fixture.
- F-003: initial trajectory persistence serialized all arrays in JSON and lacked portable recovery. Repair: hashed typed NPZ, archive manifest and revision recovery; fault injection and roundtrip.
- F-004: initial LJ overlap guard checked only initial positions. Repair: calculator guard during integration and relaxation; smooth cutoff and fixed-site fixtures.
- F-005: initial UI lacked linked data, revision recovery, media cancellation and scientific plot interaction. Repair: canonical scene endpoint, tables, plots, run history, comparison, and Playwright installed workflow.

- F-006 (CI 47560690676): integer coordinate input to mass-weighted MSD caused an in-place dtype cast error. Repair: convert input explicitly to finite float64 and validate shape; keep integer-coordinate fixture and exact analytic expected value.
- F-007 (CI 47560040919): pinned Playwright does not support Ubuntu 26.04, and FFmpeg absent on initial runner. Pin Ubuntu 24.04 LTS and provision encoder. Reverified in run 47560357182: 57 scientific/publication tests and 1 real Chromium test passed.

- F-008 (CI 47560872487): collection persistence was overwritten during integration. Restore collection-aware revision storage and retain project/CLI parity test. Reverified with F-006 and full browser conflict/duplicate path on CI 47560985941 (68+1 tests) and 47561491109 (69+1 tests).

- F-009 (native run 47561970747, Ubuntu 3.12): string predicate in Playwright triggered CSP eval prohibition. Repair test predicate as a function without enabling unsafe-eval.
- F-010 (same run, Windows 3.11 and 3.12): download timed out, followed by server navigation timeout; subprocess stdout was piped but not drained after startup, a plausible platform-specific pipe backpressure deadlock. Redirect server logs to file, retain diagnostics, separate explicit download action from preview. No timeout or security relaxation. Reverification required.

- Final artifact inspection (run 47567911936): peak-group highlighting did not propagate consistently, masked chart gaps could be connected, stale JSON key ordering could mislabel a result, and dark z-axis label lacked contrast. Repair browser selection/masking/identity, renderer labels, explicit animation views and direct ASE equivalence. Added final acceptance witnesses; requalification required.

- Native qualification 47569833556: Windows 3.11 and 3.12 each failed the new browser cancellation journey (terminal INVALID rather than CANCELLED); Ubuntu both green. The assertion omitted terminal diagnostics, so the exact invalid field is not established. Repair the fixture to save one coherent NVE request, independently verify its budget and saved parameters before dispatch, assert actual terminal cancellation and frozen input, and capture the full terminal diagnostic on failure. Move NVE control validation into the request schema and include preflight budget checks in live validation. No weakened terminal condition or increased timeout.
