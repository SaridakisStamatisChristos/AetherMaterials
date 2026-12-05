# Falsification log

- F-001 (CI run 47559602621, job 145797566979): anisotropic rotation rejected stiffness after componentwise comparison of roundoff near small off-diagonal elements. Repair: verify normwise major symmetry to 64 machine epsilons, then symmetrize the derived tensor; retain existing independent energy/principal-stress tests, add Kelvin eigenvalue invariant. Reverification required on repaired revision.
- F-002: initial CIF importer retained only unstructured text and had quadratic coincidence grouping. Repair: token preservation, bounded KD-tree candidates and periodic metric filtering; inversion and occupancy fixture.
- F-003: initial trajectory persistence serialized all arrays in JSON and lacked portable recovery. Repair: hashed typed NPZ, archive manifest and revision recovery; fault injection and roundtrip.
- F-004: initial LJ overlap guard checked only initial positions. Repair: calculator guard during integration and relaxation; smooth cutoff and fixed-site fixtures.
- F-005: initial UI lacked linked data, revision recovery, media cancellation and scientific plot interaction. Repair: canonical scene endpoint, tables, plots, run history, comparison, and Playwright installed workflow.
