# AetherMaterials — Master Implementation Handoff

**Wave III / 07 · Revision 1.0 · 2026-12-04**  
**Target:** https://github.com/SaridakisStamatisChristos/AetherMaterials  
**Predecessor:** AetherElectromagnetics. **Successor:** AetherBio.  
**Authority:** design and reference calculations only. No repository mutation, deployment or release authorized in this session. A–F = initial functional release; G–L = advanced research expansion. Exactly 60 work packages. All implementation gates start OPEN.

## 1. Product and delivery contract

AetherMaterials is a computational materials-science workstation for exploring the connection between atomic structure, symmetry, microscopic models and macroscopic mechanical properties. The user can construct a crystal, examine its reciprocal lattice and diffraction, calculate geometrical descriptors, interrogate a specified constitutive model, relax a lattice using an explicitly identified potential, run a small molecular-dynamics experiment and publish the resulting scientific evidence. The application is not a database of guessed material properties. The key distinction is between a structure, a model of that structure, a numerical result of that model and a real material measurement. Preserve these distinctions throughout the schema, calculation, presentation and export pipeline.

The initial release must be genuinely usable, with no paid API or external service, and operate on ordinary x86-64 CPU hardware on Windows and Ubuntu. The two-day engineering sprint is an ambitious planning assumption, not a reason to bypass scientific correctness. Reuse ASE, spglib and Gemmi rather than build general molecular dynamics or CIF parsers from nothing. Scope the initial release to ordered crystals for simulation, with partial occupancy supported only for inspection and the explicitly labeled teaching diffraction model. Core includes classical finite-cell NVE, simple relaxation, isotropic and cubic linear elasticity, exact lattice geometry, symmetry detection, elementary diffraction, independent reference verification, editable browser studio and publishing. Advanced disorder, large-scale dynamics, realistic potentials, phonons, phase thermodynamics, nonlinear mechanics and electronic-structure imports are staged later. No mandatory GPU, Blender, account or cloud. Offline means no runtime downloads; installation may use the Internet once or a separately prepared wheelhouse.

### 1.1 User journeys

1. Crystal laboratory: choose SC, BCC, FCC, diamond or rocksalt; edit lattice parameter and species; inspect primitive versus conventional cell, real and reciprocal axes, fractional coordinates, density and nearest shells. Make a supercell and explicitly track its parent site/image identifiers. Select a Miller plane, show parallel plane spacing, rotate the camera and export an annotated plate. No distances inferred from rendered pixels.
2. Crystallography: import a local CIF, choose a block, inspect occupancy, symmetry operators and lattice angles, retain uncertainties and original bytes; expand a bounded small-molecule/inorganic CIF asymmetric unit using explicit operations or resolved space group. Inspect discrepancy between declared and detected symmetry. Repeat detection over a tolerance sweep; retain transformations rather than replacing the original model. Export ordered CIF and neutral JSON, report format limitations.
3. Diffraction: choose a crystal, wavelength, maximum scattering angle and a named scattering approximation. Inspect allowed/absent reflections, stick spectrum, hkl families and selected planes. Render a broadened visual curve from computed sticks with a stated kernel. Distinguish the unit-scatterer teaching result from physical X-ray intensities. Advanced form factors, thermal factors, instrument profiles and comparison with measured patterns have separate gates.
4. Mechanical laboratory: enter Young modulus and Poisson ratio or a cubic stiffness triple with source and conditions. Apply a strain or stress state, compute elastic energy and principal values; plot directional Young modulus, shear and stress-strain paths. Compare Voigt/Reuss/Hill averages when admissible, display stability diagnostics. No conversion of arbitrary elasticity into yield strength or fracture predictions. The deforming crystal and strain magnification are clearly annotated.
5. Atomistic experiments: choose a generic LJ crystal or an isolated pair with a specified potential, cutoff and mass. Evaluate energy/forces/stress with provenance, relax fixed-cell coordinates, sample a volume sweep, run a seeded NVE trajectory and inspect kinetic/potential/total energy, temperature and pair-distance data. A generic model labeled with an element for mass or rendering does not imply a validated elemental potential. Inspect drift under timestep refinement, compare candidate runs and export all numerical arrays.
6. Research and publishing: duplicate examples, change one parameter, compare immutable results, save an experiment collection, export diagrams, tables, SVG/PNG, data, frames and MP4. Create an evidence packet for a paper or a property-transfer packet for another Aether engine. Preserve unknown property values as unknown; a successful model run is not an experimental validation. Failed and cancelled runs may retain inspectable partial traces but cannot appear qualified.

### 1.2 Requirements and gates

| ID | Hard requirement | Owners | Evidence required |
|---|---|---|---|
| R01 | Native Windows/Ubuntu, CPU offline, no mandatory cloud or GPU | A1,F1,F3 | Installed-wheel clean-platform network-denied workflows |
| R02 | Typed structures, units, stable IDs, provenance, immutable runs | A2,A3,A5 | Schema and migration tests, hash/replay and failure tests |
| R03 | Crystal construction, CIF, symmetry, reciprocal lattice, diffraction | B1–B5 | Analytic geometry, independent parser fixtures, extinctions and tolerance tests |
| R04 | Elasticity and bounded mechanical calculations | C1–C5 | Analytic tensors, energy and rotations, stability counterexamples |
| R05 | Atomistic energies, relaxation, EOS, NVE and diagnostics | D1–D5 | Analytic force derivatives, image enumeration, timestep convergence and conservation |
| R06 | Real interactive editor, experiment gallery, comparisons | E1,E2,E5 | Browser tests exercising actual calculation, revision handling, replay |
| R07 | Scientific SVG/PNG/data/frames/MP4 publishing | E3,E4 | Semantic inspection of plots and frame indices, video probe |
| R08 | Shared Python SDK/CLI and portable exchange | A4,F2 | Wheel-installed parity and validated exchange fixtures |
| R09 | Independent numerical assurance, adversarial/property tests | B5,C5,D5,F3,F5 | Independent formulas and finite differences; falsification register |
| R10 | Performance, licensing, provenance, reproducibility | A1,F1,F4,F5 | Pinned dependency inventory, raw timings, evidence tied to revision |
| R11 | Advanced capabilities individually gated | G–L | Scientific and native-platform qualification per backend |
| R12 | Integration without duplication | F2,K,L | Neutral interchange and actual adapters tested where accessible |

Evidence states OPEN, VERIFIED, PARTIAL, UNVERIFIED, FAILED, N/A (with rationale). No feature is verified merely because its file exists. A successful external solver exit does not validate scientific assumptions. All release/benchmark/backend/application claims remain UNVERIFIED at handoff; appendix reference checks establish only expected values and selected numerical behavior. No experimental result or real materials certification is claimed. Independent methods must not share the production transformation implementation; use formulas, enumeration and separately authored fixtures. Do not equate multiple aliases of ASE with independent providers.

### 1.3 Non-goals, assumptions and decision register

Non-goals: industrial qualification, materials certification, manufacturing recipes, prediction of undisclosed proprietary alloy properties, universal potential generation, DFT implementation, general CAD/FEA, full molecular chemistry, arbitrary reactive force fields, radiation-damage certification, large-scale plasticity/fracture, medical device validation, automated procurement, mandatory materials databases. Core excludes magnetic symmetry, aperiodic crystals, disordered atomistic MD, stress-controlled plasticity, general anisotropic fitting, full XRD refinement, charged electrostatic force fields, reactive simulation, NPT, electronic structure and GPU. Advanced scope is finite and individually tested; even a qualified solver is not an experimentally qualified material. Avoid high-stakes material selection claims.

Assumptions: A01 Python 3.11/3.12 x86-64 on native Windows and Ubuntu, to be verified against pinned wheels. A02 local browser served on loopback; static assets bundled, no Node runtime. A03 float64 CPU reference, no bitwise portability promise for floating solvers across builds. A04 all cells are explicit, 3D Cartesian geometry, right-handed full rank for periodic crystals; isolated clusters use separate nonperiodic mode. A05 data are synthetic or user-supplied, no internet database automatically queried. A06 FFmpeg/ffprobe optional for computations but required for full MP4 qualification. A07 initial mechanics is small strain, positive-definite stable elasticity; no extrapolation to failure. A08 optional backend installation is explicit and unavailable backends report UNSUPPORTED, never silently substitute. A09 repository license is to be selected by owner; default proposal Apache-2.0 for original work subject to dependency review. A10 native cross-project APIs are provisional until inspected. Invalidate design if supported platform wheel set or actual repo contracts differ.

## 2. Reuse and ecosystem responsibilities

Repository observations obtained by read-only GitHub connector on 2026-12-04 (README blobs, not commits or observed CI):

| Repository | Observation / boundary |
|---|---|
| [AetherMathStudio](https://github.com/SaridakisStamatisChristos/AetherMathStudio) | README blob `94fe02105a8894d8d263d6b2aa25d944de7a403c`: mathematical scenes, linear algebra, geometry/topology, PDE, publication/animation. Materials owns physically parameterized crystal, tensor and potential semantics, not generic plots or numerical mathematics. |
| [AetherScholar](https://github.com/SaridakisStamatisChristos/Aetherscholar-) | README blob `cc6fcabb87811499c070bb6acc12594899ddab4d`: structured evidence, exact source spans, local evidence dossier, exports. Scholar owns citation/source verification; Materials owns physical calculations and property validity records. |
| AetherMaterials, AetherMolecule, AetherPhysics, AetherQuantum, AetherGeometry, AetherGrid | README requests returned 404; not proof of repository nonexistence. All proposed native adapters remain unverified. |

AetherMolecule owns molecular identities, bonds, isolated molecular chemistry and conformational data; Materials owns periodic structures, reciprocal lattice, defects and bulk/solid properties. AetherPhysics owns generic rigid-body and particle dynamics and continuum physics; Materials owns potential-dependent atomistic state, elastic constitutive law and validation. ASE owns reusable integration and calculators. AetherQuantum owns wavefunctions and quantum educational or computational methods; Materials accepts electronic-structure results only with method, pseudopotential, k-mesh, spin and energy conventions. Do not infer a bandgap from a classical potential. AetherGeometry owns generic mesh/topology/spatial geometry; Materials supplies periodic images and lattice constraints. AetherThermo owns macroscopic energy balances and fluid thermodynamics; Materials supplies solid property tables with conditions and uncertainty, not universal temperature-dependent models. AetherElectromagnetics owns field simulation; Materials supplies selected measured or explicitly modeled tensors with frequency/temperature. AetherStatistics owns inference, Materials supplies raw observations and uncertainty metadata. AetherOptimization owns reusable optimizers, Materials exposes objective/residual/constraints only within declared model validity. AetherGrid owns tabular workflows and orchestration. AetherNumerics will own common numerical infrastructure; no mandatory dependency on a not-yet-built engine. No neighboring project is modified by this specification or required for core operation.

### 2.1 Stack and reuse decisions

| Candidate | Decision |
|---|---|
| NumPy/SciPy | Required: array, linalg, fits, eigensolvers. Reuse vetted algorithms; implement small transparent analytic tensor/reciprocal calculations. |
| ASE | Required for ordered atomistic structures, neighbor list, LJ calculator, relaxation and NVE [S1,S2,S3]. LGPL dependency: separately installed, preserve notices, verify exact version/license and redistribution obligations. No vendoring or copying ASE source. |
| spglib | Required for symmetry detection and standardization, with explicit symprec/angle tolerance, mapping provenance and independent operation checks [S4]. |
| Gemmi | Required for bounded CIF syntax and symmetry handling; verify exact installed APIs and license [S5]. Never use an unsafe ad-hoc expression interpreter for symops. |
| Matplotlib/Pillow | CPU canonical figures and deterministic frame rendering. Browser SVG/Canvas for editing and bounded orthographic projection; no mandatory WebGL. |
| FastAPI/Uvicorn/Pydantic | Local typed service, strict input validation, vendored static assets; single process control with bounded worker process. |
| pymatgen | Advanced physical diffraction/form factors, crystal analysis and phase diagram imports [S6]; core avoids heavy optional stack and different conventions. |
| LAMMPS | Advanced user-installed process adapter for mature MD [S7,S8]. GPLv2, no automatic bundling; input files generated from typed allowlist, no imported arbitrary scripts. |
| phonopy | Advanced force-displacement/phonon engine [S9,S10]. Preserve force units, primitive mapping, signed imaginary-mode representation. |
| scikit-fem, meshio | Advanced small-strain mechanics; verify pinned wheel and license, no custom general finite-element engine. |
| pycalphad | Candidate for CALPHAD optional integration only if user supplies licensed database and explicit model validity. Not required, not part of baseline claim. |
| OVITO, VESTA, ParaView, Atomsk, Materials Studio, commercial FEA | Mature neighboring apps; complement rather than reproduce full atomistic analysis, crystal refinement or certified industrial simulation. No mandatory nonfree application. |
| Quantum ESPRESSO/GPAW | External DFT workflows, optional input/result exchange in K; no required installation, no pseudopotential auto-fetch or claims of DFT capability without a real qualified run. |
| Numba/CuPy | Only after profiling L; optional, reference CPU remains; no GPU substitution or float32 silent downcast. |

Decision D01: canonical native structure representation independent of ASE serialization; strict mapping to ASE and back. D02: teaching diffraction is unit scattering amplitude and clearly named, physical powder diffraction later; avoid false experimental peaks. D03: separate scalar/elastic property inputs from predicted atomistic outputs and measured observations. D04: use ASE calculator and velocity Verlet rather than bespoke full MD, with independent analytic small-domain oracles. D05: use exact integer lattice transformations and explicit site lineage; preserve original CIF even when standardized. D06: independent process boundaries for external GPL software, subject to license review, not a blanket legal exemption. D07: restrict initial cell and simulation budgets. D08: no unrestricted external executable from a project; explicit local administrator-configured executable path only. D09: core uses local browser and CPU renderer to avoid mandatory GPU. D10: no native ecosystem compatibility assumed from naming.

### 2.2 References and evidence status

Documentation consulted 2026-12-04: [S1 ASE overview](https://ase.gitlab.io/ase/), [S2 ASE neighbor list](https://ase.gitlab.io/ase/ase/neighborlist.html), [S3 ASE calculators](https://ase.gitlab.io/ase/ase/calculators/others.html), [S4 spglib conventions](https://spglib.readthedocs.io/en/stable/definition.html), [S6 pymatgen diffraction](https://pymatgen.org/pymatgen.analysis.diffraction.html), [S7 LAMMPS units](https://docs.lammps.org/units.html), [S8 LAMMPS license](https://docs.lammps.org/stable/Intro_opensource.html), [S9 phonopy formulations](https://phonopy.github.io/phonopy/formulation.html), [S10 phonopy LAMMPS workflow](https://phonopy.github.io/phonopy/lammps.html). S5 Gemmi documentation entrypoint: https://gemmi.readthedocs.io/ (implementation must confirm exact pinned CIF API, not treated as verified here). Further references for implementer review: Kittel, *Introduction to Solid State Physics*; Nye, *Physical Properties of Crystals*; Allen and Tildesley, *Computer Simulation of Liquids*; Born and Huang, *Dynamical Theory of Crystal Lattices*; International Tables for Crystallography (licensed content not embedded). Source documentation supports selection, not runtime compatibility. Pin exact library versions and source URLs at implementation. Do not copy commercial databases or tabulated form factors without a compatible license.

## 3. Scientific foundations and numerical contracts

### 3.1 Units, geometry, identity and domain

Canonical atomistic quantities use Å, eV, atomic mass unit (u), fs, K, eV/Å, eV/Å³, with explicit typed units. Continuum quantities use SI (Pa, m, J/m³), canonical conversion constants recorded. 1 Å=10^-10 m, 1 eV=1.602176634e-19 J, 1 eV/Å³=160.2176634 GPa, 1 u uses named CODATA mass constant (fixture 1.66053906660e-27 kg; not exact), k_B=1.380649e-23 J/K exactly. Mass density = sum mass_u × u / (abs(det A) × 10^-30 m³), includes occupancy weights for average crystallographic density only. Never confuse atomic mass with molar mass when calculating dynamics. ASE time units differ from fs; adapters convert using `ase.units.fs`, velocity and momentum explicitly, and test actual units. No unlabeled reduced units; optional LJ reduced units require sigma, epsilon, mass and tau=sigma sqrt(m/epsilon). Stress tensile-positive; hydrostatic pressure = -tr(sigma)/3. Distinguish static configurational and kinetic/total MD stress. Do not compare ASE stress with LAMMPS pressure tensor until sign and unit mapping verified.

Use row-vector cell A with rows a,b,c; row fractional s and Cartesian r=s A. Require finite values, det A>0 and bounded condition number (initial target <=10^8), minimum lattice lengths >0; forbid silently transposing or handedness flipping. For partial PBC, axes flags define which integer translations are allowed. Periodic crystals must have positive full cell volume; isolated model has optional bounding display box, volume-dependent bulk properties unsupported. Coordinates can be outside [0,1); canonical wrapping on periodic axes only, preserving unwrapped position/image for trajectories. Round-trip comparisons use Cartesian distances and exact integer image IDs where available. Positions are not identities. Stable site UUID or canonical ASCII ID, parent structure hash, parent site and lattice image for copies. Distinct sites at coincident coordinates allowed only as explicitly declared occupational alternatives for crystallography, never dynamics. Composition sums occupancies of species; vacancy occupancy remains unfilled rather than assigned a ghost atom. Core accepts ordinary Z=1..118 and explicit positive isotopic masses; oxidation state is annotation, not an automatically assigned force-field charge. All occupancy finite in (0,1], grouped alternatives total <=1 within 1e-8. Reject impossible density rather than return infinity.

### 3.2 Periodic images and neighbor semantics

A directed neighbor image is `(i,j,n)` with n integer triple, displacement `(s_j-s_i+n)A`; reverse `(j,i,-n)` is distinct. Exclude (i,i,0) but allow nonzero self-image neighbors. Use ASE neighbor list with explicit cutoff and convert indices back to IDs. For pair energy under full periodic sum count directed tuples with factor 1/2, or canonicalize unordered image pairs; never both. Brute-force oracle enumerate bounds using inverse A: if ||d||<=r, each component of fractional d A^-1 bounded by r ||column(A^-1)||, which gives finite integer bounds even in skew cells. Componentwise wrapping into [-0.5,0.5) is not minimum image in general. Minimum image is minimizer over allowed translations; ties resolved lexicographically for deterministic display and all tied images returned when scientific shell multiplicity requires them. Use exact image enumeration for tiny fixtures, production ASE for neighbor search. If backend assumes unique minimum image, require cutoff < half shortest nonzero periodic translation or use full image summation explicitly. Resource cap on total images and neighbors; dense clusters or near-singular cells fail clearly. At cutoff boundary declare <= or < per algorithm, test `nextafter` values, don't invent tolerance inclusion. Neighbor counts for SC/BCC/FCC first shells 6/8/12 in conventional ideal cells, diamond 4. Neighbor relation is not proof of chemical bond. Renderer may show selected distance edges, labeled with cutoff.

### 3.3 Crystal construction and symmetry

Conventional bases: SC (0,0,0); BCC adds (1/2,1/2,1/2); FCC (0,0,0),(0,1/2,1/2),(1/2,0,1/2),(1/2,1/2,0); diamond FCC plus each site shifted (1/4,1/4,1/4); rocksalt two FCC sublattices with second shifted (1/2,0,0). Generate hexagonal HCP with a,b at 120°, c perpendicular and two-site basis (0,0,0),(2/3,1/3,1/2); ideal c/a=sqrt(8/3). Use distinct conventional versus primitive labels; primitive FCC volume a³/4, BCC a³/2. For supercell A'=M A, integer M det>0, N'=N det M for ordered full PBC. A–F implement positive diagonal repetitions only; G general integer matrix via ASE, verify count, volume, mapping and translations. Primitive/standard cell may reorder sites; mapping records one-to-many and transformations, not an overwrite. Use spglib with types derived from exact species/mass policy (mass optional symmetry distinction declared), fractional positions, symprec Å, angle tolerance degrees, operation rotation matrices and translations in declared coordinate conventions. Detect symmetry only for ordered full periodic cells in core, partial occupancy returns unsupported or later explicit averaged model. Verify each operation permutes same-type atoms within Cartesian tolerance with bijective mapping, no matching across duplicate sites; group closure modulo integer translations for bounded fixtures. Symmetry is tolerance-dependent, not a proof of the true crystal space group. Preserve declared CIF Hall/HM and detected values separately. Record spglib setting and origin shift; verify inverse mapping using documented convention rather than guess.

### 3.4 Reciprocal lattice, planes and diffraction

Reciprocal row B=2π A^-T, so A B^T=2πI. For integer row h=(h,k,l)≠0, G=hB and d=2π/||G||. In cubic cell d=a/sqrt(h²+k²+l²). Plane family s·h=m with integer m; render intersections with cell using explicit polygon clipping and handle edge/vertex degeneracy. Direction [uvw] is u a+v b+w c; equals plane normal only in special metrics. Angle between planes from G vectors; between directions from Cartesian vectors. No normalize to unit cell without explicit physical scale. Bragg nλ=2d sinθ; enumerate first order across hkl (higher orders represented by multiples). Display 2θ degrees, λ Å, invalid sinθ>1 excluded. For finite angle max use reciprocal metric bound |h_i|<=Gmax ||a_i||/(2π), with Gmax=4π sinθmax/λ. Bound enumeration before allocating. Teaching structure factor F_h=sum_j occ_j w_j exp(2π i h·s_j), w_j=1 in unit scatterer mode (or explicitly supplied constant species weights in later optional teaching mode). I=|F|², hkl grouped by angle using deterministic complete-span tolerance and report constituent vectors; multiplicity from enumerated reciprocal vectors, not multiplied again. Friedel pairs counted as separate reciprocal vectors for sum. No Lorentz/polarization, absorption, form factors, texture or thermal attenuation in initial model. Normalize only for display and retain raw intensity; zero pattern remains zero. SC allows all integer families, BCC h+k+l even, FCC all same parity, diamond additional extinctions for even sum not divisible by 4. Rocksalt basis cancellation depends on weights, do not claim identical intensity across unlike atoms. In advanced XRD use explicit radiation, form factor source, Debye-Waller B in Å² or U tensor, instrument geometry, background and broadening; compare observed intensities only with declared uncertainties and model limitations. Do not derive structure uniqueness from peak match.

### 3.5 Linear elasticity and tensor convention

Small strain ε=(grad u+grad u^T)/2; tensile-positive σ=C:ε. Voigt ordering `[xx,yy,zz,yz,xz,xy]`, engineering strain vector `[εxx,εyy,εzz,2εyz,2εxz,2εxy]`, stress vector `[σxx,σyy,σzz,σyz,σxz,σxy]`. Energy density W=1/2 e^T C e=1/2 σ:ε (Pa=J/m³). Constitutive C symmetric; stable elastic energy requires positive definite (not merely diagonal positive), test eigenvalues with scale-aware threshold and condition number. For isotropic E>0 and -1<ν<1/2, μ=E/[2(1+ν)], λ=Eν/[(1+ν)(1-2ν)], K=E/[3(1-2ν)], Cii=λ+2μ for normal components, Cij=λ, shear diagonal μ. Reject endpoints and ill-conditioned range, never clip ν. Cubic C11,C12,C44, stability C11-C12>0, C11+2C12>0, C44>0; C11>0 alone insufficient. K=(C11+2C12)/3, G_V=(C11-C12+3C44)/5, G_R=5(C11-C12)C44/[4C44+3(C11-C12)], G_H=(G_V+G_R)/2; E_H=9KG_H/(3K+G_H), ν_H=(3K-2G_H)/[2(3K+G_H)], Zener ratio 2C44/(C11-C12). These are aggregate estimates, not measured polycrystal values. Compliance solve rather than inverse when possible; directional E(n)=1/(n_i n_j S_ijkl n_k n_l); safer implementation impose unit uniaxial stress n⊗n, solve engineering strain, then compute n^T ε n. For cubic [100]/[110]/[111] verify analytically. Tensor rotation must use full fourth-order form or correct Kelvin conversion; naïve 6×6 rotation is wrong. Invariants tr σ, von Mises sqrt(3/2 s:s), eigenvalues; hydrostatic stress yields zero von Mises, not zero normal stress. Strain input norm <=0.02 core unless explicitly marked model extrapolation and non-qualified. Deformation r'=r F^T for Cartesian row vectors, A'=A F^T. Apply F=I+grad u with det>0; visualization magnification separate from computed geometry. Uniaxial stress condition requires lateral stresses zero; uniaxial strain is different. No plasticity, fracture, yield or fatigue in core.

### 3.6 Pair potential, forces, stress, relaxation

Lennard-Jones U(r)=4ε[(σ/r)^12-(σ/r)^6], r>0; minimum r_m=2^(1/6)σ, U=-ε, curvature U''(r_m)=72ε/r_m². For d=r_j-r_i+image, force on i = U'(r) d/r, derivative 24ε[(σ/r)^6-2(σ/r)^12]/r; force on j opposite. At small r reject overlap under defined min distance before overflow; no clipping or arbitrary capped repulsion. Use ASE LJ with explicit epsilon, sigma, rc, smooth and ro; shifted-energy cutoff U-U(rc) for r<rc has continuous energy but force jump. Smooth ASE mode has a distinct formula; use documented pinned implementation and finite difference near switch, distinguish smooth from force-shifted. Do not compare different cutoff models as if identical. For isolated analytic pair test compare shifted energy and unshifted derivative, not unshifted minimum energy. Periodic cell configurational tensile stress = (1/V)∂U/∂ε under homogeneous infinitesimal deformation with fractional coordinates fixed; for each unordered image pair contribution U'(r) d⊗d/(Vr). Verify central finite differences using engineering shear convention and unit conversion. For a finite isolated model stress/pressure unsupported unless a volume convention explicitly defined. Translation and rotation invariance, momentum conservation and force derivative checks required; net force alone insufficient. ASE result may include kinetic stress only by explicit option. Never infer measured elastic properties from arbitrary LJ parameters.

Core fixed-cell relaxation via ASE FIRE or BFGS selected explicitly; report initial/final energy, max norm of unconstrained atom forces, iteration limit, convergence threshold eV/Å, constraints and observed accepted geometry sequence. Recompute final forces outside optimizer; if force tolerance fails, NONCONVERGED even if optimizer success. No global optimum claim. Detect optimizer divergence, overlapping atoms and nonfinite forces, preserve valid previous step as partial. No implicit atom deletion. For fully periodic relaxation fixed volume and cell in core, only positions change. EOS volume sweep scales A and Cartesian positions consistently at fixed fractional coordinates; optionally relax internal sites per volume with same method/budget. Fit energy per cell vs cell volume, or per atom consistently, never mix. For initial release fit a local quadratic around a bracketed minimum E(V)=E0+ (B0/(2V0))(V-V0)^2, B0=V0 E''(V0); require >=5 distinct positive volumes, convex fit and minimum strictly inside sampled interval, report residuals and condition. Advanced Birch–Murnaghan fitting with model comparison; B0 is model/temperature dependent, not guaranteed measured bulk modulus. Do not extrapolate a fit beyond sample range as a physical EOS.

### 3.7 Dynamics and statistical observables

NVE velocity Verlet: v_(n+1/2)=v_n+dt F_n/(2m), r_(n+1)=r_n+dt v_(n+1/2), F_(n+1)=F(r_(n+1)), v_(n+1)=v_(n+1/2)+dt F_(n+1)/(2m). Use ASE unit conversion; reject dt<=0 or too large for documented fixture guard; stability/accuracy depend on potential and motion, no universal safe dt. Initial velocities from NumPy Generator PCG64 with seed stored, Cartesian variance k_BT/m in consistent units; optional COM removal explicit. For unconstrained N particles 3N DOF, COM removed 3N-3 (N>=2), other constraints require explicit DOF calculation, core only fixed atom constraints for relaxation not MD. T=2K/(f k_B), not thermodynamic equilibrium proof. Optional exact rescaling to target T after COM removal explicitly changes distribution; do not silently rescale. NVE does not thermostat; temperature fluctuates. Total E=K+U, drift metric max |E(t)-E(0)| / max(|E0|, sum |U_initial|+K_initial, n ε scale floor) with denominator recorded; additionally fit slope vs time and report absolute eV/atom. Compare equal physical duration at dt and dt/2, no claims of monotonic error for arbitrary systems. Zero denominator, divergence, energy discontinuity at cutoff explicit. Record wrapped fractional and unwrapped Cartesian positions (images), velocities and sample steps. Do not linearly interpolate a periodic crossing via wrapped coordinates. RDF g(r) for homogeneous 3D full PBC with unique image distance and shells within half shortest translation: directed distinct-particle counts per frame divided by N(N-1)/V times shell volume for single species, or N_A N_B/V for distinct species (same-species excludes self). No self-image counts in RDF under this regime, no use of full sum neighbor count. Report raw counts and normalization; small crystals show shell spikes, not bulk liquid estimates. MSD mean of squared unwrapped displacement relative to selected origin, optional COM subtraction labeled; diffusion slope only later with regime/uncertainty. Finite-time trajectory is not an ensemble average. Seed, initial velocities, potential, constraints, timestep, sampled step indices and environment required for replay.

### 3.8 Advanced science boundaries

Phonons: finite-displacement forces F=-Φu, central difference, dynamical matrix D(q)=M^-1/2 Φ(q) M^-1/2 with phase convention recorded; eigenvalues ω², negative significant eigenvalues indicate imaginary modes not absolute-valued stable frequencies. Acoustic sum rule checks and any correction reported separately. Frequency f=ω/(2π), units THz, eigenvector phase arbitrary and degenerate subspace comparison via projector. Quasiharmonic free energy only for stable spectrum with Γ zero handling and documented integration; imaginary modes block normal harmonic thermodynamics. Elastic fitting uses symmetric strains ±δ and stress increments with residual/prestress convention, relaxed versus clamped-ion separated. Finite strain requires a consistent conjugate pair (e.g. Green–Lagrange E and second Piola–Kirchhoff S), not a direct extension of small-strain C. Defect formation E_def-E_bulk-Σ_i Δn_i μ_i, composition, charge state (neutral only for proposed initial defect study), finite-size and reference reservoir. Surface excess (E_slab-N e_bulk)/(2A) only two equivalent surfaces; asymmetric slabs cannot divide by two without additional assumptions. Phase stability: convex hull of comparable formation energies per atom, same reference model/conditions, composition constraints; above hull nonnegative within tolerance, not kinetic accessibility or temperature stability. All advanced claims carry model applicability, no unsupported predictions of real performance.

## 4. Architecture and implementation interfaces

Use a modular monolith, not microservices. Browser, CLI and SDK call the same application service. A pure scientific core has no web or filesystem dependencies except read-only explicitly injected assets. The persistence layer performs atomic revision commits, input validation before writes, hash checks, bounded parsing and recovery. The worker process takes an immutable validated request and an allowlisted task ID; no serialization of executable Python or arbitrary project-supplied imports. CPU jobs use a bounded queue and explicit per-job resource estimates. Cancellation is cooperative at step boundaries or by terminating only the owned child; never leave partial output in a final result path. Large numerical arrays live outside JSON, with explicit shape/dtype, byte order, units and mask. All visualization uses result objects, not a second physics engine in JavaScript. No server listens outside loopback by default.

```mermaid
flowchart TD
  U[Browser studio] --> API[Local application API]
  C[CLI] --> S[Shared service]
  P[Python SDK] --> S
  API --> S
  S --> V[Validated immutable request]
  V --> K[Scientific kernel]
  K --> L[Crystal / diffraction / elasticity]
  K --> A[ASE / spglib / Gemmi adapters]
  K --> J[Bounded simulation worker]
  J --> A
  S --> R[Revision and run store]
  L --> R
  J --> R
  R --> Q[Diagnostics and independent checks]
  R --> E[Canonical figures and export]
  R --> X[Neutral ecosystem packets]
```

### 4.1 Repository topology and ownership

```text
AetherMaterials/
  README.md LICENSE NOTICE THIRD_PARTY_NOTICES.md CITATION.cff
  AGENTS.md CLAUDE.md pyproject.toml constraints/
  install.ps1 install.sh materials.ps1 materials.sh
  src/aethermaterials/
    __init__.py __main__.py cli.py sdk.py errors.py units.py
    models/{structure,experiment,property,run,exchange}.py
    core/{lattice,periodic,crystals,diffraction,elasticity,tensors}.py
    adapters/{ase_adapter,spglib_adapter,gemmi_adapter,registry}.py
    atomistic/{potential,relax,eos,dynamics,observables}.py
    services/{projects,experiments,jobs,compare,exchange}.py
    storage/{canonical,manifest,atomic,paths,migrations}.py
    render/{scene,projection,crystal,plots,frames,video}.py
    web/{app,routes,static/index.html,static/app.js,static/style.css}
    examples/                     # packaged actual editable project inputs
    research/                     # G–L, imported lazily, no stub capability
  schemas/{project-v1,structure-v1,experiment-v1,run-v1,exchange-v1}.json
  tests/{unit,reference,property,adversarial,integration,browser,packaging}/
  tests/fixtures/{analytic,cif,expected,exchange,malformed}/
  benchmarks/{run.py,workloads.json,protocol.md}
  scripts/{offline-wheelhouse,verify-install,audit-evidence}.*
  docs/{INSTALL,ARCHITECTURE,SCIENCE,API,EXPERIMENTS,INTERCHANGE,LICENSES}.md
  docs/campaigns/{A,B,C,D,E,F,G,H,I,J,K,L}.md
  evidence/{requirements,decisions,gates,refutations,benchmarks}/
  .github/workflows/{scoped,release,research}.yml
```

Folder names describe intended file batches, not permission to create empty placeholders. A batch closes only when its files have actual behavior and tests. A owns models/storage/SDK; B owns crystal functions and CIF/symmetry; C elasticity; D atomistic; E rendering and browser; F installed integration. G–L add research modules without perturbing reference core. Dependency flow models→core→adapters/services→UI. A core module cannot import API/UI. An adapter translates representation and checks capability, never owns project identity. Shared scene object consumes snapshots and result diagnostics; browser interaction can use decimated geometry only when clearly labeled. Store raw imported bytes separately from derived normalized content. Persist schema and engine revision separately. Package actual assets with importlib.resources; no path relative to current working directory for gallery discovery.

### 4.2 Canonical schema

Project directory `example.amaterials/`: `project.json`, `inputs/`, `revisions/`, `runs/`, `exports/`. All references are relative safe paths within workspace, no symlink escape. Portable archive with manifest and size/file-count bounds; reject absolute/parent paths, duplicate paths and zip bombs before extraction. `project.json` is editable revision pointer; immutable revisions and result manifests are content-addressed. Atomic temp file in same directory then replace; concurrent save uses expected revision or rejects conflict. Preserve last valid revision on disk-full or interruption. Version `1.0` major/minor; unknown major reject, future minor unsupported unless explicitly compatible; migrations create new revision and keep original. Canonical serialization UTF-8 sorted keys, finite JSON numbers only, no duplicate keys or NaN; document number normalization and signed zero. Hash exact canonical bytes; numeric array hashes include descriptor and raw file hash. Structure, experiment and result identifiers are distinct from content hash. Sample JSON:

```json
{
  "schema_version":"1.0", "project_id":"fcc-lj-lab", "revision":1,
  "structures":[{"id":"fcc0","cell_A":[[4,0,0],[0,4,0],[0,0,4]],
    "pbc":[true,true,true],"sites":[
      {"id":"a","Z":18,"fractional":[0,0,0],"occupancy":1},
      {"id":"b","Z":18,"fractional":[0,0.5,0.5],"occupancy":1},
      {"id":"c","Z":18,"fractional":[0.5,0,0.5],"occupancy":1},
      {"id":"d","Z":18,"fractional":[0.5,0.5,0],"occupancy":1}],
    "provenance":{"kind":"synthetic","note":"Generic teaching lattice; not validated argon"}}],
  "experiments":[{"id":"nve","method":"atomistic.nve.v1","structure_id":"fcc0",
    "parameters":{"potential":{"kind":"lj","epsilon_eV":0.01,"sigma_A":2.5,
      "cutoff_A":6.25,"cutoff_mode":"energy_shifted"},"repeat":[4,4,4],
      "dt_fs":1,"steps":1000,"sample_stride":10,"seed":123,"temperature_K":20,
      "remove_com":true},"budget":{"max_wall_s":90,"max_memory_MiB":512}}],
  "presentation":{"theme":"scientific-dark","length_unit":"angstrom"}
}
```

Example parameters are proposed teaching defaults, not reference results or guaranteed suitable for all systems. NVE gallery should qualify a smooth potential or restrict chosen trajectory to avoid cutoff crossings in the energy-drift fixture. Validate separately before run. A `Structure` includes either cell and fractional sites or isolated Cartesian sites, never ambiguous simultaneous authoritative coordinates. For isolated mode reject periodic volume metrics, and convert to a separately tagged display box if requested. `Site`: ID, species Z, optional isotope/mass, coordinates, occupancy, optional disorder group, labels, source locator. `PropertyRecord`: id, quantity kind, value or array ref, unit, frame/basis, uncertainty kind/value, temperature and pressure (nullable with reason), composition, sample/material condition, method, source, status `MEASURED_REPORTED|MODEL_COMPUTED|USER_ASSUMED|SYNTHETIC|UNKNOWN`, and applicable domain. A label never confers measurement status. `Experiment`: method version, input IDs plus hashes resolved at submit, finite typed parameters, explicit seed, resource budget. Unknown fields reject for scientific requests; presentation extensions allowed only in named namespace. `Run`: ID, input hash, method and version, backend/version, constants, platform, dependency lock hash, thread count, started/ended, status, diagnostics, immutable array/table refs, output hashes, seed and realized initial state, steps executed and sampled. Status `QUEUED|RUNNING|OK|INVALID|UNSUPPORTED|NONCONVERGED|NUMERIC_FAILURE|RESOURCE_LIMIT|CANCELLED|PARTIAL`. Terminal states never change; retry new run ID. `OK` indicates completed bounded method, not material certification. Partial results retain explicit last valid index and validity mask. `Diagnostics` entries have code, severity, quantity, observed value, threshold, scope and explanation. No nonfinite JSON: null with reason or numerical mask; NPZ load `allow_pickle=False`, validate zip members and headers before allocating.

Result tables: sites (ID, Z, fractional xyz, Cartesian Å, occupancy, parent/image); neighbors (i,j,nx,ny,nz,dx,dy,dz,r Å); symmetry (rotation 3x3 ints, translation frac, mapping); diffraction (h,k,l,d_A,two_theta_deg,F_real,F_imag,I_raw,peak_group); stress (tensor index, strain, stress_Pa, energy_J_m3), EOS (cell_volume_A3,energy_eV,fit_residual_eV), trajectory arrays shape `(samples,N,3)` plus steps, time_fs, energy_eV and temperature_K, optional images. Revisions never rewrite result after display parameter changes. Import metadata includes path basename, SHA-256, license supplied or unknown, source URI if given, parser version, warnings and transformation chain.

### 4.3 Public SDK and CLI contract

Proposed Python functions, no production implementation in this session:

```python
from aethermaterials import Structure, Experiment, Session
from aethermaterials.sdk import (
    crystal, load_cif, supercell, neighbors, symmetry, reciprocal,
    diffraction, elasticity, evaluate_potential, relax, eos, simulate,
    run, export, read_exchange, write_exchange,
)
s = crystal("fcc", a_A=4.0, species=18)
q = reciprocal(s)
p = diffraction(s, wavelength_A=1.5406, max_two_theta_deg=90,
                mode="unit_scatterer")
```

Return typed immutable result objects with diagnostics, not backend-native ASE objects as public contract. SDK `run(experiment, structure, budget, cancellation=None)` accepts trusted typed arguments; no arbitrary callback through JSON. Direct Python users can implement their own trusted calculator only via advanced explicit registry, not import paths in project. `Session.open(path)` validates workspace, `save_revision(expected_revision, project)` compare-and-swap, `submit` returns run ID, `wait` blocks with timeout, `cancel` idempotent and `result` returns terminal manifest. Exception classes for invalid domain, unsupported capability, conflict, resource limit and I/O; service maps to structured error, not raw traceback. `doctor()` reports actual installed optional backends, version and feature probes; missing FFmpeg must not disable numerical solve. CLI console script `aethermaterials`, module `python -m aethermaterials`, wrappers forward args and exit code. Commands:

```text
aethermaterials doctor [--json]
aethermaterials gallery list
aethermaterials new PATH --example fcc-cell
aethermaterials validate PATH
aethermaterials import-cif FILE --block NAME --out PATH
aethermaterials run PATH --experiment ID [--out DIR]
aethermaterials compare RUN_A RUN_B --quantity NAME
aethermaterials export RUN --format svg|png|csv|json|npz --out FILE
aethermaterials video RUN --view trajectory --fps 30 --out FILE
aethermaterials exchange RUN --kind structure|property|evidence --out FILE
aethermaterials serve --workspace DIR --port 0
```

CLI stdout reserved for machine result when `--json`, logs stderr, documented exits 0 success, 2 invalid, 3 unsupported, 4 nonconverged/numeric failure, 5 resource/cancel, 6 I/O/conflict. Port 0 chooses available port and prints URL, default preferred 8766 with conflict report; no automatic kill of other process. HTTP endpoints `/api/v1/capabilities`, `/examples`, `/projects` POST, `/projects/{id}` GET/PUT with revision precondition, `/projects/{id}/runs` POST, `/runs/{id}` GET, `/runs/{id}/cancel` POST, `/runs/{id}/artifacts/{artifact_id}` GET and `/runs/{id}/exports` POST. Use workspace-issued IDs not arbitrary paths. `422` invalid scientific parameters; `409` revision conflict; `413` too large; `404` nonexistent ID; unavailable backend 422 with structured `UNSUPPORTED` rather than silently fallback. Long run 202 and polling, terminal state exposed. Restrict Origin/Host, no wildcard CORS, token for modifying local requests or same-origin CSRF protection; no external connections, no uploads to third parties. OpenAPI generated from typed model and checked against committed schema. Job queue bounded to two queued plus one active by default, memory cap and cancellation tested on spawn-based Windows.

### 4.4 Scientific UX and animation

Layout: top toolbar New/Open/Save, gallery, method selector, Run/Cancel/Export, active revision and backend status. Left project navigator lists structures, experiments, results and provenance. Central tabs Crystal (3D orthographic projection with drag/zoom/pan, reset and axes), reciprocal lattice/planes, diffraction plot, mechanics, trajectory and comparison. Right inspector edits exact cell parameters and species, units, occupancy, potential, solver, seed, budget; validated numeric text retains precision, sliders supplementary. Bottom dock data tables, status, diagnostics and timeline. Selection links site ID across crystal, fractional table and neighbor list, hkl across reflection/plane and diffraction; ensure selections refer to same revision. Editing during active job creates later revision and result banner shows stale input, not updated live unless explicit rerun. Undo/redo revision edits, not mutate frozen runs. Keyboard focus, non-color statuses, high contrast, accessible controls, text alternatives and data table. At 1280×720 no clipped action buttons, responsive panels at 800×600, virtualized table, bounded visible atoms/edges and documented display reduction. No hidden omission of atoms from scientific output. Colors by element palette, but labels/legend show species, uncertainty via pattern and diagnostic icons. Disordered sites are drawn as occupancy pies or glyphs; never randomize realization without named model and seed.

Scientific design system: light publication (white, navy, accessible sequential/diverging palettes), dark laboratory (slate, cyan/amber accents), monochrome print. Unit cell edges thin, basis arrows labeled, reciprocal view explicitly Å^-1 and separate from real space. Ball radii are display choices (not physical spheres unless specific radius table and provenance). Bond-like edges distance links only. Show perspective disabled in canonical figure unless specified; orthographic camera with explicit rotation quaternion normalized, scale bar accurate only in plane; no false 3D measure from 2D screen. Orthographic depth sort deterministic by depth then site ID, clipped primitives and masks labeled. Use Matplotlib Agg and SVG renderer with pinned fonts/fallback; browser may use same projected scene data or a documented equivalent scene contract, not claim pixel identity across font builds. Labels, ticks and colorbars readable at exported 1080p and print. Plot diffraction raw and normalized modes, x axis 2θ degrees, separate stick/visual broadening. Elastic polar plot directional E with explicit plane, units, axis angles; 3D surface optional advanced. Stress-strain x dimensionless or percent labeled; y MPa/GPa; report uniaxial stress or strain condition. Energy trajectories show actual sample indices and step time; diagnostic limits, not spurious smoothed curves. Scientific values and rendering transformations separately serialized.

Timeline has integer frame clock (default 30 fps), duration/frames explicit; animate camera orbit, slice, strain demonstration and MD samples. Physical time mapping is declared, e.g. frame k selects nearest stored sample with tie earlier, hold between samples, no invented intermediate simulation. Interpolation only for presentation and explicitly marked, especially periodic images use unwrapped trajectory for interpolation. Keep static scientific data fixed when camera animates. Export SVG vector (crystal/plots), PNG at 1920×1080 and 1080×1920, CSV/JSON/NPZ, numbered PNG frames and MP4 H.264 yuv420p via FFmpeg argument vector, no shell. Even dimensions, exact frame count, fps and duration verified via ffprobe; atomic final publication plus sidecar hashes and frame-to-sample index. FFmpeg missing returns unsupported and preserves frames. Show exact physical time vs video time. Transparent SVG/PNG where appropriate. No mandatory narration or AI model. Optional media engine adapter later uses actual assets, not an external video required to use core.

### 4.5 Example gallery (A–F mandatory)

| ID | User-editable content and required observable |
|---|---|
| fcc-cell | a and species; volume, density and 12 first neighbors |
| bcc-cell | a; 8 first neighbors and allowed hkl |
| diamond | lattice parameter; 4 tetrahedral neighbors; absent 222 |
| rocksalt | separate species, occupancy; teaching diffraction warning |
| hcp | c/a; ideal shell split and cell volume |
| skew-neighbor | skew lattice with component-rounding counterexample |
| cif-occupancy | local synthetic CIF with fractional occupancy; no MD |
| miller-planes | hkl and wavelength; real/reciprocal correspondence |
| symmetry-tolerance | perturbed FCC, tolerance sweep and unchanged original |
| isotropic-tension | E=200 GPa, ν=.25, stress/strain and energy |
| cubic-anisotropy | C11=200,C12=100,C44=50 GPa isotropic limit; perturb C44 |
| lj-pair | epsilon/sigma/rc; analytic derivative and energy minimum |
| relax-pair | initially stretched pair, fixed cell isolated relaxation |
| eos-lab | synthetic analytic quadratic plus actual LJ volume sweep separately |
| nve-lj | small generic crystal NVE, two dt values and energy drift |
| rdf-msd | trajectory-derived histogram and unwrapped displacement |

Each example is a complete validated project, with input hashes and a short explanation of what is analytic, modeled or illustrative. `new` creates an independent mutable copy. Run all examples in installed smoke tests at bounded size, test error paths for deliberately invalid variants separately. Never include a generated static screenshot in place of a functional gallery. Advanced examples are tagged with capabilities and a direct reason when disabled.

## 5. Operations, verification and performance

### 5.1 Installation

Use pyproject with build backend setuptools or hatchling, package data explicit, Python >=3.11,<3.13 initial matrix. Dependencies resolved and locked per supported Python/platform, hashes and license audit. `install.ps1` verifies Python version, creates `.venv`, runs its Python pip with platform lock and installs wheel or checkout, executes `doctor` and installed smoke; exit on failed command, no global package installation. `install.sh` uses `set -euo pipefail`, equivalent behavior. Document exact natural invocations:

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
.\materials.ps1 doctor
.\materials.ps1 new workspace\fcc --example fcc-cell
.\materials.ps1 serve --workspace workspace
```

```bash
bash install.sh
bash materials.sh doctor
bash materials.sh new workspace/fcc --example fcc-cell
bash materials.sh serve --workspace workspace
```

Offline wheelhouse prepared separately for exact OS/ABI with `pip download --require-hashes` using pinned constraints/requirements; test `--no-index --find-links` on clean venv with denied network. Avoid unsupported Linux wheel on Windows. Do not fetch runtime fonts, scripts, WASM, datasets, model weights, potential files or binaries. FFmpeg is optional user-installed executable; document `doctor` output and command line paths with spaces. Build wheel, sdist and verify package data from temporary cwd. No administrator required; system Python untouched. Optional research extras individually installable and version pinned; on missing dependency core startup works and UI gives accurate capability status. CI full matrix Windows/Ubuntu Python 3.11/3.12 with installed wheel; browser headless Chromium bundled in CI setup, local offline test after installation. No GPU requirement or Linux-only core fallback. Python scripts use pathlib, no fork-only multiprocessing, no shell-specific paths for core. Prefer no Docker requirement.

### 5.2 Evidence and independent validation

Create requirement ledger with R-ID, implementation locations, gate IDs, raw logs, revision SHA, exact command, env, fixture hash, result status and reviewer role. Maintain decision register, unresolved premise, rollback and supersession. Each campaign records tests passed, failed, unexecuted, scope and next action. Use same numerical oracle independently of production path (e.g. direct reciprocal identity, enumerated periodic shifts, analytical cubic extinctions, finite difference energy derivatives, isotropic stress formulas). Using ASE twice is not independent validation. External backend comparison can reveal mapping faults but common algorithms/data are common cause. Separate reference calculations executed in this handoff from future tests against application outputs. Test tolerances are fixed before executing qualification; use `abs(a-b)<=atol+rtol*abs(reference)`, with physical units and quantity-specific atol, avoid near-zero division. Exact IDs, counts, integer matrix determinant and hashes use exact comparisons. Use robust bounds, not loose tolerance to pass. Float64 defaults 1e-10 relative for analytic modest-scale geometry/tensor, 1e-8 for force checks with finite-difference step convergence 1e-4/1e-5 Å; use explicit normalized 1e-6 threshold for numerical fits and residuals with justified regime. Negative eigenvalues beyond noise remain negative. Record failed convergence, don't redefine targets after seeing outcomes.

Adversarial suite includes: nonfinite and duplicate JSON, singular/skew/left-handed cells, overflowed repeat products, occupancy >1, partial PBC, image self-pair and cutoff ties, same-position distinct IDs, unknown elements, malformed CIF symmetry, missing CIF uncertainty, huge labels and HTML injection, ZIP path traversal, invalid shear mapping, unstable cubic triple, ν≈.5, negative eigenvalues, unsupported stress for cluster, LJ r→0, discontinuity at cutoff, COM removal for N=1, invalid timestep, tiny or nonbracketed EOS minimum, nonfinite trajectory, cancellation at every commit boundary, stale revision, worker crash, disabled backend, path with Unicode/spaces, video failure, inconsistent manifest, cross-OS installation and memory budgets. Property tests generate bounded valid cells and rotations, compare distances after translations, lattice basis transforms, composition scaling, stress invariants, force antisymmetry, symmetry operation mapping and reproducibility. Use Hypothesis with reproducible example databases; test exact negative cases as named fixtures. No skip of core gate due to missing installed dependency; optional unavailable gates separately labeled UNVERIFIED. Independent release review reads raw evidence, not only summaries.

### 5.3 Performance budgets (targets, not measured)

Reference low-end machine 4 physical/logical CPU threads available, 8 GiB RAM, SSD; record actual CPU model, OS, Python, BLAS, backend, thread limits, power settings and dependency versions. Core defaults: 10,000 structure sites maximum, 2,000 rendered atoms preview (explicit display truncation), 1 million directed neighbor tuples, 100,000 candidate hkl, 512 atoms/20,000 steps for baseline MD with max 2 million stored atom-samples and 512 MiB estimated job arrays, one worker; caps configurable only through validated local settings. For CIF 20 MiB, archive 200 MiB uncompressed with bounded file count; no unbounded load. Larger simulation reserved for advanced. Estimate arrays before allocation; use checked integer products. Cache pure deterministic geometry by canonical input and method revision; no cache substitution for a measured cold run.

Performance targets: <3 s p95 for 512-site neighbor list on typical FCC cell with moderate cutoff; <2 s p95 for bounded 10k hkl teaching diffraction with 64 sites; <200 ms p95 editor feedback for parameter validation excluding heavy computation; 512-atom scene orbit ≥20 fps on reference browser under documented geometry/edge caps; <90 s for 256-atom, 1000-step smooth LJ NVE fixture at one thread subject to measured hardware; <1 s p95 render of 1080p static 128-atom plate, <120 s target for 150 frames at 720p. Report actual observed values and failures rather than asserting targets. Warmup 2, at least 7 repeats for short tasks (p50, p95 empirically defined nearest rank; use ≥30 for meaningful latency p95 where feasible), ≥3 repeats long workloads, raw data and variability, separate process cold start, compute, transfer, render, encode. Include RSS peak of child and parent, array storage, number of sites/neighbors/hkl/samples, backend and precision. Compare same physical semantics and accuracy; don't compare a reduced cutoff, shorter trajectory or output omission to a full baseline. Measure direct library against wrapper overhead; no speedup claim without paired equivalent workload and independent correctness. Performance regression gate >20% median on dedicated stable runner triggers investigation/requalification; shared CI timing only smoke not stable regression evidence. Native GPU optional L after profiling; compare actual same physics and tolerances and include transfers. No invented measurements.

### 5.4 License and provenance

Proposed Apache-2.0 for original code if owner permits; preserve existing license if repository exists, no silent relicense. Track exact SPDX IDs, license texts, original URL/commit/version, wheel hashes, transitive deps, static assets/fonts, optional external binary and potential/parameter datasets separately. ASE LGPL, LAMMPS GPLv2, other licenses verify pinned distribution metadata and actual terms. Do not bundle GPL executable or copy code merely because process boundary exists; record distribution decision and seek owner review for incompatible terms. SBOM CycloneDX or SPDX, third-party notices and dependency audit; security fixes tested against scientific results. Data sources separate rights; synthetic fixtures clearly synthetic. Never download proprietary pseudopotential or closed material database without rights. Cite references using DOI/source and conditions, no fake measured property or reconstructed missing citation. User may choose private project; no automatic publish, release or upload. Applicability: no auth SaaS, Kubernetes, cloud telemetry, payment, distributed DB required; local path/CSRF/parser safety, process lifetime and reproducibility still hard requirements.

## 6. Implementation campaigns A–L (exactly 60)

Every dependency below is a hard prerequisite for closure, not necessarily for starting isolated development. All work packages are OPEN and include implementation, documented domain, tests and actual evidence. Never create a stub to satisfy a dependency. A–F must run independently of research extras; G–L may add optional capabilities only with explicit availability and verification. For each package record actual branch/commit, changed files, commands/logs, refutations and evidence status. Acceptance criteria below are prospective; reference calculations in Appendix A are not substitute implementation tests.

### Campaign A — Scientific foundation

#### A1 — Platform and dependency baseline

**Dependencies:** none.  
**Requirement trace:** R01,R10.

**Implementation:** Create installable package, lock native wheels for NumPy/SciPy/ASE/spglib/Gemmi/Pydantic/FastAPI/Matplotlib and package static assets. Separate video/research dependencies; inspect actual target tree before scaffolding and preserve existing license.

**Deliverables:** pyproject, platform lockfiles, doctor, install wrappers, dependency/license inventory, initial CI.

**Acceptance:** Fresh Windows and Ubuntu 3.11/3.12 venv imports all core dependencies and prints actual versions; absent optional extras cannot break import; installed wheel imports from unrelated cwd. Verify platform claims only on executed CI; no mandatory Node/GPU/network after setup.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### A2 — Structure and experiment contracts

**Dependencies:** A1.  
**Requirement trace:** R02.

**Implementation:** Implement strict discriminated ordered/occupational/isolated structure schema and finite typed quantities, stable site identities, PBC flags, condition/handedness guards and checked resource budgets. Define closed method IDs and diagnostics.

**Deliverables:** models, units, schema JSON, invalid-input fixtures, unit conversion tests.

**Acceptance:** Fractional↔Cartesian round-trip on 100 seeded well-conditioned cells ≤1e-10 relative; reject NaN, duplicate IDs, left-handed/singular cells, invalid occupancy, unknown scientific keys and overflowing shape products; Å/eV/GPa/fs conversion fixtures pass.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### A3 — Revision and artifact store

**Dependencies:** A2.  
**Requirement trace:** R02,R10.

**Implementation:** Implement canonical project/revision hashing, raw import retention, typed manifests, atomic commit and optimistic revision conflict; safe NPZ and portable directory/archive read. Validate file and decompression bounds before parsing.

**Deliverables:** storage, workspace manifests, migration v1 tests, crash/recovery and archive adversaries.

**Acceptance:** Reopen saved revision and verify every hash; failed write leaves last valid revision intact; stale revision produces conflict; reject traversal, symlink escape, duplicate members and oversized headers. Unknown schema major rejected without modifying input.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### A4 — Common service and SDK

**Dependencies:** A2,A3.  
**Requirement trace:** R08.

**Implementation:** Define allowlisted method registry, immutable run request, typed result and exceptions, capabilities, CLI dispatch and synchronous SDK interface; provide concrete initial validation and structure metadata operation, not stub future methods.

**Deliverables:** sdk, services, CLI, documented examples, contract tests.

**Acceptance:** CLI and SDK return same canonical result for structure metadata from installed wheel; unavailable method yields UNSUPPORTED with no result fabrication; invalid input exit 2, unsupported 3; no scientific core import of UI.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### A5 — Worker and evidence lifecycle

**Dependencies:** A3,A4.  
**Requirement trace:** R02,R09,R10.

**Implementation:** Implement bounded spawn-compatible worker, queue, cancellation and immutable result publication; include seed, realized state, unit descriptor, input/backend/environment hashes, resource and timing diagnostics. Record partial separately.

**Deliverables:** job service, run manifests, fault injection, ledger templates.

**Acceptance:** Cancel queued and active jobs; stale result cannot overwrite a newer input; kill child during temp output and confirm no OK manifest; terminal transition immutable, retry new ID; size estimates reject excess before allocation.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).


### Campaign B — Crystallography and diffraction

#### B1 — Canonical lattice and crystal builders

**Dependencies:** A2,A4.  
**Requirement trace:** R03.

**Implementation:** Implement row-cell geometry, primitive/conventional labeling, SC/BCC/FCC/diamond/rocksalt/HCP builders, composition and density, diagonal supercell replication and stable parent/image mapping.

**Deliverables:** crystals and lattice modules, gallery structures, volume/density fixture tables.

**Acceptance:** SC/BCC/FCC conventional counts 1/2/4, diamond 8, rocksalt 8, HCP 2; 2×3×4 supercell multiplies count/volume by 24 and preserves density; primitive volumes correct where offered; compare A×Bᵀ=2πI.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### B2 — Periodic neighbors and geometric measurements

**Dependencies:** B1,A2.  
**Requirement trace:** R03,R09.

**Implementation:** Adapt ASE neighbor_list with explicit directed image convention, distance vectors and stable IDs. Support shell grouping, distance/angle measurement and independent bounded enumeration for skew cells; distinguish self image from zero self.

**Deliverables:** periodic module, adapter, neighbors table, skew/edge fixtures.

**Acceptance:** SC/BCC/FCC/diamond first shells 6/8/12/4, zero-self omitted; reverse image present; 100 skew-cell brute-force comparisons pass; demonstrate failure of fractional component rounding; cutoff just-below/above semantics consistent.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### B3 — CIF import/export and symmetry

**Dependencies:** B1,B2,A3.  
**Requirement trace:** R03,R09.

**Implementation:** Use Gemmi bounded single-block import with explicit cell and asymmetric unit expansion, preserve uncertainty tokens and original bytes; ordered CIF export subset. Map ordered full-PBC sites to spglib and verify operations in original fractional basis. Record declared vs detected symmetry.

**Deliverables:** CIF/symmetry adapters, synthetic CIF fixtures, transformation diagnostics, ordered export.

**Acceptance:** P1 and inversion fixtures expand without duplicate special-position atoms; occupancy retained; ordered export/import equivalent within 1e-8 Å and species counts; FCC/BCC/diamond numbers 225/229/227 for ideal fixtures; every returned operation bijects sites within declared tolerance; partial occupancy not admitted to ordered symmetry path.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### B4 — Reciprocal lattice and teaching diffraction

**Dependencies:** B1,B3.  
**Requirement trace:** R03.

**Implementation:** Compute reciprocal vectors, d/hkl planes and bounded hkl enumeration; unit-scatterer factors, multiplicity grouping and raw intensities; expose real-space plane intersections and labels. Do not mix physical powder diffraction factors.

**Deliverables:** diffraction module, plane scene data, peak and hkl tables.

**Acceptance:** Cubic d100=a, d111=a/√3, BCC 100 absent/110 allowed, FCC 110 absent/111 allowed, diamond 222 absent/220 allowed; origin excluded; every peak within angle range; grouped sums equal raw intensities; invalid λ rejected.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### B5 — Crystallographic assurance and examples

**Dependencies:** B2,B3,B4,A5.  
**Requirement trace:** R03,R09.

**Implementation:** Publish independent exact/simple geometry oracles, tolerance sweeps, CIF malformed cases and all crystal examples. Verify scientific data rather than screenshots, check stable identity after import and transform, document bounded domains.

**Deliverables:** reference tests, example files fcc/bcc/diamond/rocksalt/hcp/skew/CIF/planes/symmetry, campaign ledger.

**Acceptance:** All nine named crystallographic gallery projects validate/run; randomized translation invariance and reciprocal identities; negative CIF and occupancy cases rejected, symmetry tolerance changes visible and input hash unchanged; no unsupported method reports OK.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).


### Campaign C — Elasticity and mechanical laboratory

#### C1 — Elastic tensor and stress kernel

**Dependencies:** A2,A4.  
**Requirement trace:** R04.

**Implementation:** Implement engineering-Voigt mapping, symmetric tensor conversion, isotropic/cubic stiffness, stability and condition checks, stress/strain application and elastic energy, SI conversions.

**Deliverables:** elasticity/tensors modules, typed records, analytic fixtures.

**Acceptance:** For E=200 GPa, ν=.25, μ=80 GPa, K=133.333… GPa; uniaxial εxx=.001 gives σxx=.24 GPa, σyy=.08 GPa; pure engineering shear γ=.01 gives .8 GPa; reject unstable cubic C and ν=.5.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### C2 — Directional and aggregate elasticity

**Dependencies:** C1.  
**Requirement trace:** R04,R09.

**Implementation:** Compute unit-stress compliance, directional Young modulus, Voigt/Reuss/Hill cubic averages and anisotropy factor. Use linear solves and explicit frame, orientation/angle metadata; no fitted property without provenance.

**Deliverables:** directional tables, polar data, cubic aggregation API.

**Acceptance:** Isotropic directional E invariant for 100 unit directions within 1e-10; cubic isotropic-limit triple (200,100,50) GPa gives E=133.333… GPa, Zener=1; Hill between Reuss and Voigt; reject nonunit or zero direction unless normalization explicitly requested.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### C3 — Mechanical experiment and deformation

**Dependencies:** C1,C2,B1.  
**Requirement trace:** R04.

**Implementation:** Build uniaxial stress/strain, hydrostatic and simple shear experiments, compute principal stress/von Mises, elastic energy and actual transformed lattice. Distinguish display exaggeration and physical strain; support editable load path within small-strain domain.

**Deliverables:** mechanical experiment service, stress-strain table, deformation frames.

**Acceptance:** Hydrostatic stress yields zero von Mises; pure shear yields √3 abs(τ); actual cell volume matches det F×V; unit-stress lateral strains -ν times axial; invalid det F or strain domain rejected. No plastic/yield labels.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### C4 — Property records and mechanics exchange

**Dependencies:** C1,C2,A3,A4.  
**Requirement trace:** R02,R04,R08.

**Implementation:** Create conditions/provenance-aware scalar and tensor property records, SI export, frame/basis and valid domain; include uncertainty only if supplied and retain unknowns. Import safe property JSON/CSV subset without implying measurement.

**Deliverables:** property model, exchange schema, fixtures, round-trip tests.

**Acceptance:** Unknown temperature/pressure remains null with reason; conversion 1 eV/Å³=160.2176634 GPa; imported tensor orientation and shear convention verified; incompatible units or missing convention rejected; computed record not relabeled measured.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### C5 — Independent elasticity verification

**Dependencies:** C1,C2,C3,C4.  
**Requirement trace:** R04,R09.

**Implementation:** Separate analytic scalar formulas, full tensor contraction and rotation checks from production Voigt code. Add counterexamples to diagonal-positive assumption, near-incompressibility and shear factor error; publish actual mechanical examples.

**Deliverables:** mechanics reference suite and examples, refutation ledger.

**Acceptance:** Energy from 3×3 double contraction matches engineering-vector calculation for 100 seeded symmetric strains; rotation preserves energy and eigenvalues; indefinite C rejected; two mechanical gallery projects run with data and charts.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).


### Campaign D — Atomistic models and dynamics

#### D1 — Potential adapter and force/stress diagnostics

**Dependencies:** A4,B2,C1.  
**Requirement trace:** R05,R09.

**Implementation:** Implement ASE LJ calculator with explicit cutoff mode, parameters, mass and PBC; finite force/energy, neighbor count guard, force and stress conventions, isolated unsupported stress. Use no arbitrary model import.

**Deliverables:** ASE potential adapter, calculator config, pair/periodic fixtures.

**Acceptance:** Isolated pair at 2^(1/6)σ has zero force and energy -ε-U(rc) for shifted mode; derivative check at 3 separated distances and smooth switch; reverse forces sum zero; periodic stress central finite-difference agrees within predeclared 1e-5 relative on nonzero fixture.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### D2 — Fixed-cell relaxation

**Dependencies:** D1,A5.  
**Requirement trace:** R05.

**Implementation:** Wrap ASE FIRE/BFGS with explicit method, force threshold, fixed atom mask (relax only), iteration budget, accepted-step trace and final independent force recomputation. Preserve original structure and result lineage.

**Deliverables:** relax service, snapshots, pair example, failure tests.

**Acceptance:** Stretched isolated LJ pair relaxes to r_m within 1e-4σ, max free force ≤ configured threshold; frozen sites unchanged; zero iteration and insufficient budget cannot claim convergence; invalid overlap fails before calculation.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### D3 — Energy-volume and bulk modulus laboratory

**Dependencies:** D1,D2,C4.  
**Requirement trace:** R05,R09.

**Implementation:** Generate distinct volume samples with preserved fractional coordinates; optionally relax each fixed cell; fit local quadratic with scaled design, positive curvature/interior minimum, residual diagnostics and provenance. Distinguish analytic input from actual model sweep.

**Deliverables:** EOS module, fit result, gallery, fit diagnostics.

**Acceptance:** Synthetic E=-5+0.1(V-10)^2 yields V0=10, B0=2 eV/Å³; translated energy reference leaves V0/B0 invariant; reject nonbracketed/concave/duplicate volumes; actual LJ sweep runs and reports model-specific fit or NONCONVERGED without invented optimum.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### D4 — NVE dynamics and observables

**Dependencies:** D1,A5.  
**Requirement trace:** R05,R09.

**Implementation:** Use ASE velocity Verlet with explicit fs conversion, seeded realized velocities and COM option, fixed atom count, stored wrapped/unwrapped coordinates, sample steps, energy/temperature diagnostics, RDF/MSD for stated PBC domain.

**Deliverables:** dynamics, observables, trajectories, nve/rdf examples.

**Acceptance:** Seed replay same env within declared tolerances; total momentum conserved to scale-aware 1e-9; equal-duration dt/dt2 smooth fixture meets ≤1e-3 relative drift and improves under refinement for chosen benchmark; RDF counts and MSD crossing agree with independent fixtures; invalid DOF and oversized jobs rejected.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### D5 — Atomistic falsification and gallery

**Dependencies:** D1,D2,D3,D4,B5.  
**Requirement trace:** R05,R09.

**Implementation:** Run independent pair energy/force/stress calculations, skew images, smooth cutoff and Verlet reference, finite difference derivative and timestep studies; ensure generic potential labels and units across results.

**Deliverables:** atomistic reference suite, five gallery inputs, numerical limitations, evidence register.

**Acceptance:** All atomistic examples execute in installed core; finite differences converge as h halves before roundoff; deliberately unstable dt/overlap cannot masquerade as success; no real material prediction from generic LJ. Compare direct ASE but do not count as independent mathematical oracle.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).


### Campaign E — Interactive workstation and publishing

#### E1 — Interactive project and experiment editor

**Dependencies:** A5,B5,C5,D5.  
**Requirement trace:** R06.

**Implementation:** Implement full browser project navigator, validated controls, structure and property tables, gallery copy/edit, run/cancel/compare and revision handling; UI calls service only.

**Deliverables:** static browser UI, API endpoints, browser tests.

**Acceptance:** Headless browser creates FCC example, edits a, runs and verifies volume changes from a³; reload preserves revision; stale save conflict visible; cancellation and unavailable backend shown; no external asset requests.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### E2 — Crystal and scientific visualization

**Dependencies:** E1,B4,C3,D4.  
**Requirement trace:** R06,R07.

**Implementation:** Implement canonical CPU scenes and interactive orthographic view, linked site/peak selections, basis/plane overlays, stress/diffraction/energy/RDF plots, labeled units and raw/normalized toggles; accessible themes.

**Deliverables:** scene and projection renderer, plot modules, actual screenshots, visual tests.

**Acceptance:** Selection ID maps to correct site/peak and run; 1080p and portrait no critical label clipping; skew geometry projection independently checked; partial occupancy visually explicit; numeric plots equal exported data; invalid samples not drawn as zero.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### E3 — Publication and data exports

**Dependencies:** E2,A3,C4.  
**Requirement trace:** R07.

**Implementation:** Generate canonical SVG/PNG and CSV/JSON/NPZ from immutable results, attach units, data hashes, source and model labels, mask invalids. Offer publication presets and transparent background.

**Deliverables:** export API/CLI, figure assets and manifests, round-trip tests.

**Acceptance:** SVG parsed, PNG dimensions checked, CSV values match raw arrays, NPZ no pickle and exact shapes; export from frozen run unchanged after edit; failed disk write cannot publish complete manifest; unsupported format clear error.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### E4 — Animation timeline and MP4

**Dependencies:** E2,E3,D4.  
**Requirement trace:** R07.

**Implementation:** Implement integer-frame timeline, camera orbit, explicit physical sample mapping, unwrapped interpolation only if labeled, strain presentation and actual trajectory animation. Encode via FFmpeg with cancellation and atomic sidecar.

**Deliverables:** frames and video service, frame maps, ffprobe gate, gallery animation.

**Acceptance:** 150 frames at 30 fps expected 5s within one frame, 1080p yuv420p; every frame index maps to declared sample, no wrapped crossing artifact; test missing FFmpeg and encoder failure, preserve valid frames; no synthetic motion labeled solver data.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### E5 — Complete examples and usability evidence

**Dependencies:** E1,E2,E3,E4.  
**Requirement trace:** R06,R07.

**Implementation:** Assemble all 16 editable experiments, explanations and diagnostics, compare view, responsive panels, keyboard operation and no network. Capture actual app figures/recording and source data.

**Deliverables:** gallery catalog, user guide, browser E2E, actual publication plate/video.

**Acceptance:** All 16 examples load/run within their budgets; browser tests cover crystal, CIF, elastic and MD journeys, inspect actual artifact; viewport 1280×720 and 800×600 actions usable; each example clearly declares modeled vs analytic result.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).


### Campaign F — Initial release qualification

#### F1 — Native install and packaging closure

**Dependencies:** A1,E5.  
**Requirement trace:** R01,R10.

**Implementation:** Build wheel/sdist, lock core deps per OS, implement offline wheelhouse workflow and native wrappers, document install/doctor, verify third-party notices and optional FFmpeg setup.

**Deliverables:** release artifacts, install tests, SBOM, notices, install docs.

**Acceptance:** Clean Windows/Ubuntu ×3.11/3.12 install from prepared offline assets, run from other cwd, packaged gallery complete; network denied after setup; no unlicensed copied source/assets; full commands exit correctly.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### F2 — Portable interfaces and ecosystem handoffs

**Dependencies:** A4,C4,E3,F1.  
**Requirement trace:** R08,R12.

**Implementation:** Define versioned neutral structure/property/experiment/evidence exchange, schema validation and explicit adapter capability probing. No neighboring repo writes; SDK/CLI/browser service share canonical run.

**Deliverables:** exchange schemas, examples, integration docs, CLI/SDK parity.

**Acceptance:** Round-trip same input hash or explicit derived transform; unit/frame mismatch rejected; absent consumer capability reported separately; native adapter test required only for claimed native support; no fabricated installed API.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### F3 — Integrated science and adversarial qualification

**Dependencies:** B5,C5,D5,E5,F1,F2.  
**Requirement trace:** R01,R09.

**Implementation:** Run complete core test suite, separate oracle checks, property/fuzz/adversarial tests, installed browser, worker crash/cancellation, import security and cross-platform numerical tolerance.

**Deliverables:** release matrix, evidence logs, gate registry and minimized failures.

**Acceptance:** All core hard tests pass on both native OS; no hidden xfail/skip for required methods; 100+ seeded property cases per critical transform; malformed and partial inputs reject; all 16 examples execute; actual MP4 artifact qualified.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### F4 — Performance and reproducibility baseline

**Dependencies:** F3.  
**Requirement trace:** R10.

**Implementation:** Execute benchmark protocol with equivalent ASE/native computation and wrapper overhead, report raw times/RSS, limits and repeated runs; preserve fixed seeds, dependencies and machine metadata. Profile only measured hotspots.

**Deliverables:** benchmark harness/results, reproducibility manifest, optimization issue list.

**Acceptance:** Every workload includes sites/edges/steps/output semantics, repeats and raw logs; no speedup claimed without equivalent output; targets compared with actual measurements and any miss labeled; rerun frozen reference experiment same environment.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### F5 — Initial release evidence and handoff

**Dependencies:** F1,F2,F3,F4.  
**Requirement trace:** R01,R02,R03,R04,R05,R06,R07,R08,R09,R10,R12.

**Implementation:** Audit requirement coverage, independent assurance of scientific contracts and actual installed workflow; reconcile blockers, package docs, gallery and CI evidence. Create continuation checkpoint with branch/head and no unsupported claims.

**Deliverables:** A–F ledger, release candidate checklist, README, future roadmap, handoff.

**Acceptance:** All R01–R10 core gates satisfied or unresolved explicitly prevents qualified v1.0; R12 neutral contract verified and native claims scoped; no publication/merge without user authority; future G–L remain OPEN, not exposed as complete.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).


### Campaign G — Advanced crystallography and disorder

#### G1 — General supercells and reciprocal transformations

**Dependencies:** F5,B1,B2.  
**Requirement trace:** R11,R12.

**Implementation:** Use ASE integer matrix supercell, positive det and robust site mapping through quotient lattice; implement primitive/conventional transformations and reciprocal index mapping, preserve original. Support non-diagonal shears and mixed basis settings only where defined.

**Deliverables:** general transform module, lineage tables, fixtures.

**Acceptance:** For 20 small nonsingular positive-det integer matrices, N'=N det M and V'=V det M, unique positions modulo cell, no missing parents; reciprocal correspondence and inverse mapping checked independently.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### G2 — Advanced crystallographic symmetry and tolerance

**Dependencies:** G1,B3.  
**Requirement trace:** R11.

**Implementation:** Expose Hall settings, Wyckoff/orbit mappings, transformation/origin shift and standardized cells; verify operations under tolerance, distinguish idealization from pure basis change. Add perturbation sensitivity and no automatic snap.

**Deliverables:** symmetry study module, comparison view, operation evidence.

**Acceptance:** Ideal 225/229/227 fixtures and alternate equivalent settings return consistent physical structure after documented transformation; sweep multiple symprec values, preserve original, detect deliberate symmetry breaking; operation closure for bounded examples.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### G3 — Occupational disorder and configuration realization

**Dependencies:** G1,B3,A5.  
**Requirement trace:** R11.

**Implementation:** Represent alternative species/vacancy occupancy by explicit groups; provide seeded finite supercell realization with integer target counts and infeasibility report, not independent rounding; retain parent assignment and actual vs target composition.

**Deliverables:** disorder schema, generator, configuration manifests.

**Acceptance:** For target 1/4 occupation over 8 sites exactly 2 selected if requested exact composition; infeasible 1/3 over 8 rejected or explicit approximate mode with residual; same seed replay, no duplicate sites, vacancy not ghost mass; no averaged MD.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### G4 — Physical powder diffraction adapter

**Dependencies:** G2,G3,B4.  
**Requirement trace:** R11.

**Implementation:** Qualify optional pymatgen XRD adapter, documented wavelength/scattering factors, multiplicity, angle grid and normalization. Handle occupancies where supported, explicit thermal factor and line profile; keep unit-scatterer method distinct.

**Deliverables:** xrd adapter, pattern schema, comparison and provenance.

**Acceptance:** Allowed peak positions match analytic cubic d within 1e-6 relative; reference dataset with license and intensity convention compared using fixed tolerances; no unsupported disorder or radiation silently replaced; raw and broadened curve separated.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### G5 — Crystallographic research qualification

**Dependencies:** G1,G2,G3,G4.  
**Requirement trace:** R11.

**Implementation:** Integrate advanced editor panels and examples for skew supercell, symmetry breaking, disorder and physical diffraction. Audit optional wheels/licensing and compare independent reference data.

**Deliverables:** G ledger, research examples, native optional tests.

**Acceptance:** Core unaffected when extra absent; all claimed advanced features execute on declared platforms; round-trip lineage, measured/synthetic pattern provenance and tolerance sensitivity visible; failures kept open, no physical intensity claim without validated backend.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).


### Campaign H — Advanced constitutive mechanics

#### H1 — Advanced elastic constants and anisotropy

**Dependencies:** F5,C5.  
**Requirement trace:** R11.

**Implementation:** Accept general symmetric 6×6 stiffness and compliance, explicit basis rotation via fourth-order mapping, Voigt/Reuss/Hill general formulas and directional E/G/ν with orthogonal direction. Add 3D surfaces as sampled quantities.

**Deliverables:** anisotropic tensor module, 3D surface data, validation.

**Acceptance:** Isotropic limit direction-independent; rotate random SPD tensors and strains, energy invariant ≤1e-9 relative; check compliance inverse residual, reject non-SPD or ambiguous shear convention; no arbitrary averaged failure strength.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### H2 — Finite-strain and material-law research

**Dependencies:** H1,C3.  
**Requirement trace:** R11.

**Implementation:** Implement bounded compressible neo-Hookean example W=μ/2(I1-3)-μ ln J+λ/2(ln J)^2, J>0, using consistent F/P and Cauchy transform. No universal nonlinear material model. Provide stress-energy derivative checks.

**Deliverables:** finite strain module, constitutive experiment, data and plots.

**Acceptance:** F=I gives zero stress/energy; pure rotation energy zero within tolerance; finite difference W vs first Piola matches 1e-6 scale; reject J≤0; small-strain limit converges to isotropic linear law.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### H3 — Stress-derived elastic fitting

**Dependencies:** H1,D3,D2.  
**Requirement trace:** R11.

**Implementation:** Fit C from symmetric ±strain stress increments at multiple magnitudes, separate clamped/relaxed ion results, report prestress, design rank, residual and sensitivity. No projection to SPD unless explicitly separate derived model.

**Deliverables:** elastic fit service, design matrix, uncertainty diagnostics.

**Acceptance:** Synthetic known tensor recovered ≤1e-8 relative with exact linear stresses; rank-deficient designs rejected; ±strain offsets cancel prestress; negative stability eigenvalue retained as result warning, not silently corrected.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### H4 — Small-strain continuum FEM adapter

**Dependencies:** H1,A4.  
**Requirement trace:** R11,R12.

**Implementation:** Use scikit-fem for bounded 2D plane stress/plane strain and linear isotropic bar/plate examples, mesh boundary labels and reactions, explicit thickness and constraints. No general nonlinear industrial solver.

**Deliverables:** FEM adapter, mesh input, fields/energy/reactions, examples.

**Acceptance:** Uniform tension patch test exact within 1e-8 relative on linear triangle mesh; reaction equilibrium and strain energy check; plane stress vs strain distinguished; unconstrained rigid modes reject; mesh refinement study with analytic bar.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### H5 — Mechanics research verification

**Dependencies:** H1,H2,H3,H4.  
**Requirement trace:** R11.

**Implementation:** Cross-check tensor rotations, energy derivatives, fitting rank and FEM patch/mesh convergence; build advanced editor and exports with conditions/units, optional mesh exchange.

**Deliverables:** H evidence ledger, examples, installed optional tests.

**Acceptance:** All four methods verified in bounded domains; comparison shows stress measures and source provenance; unsupported 3D/nonlinear FEM not labeled available; separate numerical error from model validity.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).


### Campaign I — Advanced atomistics and external solvers

#### I1 — Potential registry and realistic-model provenance

**Dependencies:** F5,D5.  
**Requirement trace:** R11.

**Implementation:** Add typed calculator registry for selected ASE EMT/EAM or user-supplied licensed parameter files, explicit elements, applicability, cutoff, source/version/hash and reference energy conventions. Validate model/structure compatibility before execute.

**Deliverables:** potential registry, parameter manifest, capability probes.

**Acceptance:** Unknown species, missing file/hash mismatch and incompatible parameter domain reject; registry exposes no arbitrary imports through project; fixed reference model fixture and independent force finite difference pass; no measured-property claim.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### I2 — External LAMMPS integration

**Dependencies:** I1,A5.  
**Requirement trace:** R11.

**Implementation:** Generate narrow allowlisted input from typed structure and potential, explicit units metal, atom IDs, boundaries, thermo norm and step output. Separate process, timeout, capture stderr, parse exact declared columns, map tensile stress/pressure and fs/ps.

**Deliverables:** LAMMPS adapter, input builder/parser, golden fixtures, docs.

**Acceptance:** On actual installed supported binary compare energy/forces/stress with equivalent ASE LJ model using same cutoff/switch and image rules; units and sign verified; malformed/missing output rejects; unavailable binary leaves core usable; no arbitrary script execution.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### I3 — Thermostats and ensemble diagnostics

**Dependencies:** I1,D4.  
**Requirement trace:** R11.

**Implementation:** Add seeded Langevin NVT using mature integration, explicit friction/time units, thermostat work and temperature distribution; optional NPT only if separately validated, not required in this package. Report burn-in and autocorrelation limitations.

**Deliverables:** NVT service, trajectory stats, examples.

**Acceptance:** Seed and initial state replay documented; harmonic oscillator ensemble variance and mean kinetic T within predeclared statistical intervals across independent chains; no NVE conservation claim under thermostat; invalid friction/T reject.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### I4 — Defect, surface and diffusion experiments

**Dependencies:** G1,I1,I3.  
**Requirement trace:** R11.

**Implementation:** Generate vacancy/substitution and symmetric slab, preserve removed/added counts, calculate neutral formation/surface excess with explicit references. Estimate MSD slope only over declared diffusive interval, report regression uncertainty and finite-size caveats.

**Deliverables:** defect/slab builders, energy comparison, MSD fitting, fixtures.

**Acceptance:** Synthetic energies yield exact defect formula and 2A denominator; asymmetric slab rejected for symmetric formula; unwrapped random walk MSD slope test with uncertainty; actual potential calculations retain model provenance and cell-size sensitivity.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### I5 — Advanced atomistic qualification

**Dependencies:** I1,I2,I3,I4.  
**Requirement trace:** R11.

**Implementation:** Integrate calculator selection, defect and thermostat workflows, failure/cancel semantics, licensed optional data and installed cross-check. Archive raw traces and any nondeterminism.

**Deliverables:** I ledger, gallery, optional runtime tests.

**Acceptance:** Core baseline unchanged; claimed external adapter runs on each claimed OS or explicitly unsupported; verify equal semantics before comparison; tests distinguish seeded stochastic reproducibility from ensemble convergence; preserve failed calculations.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).


### Campaign J — Phonons, thermodynamics and phase stability

#### J1 — Force-constant experiments

**Dependencies:** I1,G1,D1.  
**Requirement trace:** R11.

**Implementation:** Generate central ±displacements and collect forces using typed calculators; preserve supercell→primitive mapping, mass, units, displacement magnitude and raw force sets. Check symmetry and acoustic sum rule before optional correction.

**Deliverables:** force-set builder, force-constant data, fixtures.

**Acceptance:** 1D harmonic pair/chain analytic force constants recovered within 1e-6; test two displacement magnitudes, report truncation/cancellation; acoustic residual before/after any explicit correction stored; swapped atom IDs rejected.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### J2 — Phonon modes and dispersion

**Dependencies:** J1,G2.  
**Requirement trace:** R11.

**Implementation:** Integrate optional phonopy with documented primitive mapping, q-path, frequencies and eigenspaces; preserve imaginary modes and phase convention. Render mode displacement only as illustrative oscillation.

**Deliverables:** phonopy adapter, dispersion/DOS data, mode visualization.

**Acceptance:** Monatomic chain ω=2√(k/m) abs(sin(qa/2)) analytic fixture; Γ acoustic modes within tolerance, imaginary mode stays negative/signed; compare degenerate subspace projector, not eigenvector sign; backend absent unsupported.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### J3 — Harmonic thermal properties and EOS

**Dependencies:** J2,D3.  
**Requirement trace:** R11,R12.

**Implementation:** Compute harmonic free energy, entropy and heat capacity from stable positive spectrum and stated integration weights; zero acoustic handling explicit. Add Birch–Murnaghan fit and model selection to energy-volume sweep; quasi-harmonic bounded volume grid only.

**Deliverables:** thermal/vibrational module, EOS fit, validity reports.

**Acceptance:** Einstein oscillator C_V→k_B high T and →0 low T; negative mode blocks qualified harmonic result; no ln(0); synthetic Birch–Murnaghan parameters recovered with fixed tolerances and bracket; no unsupported temperature extrapolation.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### J4 — Composition and phase-stability analysis

**Dependencies:** G3,C4,I1.  
**Requirement trace:** R11.

**Implementation:** Implement binary/ternary convex-hull of supplied comparable energies per atom using SciPy, formation references, tie lines, decomposition fractions and energy above hull. Optional pycalphad evaluation only on licensed explicit database with separate method.

**Deliverables:** phase hull module, composition records, phase plots.

**Acceptance:** Binary endpoints 0, middle -0.2 stable, quarter -0.05 above linear hull by .05 eV/atom; decomposition fractions sum 1 and conserve composition; incompatible energy reference/method rejected; not finite-T equilibrium unless actual model supports.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### J5 — Lattice and phase research qualification

**Dependencies:** J1,J2,J3,J4.  
**Requirement trace:** R11.

**Implementation:** Integrate phonon/thermal/phase editor, export q and composition data and uncertainty, license checks and independent fixtures. Separate computed stability from experimentally known phase.

**Deliverables:** J ledger, advanced gallery, backend evidence.

**Acceptance:** All analytic fixtures pass; imaginary mode and incompatible energies prominently labeled; optional phonopy installed test required for capability; no generic thermal transport or phase diagram claim from harmonic/0K hull alone.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).


### Campaign K — Ecosystem integration and research authoring

#### K1 — Electronic-structure exchange

**Dependencies:** F2,G1.  
**Requirement trace:** R11,R12.

**Implementation:** Define neutral import/export of structures and electronic results, k points reciprocal convention, energies, occupations, spin, functional/pseudopotential provenance, convergence and band reference. Parse a bounded documented format; no DFT engine.

**Deliverables:** electronic interchange schema, synthetic fixture, optional QE adapter docs.

**Acceptance:** Round-trip k points and band energy reference, units and spin shape; missing method metadata yields unqualified import; distinguish synthetic vs actual electronic calculation; no bandgap from LJ; external native claim requires real run.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### K2 — Material property transfer and multiphysics

**Dependencies:** K1,H1,J3,C4.  
**Requirement trace:** R11,R12.

**Implementation:** Define temperature/pressure/frequency-dependent property tables with interpolation domain, frame and uncertainty. Provide explicit neutral packets for AetherPhysics/Thermo/EM/Geometry/Molecule; property consumers choose model and reject out-of-range data.

**Deliverables:** property exchange adapters, packet schemas and conformance fixtures.

**Acceptance:** Tensor/frame and SI values preserved; table interpolation within domain checked on analytic linear law; extrapolation disabled by default; thermal/EM property missing stays unknown; native adapter cannot be claimed from neutral packet alone.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### K3 — Parametric design and uncertainty study

**Dependencies:** K2,I4,J4.  
**Requirement trace:** R11,R12.

**Implementation:** Generate bounded deterministic sweeps and seeded samples, expose objective/constraints to Optimization and observations to Statistics; distinguish parameter uncertainty, numerical error and model discrepancy. No automatic materials discovery claim.

**Deliverables:** sweep service, results table, neutral optimization/statistics packets.

**Acceptance:** Reproducible sample IDs, failed points retained and excluded with reason; known quadratic objective and analytic variance fixture; no optimization outside model validity; separate held-out validation from fit; compare native integration only after inspection.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### K4 — Advanced scientific authoring and evidence packets

**Dependencies:** K2,K3,E4.  
**Requirement trace:** R11,R12.

**Implementation:** Build multi-panel crystal/diffraction/elastic/phonon plate, linked annotations, camera and physical-time tracks, export source-aware assets for MathStudio/Scholar/media engines. Include conditions, uncertainty and input/output hashes.

**Deliverables:** composer, evidence JSON, SVG/PNG/MP4 sample, adapter contracts.

**Acceptance:** Every panel links to exact run/quantity/units; caption distinguishes computed and measured; frame provenance and hashes verified; importing into a consumer only asserted after tested adapter; no dependency on media engine for local export.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### K5 — Ecosystem integration qualification

**Dependencies:** K1,K2,K3,K4,F2.  
**Requirement trace:** R11,R12.

**Implementation:** Inspect actual neighboring revisions in implementation session, match neutral schemas, implement only local-side adapters where possible, test native paths read-only against accessible versions; record unsupported and conflicts.

**Deliverables:** K compatibility matrix, source/target revision pins, conformance suite.

**Acceptance:** Each declared integration either actual tested versioned adapter or explicitly neutral-only/unverified; no dependency cycles, no neighbor mutations; replay full evidence packet without network; source hashes and property units validated.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).


### Campaign L — Scalability and advanced qualification

#### L1 — Scalable neighbor and trajectory pipeline

**Dependencies:** I5,J5,K5,F4.  
**Requirement trace:** R11.

**Implementation:** Profile realistic workloads; stream/chunk trajectory storage and neighbor descriptors, use bounded memory and deterministic chunk order, resumable checkpoints with actual integrator state including RNG for stochastic runs.

**Deliverables:** chunked storage, benchmark workloads, recovery tests.

**Acceptance:** Same physics/results as nonchunked on small fixture; interrupted run resumes only from verified compatible checkpoint with exact step and RNG state; mismatched parameters reject; memory scales with chunk cap, no silent dropped samples.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### L2 — Optional acceleration and backend parity

**Dependencies:** L1,I2.  
**Requirement trace:** R11.

**Implementation:** Evaluate ASE optimized paths, Numba/CuPy only where measured bottleneck warrants; optional backend capability and deterministic CPU reference. Qualify precision and transfer costs, no mandatory GPU.

**Deliverables:** backend matrix, parity tests and raw benchmarks.

**Acceptance:** Compare same image rules, cutoffs, steps and precision; force/energy/stress within predeclared budgets; absent GPU explicit fallback only if user selected auto, logged; no speedup claim without measured end-to-end equivalence.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### L3 — Research reproducibility and data packaging

**Dependencies:** L1,K4.  
**Requirement trace:** R11,R10.

**Implementation:** Package immutable studies, actual dependencies, seeds, initial states, external binaries/potential hashes, license metadata, raw traces, result hashes, exact command and machine. Add archive verifier and schema migrations.

**Deliverables:** study packages, verifier, migration tests, provenance docs.

**Acceptance:** Offline restore reproduces selected outputs within declared tolerance, corrupt/missing asset detected, malicious archive rejected; external dependency not bundled without permission; unknown licenses clearly blocked for distribution.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### L4 — Advanced benchmark and adversarial matrix

**Dependencies:** L2,L3,G5,H5,I5,J5,K5.  
**Requirement trace:** R11,R09,R10.

**Implementation:** Run all advanced science/interop/backend gates and regression against A–F, reference fixtures, stress/resource tests, license and cross-platform optional matrix. Record common-cause evidence; compare actual mature library baseline only.

**Deliverables:** advanced CI, raw logs, performance and falsification reports.

**Acceptance:** All claimed advanced features have executed evidence on declared platform; no core regressions, no hidden skips, unsupported capability not promoted; benchmark scope and uncertainty documented; any numerical contract failure blocks claim.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).

#### L5 — Research edition closure and successor handoff

**Dependencies:** L4,F5.  
**Requirement trace:** R11,R10,R12.

**Implementation:** Independently audit all 60 gates and requirement traceability, preserve refutations, release scope, compatibility, unresolved scientific assumptions and rollback. Deliver final research edition docs and next roadmap, no automatic publication.

**Deliverables:** A–L ledger, evidence manifest, README, release candidate and successor checkpoint.

**Acceptance:** 60 work packages accounted for; all hard applicable gates verified or explicitly open and release scope narrowed/blocked; actual revision and CI evidence recorded; no claim of industrial qualification, SOTA or real-material validation without independent evidence.

**Gate state:** OPEN (future implementation; retain raw evidence and failing witnesses).


## 7. Implementation execution and interoperability handoff

### 7.1 Sprint routing and scientific gates

Day 1 target: A1–A5, B1–B5, C1–C5, D1–D5. Day 2 target: E1–E5, F1–F5. These are scheduling targets only: if a hard gate fails, retain the failure and repair before qualifying. A1 verifies actual repository and supported dependency combinations; no broad refactor of unrelated existing code. Build the scientific kernel before UI styling. B and C can be developed on independent branches after A; D depends on B/C conventions. Keep F5 as a closure gate, not a feature dumping ground. Run scoped tests on each subcampaign and integrated smoke at the end of B/C/D/E; run native CI matrix on actual integrated candidate before qualification. Record branch/head and CI run ID. Initial release may be delivered as an explicitly unqualified development candidate if work is unfinished, but do not change gate criteria or mark incomplete functionality as implemented.

G–L execution starts from a verified F5 baseline or an explicit repair of its open gates. G and H may begin independently after F; I depends on G1 for defect supercells, J on I1 for calculator provenance, K on completed prerequisite services, L on actual integrated evidence. Preserve core compatibility, import optional packages lazily and use installed-backend probes. No automatic merge, tag, public release, license change or remote mutation outside user's authorized scope. Work can use local branches, commits and draft PRs only when explicitly authorized by implementation-session instructions and available tools. If tools cannot perform a requested check, record the missing evidence, command and reason, never simulate CI.

### 7.2 Neutral integration contract

All transfers use `aether.exchange.v1` envelope with `schema_version`, `kind`, `producer`, `producer_version`, `run_id`, `input_sha256`, `status`, `payload`, `artifacts` (relative paths, media types, SHA-256, byte count, array shape/dtype and units), `provenance` and `limitations`. Scientific payload has versioned units, physical frame, domain and source. Schema major incompatibility is a hard rejection. Consumer must not infer unspecified assumptions; conversion or projection emits a new derived artifact with parent hash. Example: a cubic stiffness packet carries `quantity=elastic_stiffness`, 6×6 Pa array, Voigt ordering, engineering strain, tensile-positive stress, Cartesian basis matrix, temperature/pressure as known or unknown, and status MODEL_COMPUTED or USER_ASSUMED as appropriate. Do not send the array as an unnamed table of numbers. Structure packet retains row-cell Å convention, periodic flags, site IDs, image mapping, occupation and original source hash. Evidence packet references the actual frozen run, method, input/output checksums, numeric residuals, captions and source licenses. Never present neutral format compliance as native adapter compatibility.

| Consumer | Export/import scope and acceptance |
|---|---|
| AetherGrid | Tabular sweep rows and experiment request manifests; stable run IDs, parameters, units and status per row; failed samples not replaced by zero. Round-trip a 3-point sweep and verify row identity and input hashes. |
| AetherMathStudio | Crystal coordinates, basis vectors, reciprocal points, tensor surfaces and explicit data plots; no reinterpretation of geometry units; compare 3 analytic points and one figure metadata record. |
| AetherScholar | Evidence packet, source IDs, numerical tables, actual SVG/PNG and methods; no automatically generated fake literature; verify artifact hash and source/method links after import. |
| AetherMolecule | Ordered atom IDs/species, Cartesian Å and optional cell, explicit periodicity and bond metadata only if supplied; conversion from molecule to crystal requires explicit cell; reject unsupported chemistry rather than guess. |
| AetherPhysics and Geometry | Constitutive tensors, density and meshes with frame/units, connectivity, conditions; no silent material law substitution, verify rotated tensor energy and length conversion. |
| AetherQuantum | Reciprocal lattice, fractional k-points, structure, externally computed band data and electronic method metadata; enforce 2π convention and energy reference. |
| AetherThermo and Electromagnetics | Selected solid thermal/mechanical or dielectric property records with state/frequency applicability and uncertainty; no automatic derivation of missing dielectric or conductivity data. |
| AetherOptimization and Statistics | Bounded parameter-domain and objective/constraint definitions, deterministic evaluation requests, raw observations with error categories and valid/failed masks; independent consumer-side check of sample IDs. |
| AetherNumerics | Future replacement of generic numerical routines only after equivalence test; no dependency cycle or mandatory unavailable engine. |

F2 qualifies neutral exchange independently. K5 qualifies actual accessible native adapters at pinned revisions, using local-only fixtures and no modification of neighboring repositories. Unknown consumer versions, inaccessible repos or incompatible schemas are recorded as UNVERIFIED or UNSUPPORTED, not as success.

## 8. Repository agent instructions

### 8.1 Complete AGENTS.md (copy into target repository)

```markdown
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
```

### 8.2 Complete CLAUDE.md (copy into target repository)

```markdown
# CLAUDE.md — AetherMaterials execution instructions

Read AGENTS.md and the Master Implementation Handoff. They define scope, authority, scientific conventions and acceptance. Treat this file as an execution guide, not an override. Continue forward from the latest verified checkpoint, not from scratch. Inspect current tree and Git status, protect existing changes and never overwrite unrelated user work. Use available engineering skills only when actually accessible; never fabricate tool execution.

At session start identify target branch/head, current campaigns, prerequisite closure, hard open gates and existing install/test commands. If target is empty, scaffold the specified package and verify it on the actual environment. If existing code conflicts with contract, document the discrepancy and preserve compatibility where possible. Work in a minimal coherent slice: typed input → physics → independent test → service/CLI → real UI → installed validation. Read only relevant modules and evidence; do not repeatedly reread entire repository or document when checkpoint and changed sections suffice. Maintain concise machine-readable campaign ledger.

Scientific priorities: correct crystallographic row/reciprocal convention, stable site/image identity, periodic neighbor bounds in skew cells, declared occupancy restrictions, diffraction model label, engineering shear and stress sign, finite derivatives and ASE units, stable energy and convergence diagnostics. Prove small fixtures analytically or by independent enumeration; use finite differences for potential gradients and stress, refinement for dynamics. Never fit a material result by altering expected answers to match production code. Correct an erroneous reference only by separate derivation and record the reason. No hidden clipping, regularization, fallback or fabricated material values.

Use mature scientific libraries. Avoid rewriting ASE, spglib or CIF parsing. Optional LAMMPS, phonopy, pymatgen and GPU only in designated advanced campaigns with versioned semantics, licensing and actual capability tests. No internet calls during application use, no paid APIs or Blender. All optional failures must leave core operational. Keep data immutable and unit/provenance metadata attached; validate all untrusted inputs and local path access. Use real UI and actual exports; animation reflects frozen data or explicitly labeled presentation only.

Execute A1–F5 in dependency order. Use scoped tests during implementation; run complete CI at integration and release gates, not after every trivial edit. Capture logs, artifact hashes and CI identifiers from actual execution. If red, inspect root cause and fix; rerun affected tests, then integrated checks. Do not disable tests to achieve green status. On missing tools or inaccessible repository, state limitation and deliver local evidence, without assuming pass. G1–L5 execute only when requested, preserving A–F. No permission to modify neighboring repos. No release, relicense, merge or destructive operation without explicit authorization.

Before handoff, report: campaign IDs, requirement mapping, changed files, commits/PRs if actually created, verification commands/results, numerical tolerances, failures and limitations, native-platform CI scope, next open package. User's two-day sprint is aspirational; evidence is mandatory. Do not claim completion based on code generation alone.
```

## 9. Copy-ready implementation prompts

### 9.1 Initial execution

```text
Execute the attached AetherMaterials Master Implementation Handoff end to end.

Activate Trillion Protocol.

Use UCS-Pro R7, Trillion Developer++, Algorithm Foundry, Cognitive Expansion Operator v2.0, OmO Controller, Aether Synthesis, Adversarial Reviewer, Assurance Kernel and any other relevant available skills.

Target repository:
https://github.com/SaridakisStamatisChristos/AetherMaterials

Inspect the actual repository, branch, code, instructions and CI. Implement Campaigns A–F in full, covering A1–F5 (30 subcampaigns). Follow core-code-first. Reuse mature scientific libraries, especially ASE, spglib, Gemmi, NumPy and SciPy. Deliver a genuinely usable local-first, offline, CPU-capable materials-science workstation with native Windows/Ubuntu support, Python SDK, CLI, editable experiments and exceptional scientific visualization and animation.

Preserve crystallographic, periodic-image, diffraction, tensor, force, stress, unit, conservation, model-validity, provenance and reproducibility contracts. Execute independent numerical, adversarial, property and regression tests. Use scoped verification during development and reserve full integrated CI for final qualification. No placeholders, fabricated benchmarks, superficial functionality or weakened verification gates. Clearly distinguish teaching models and computational predictions from observed material properties. Complete all initial release requirements before declaring v1.0 qualified. Preserve G–L for subsequent expansion. Do not modify neighboring repositories.
```

### 9.2 Expansion execution (after A–F)

```text
Continue AetherMaterials from its actual verified A–F checkpoint. Attach and follow the Master Implementation Handoff. Activate Trillion Protocol and use UCS-Pro R7, Trillion Developer++, Algorithm Foundry, Cognitive Expansion Operator v2.0, OmO Controller, Aether Synthesis, Adversarial Reviewer, Assurance Kernel and relevant available skills. Target: https://github.com/SaridakisStamatisChristos/AetherMaterials . First inspect main, branch/head, evidence and CI. Close unresolved core gates before promoting an advanced release. Execute G1–L5 in full according to dependency graph, preserving baseline functionality. Qualify advanced crystallography, disorder, anisotropy, mechanics, atomistic backends, defects, phonons, phase stability, property transfers and scalable research workflows. Use actual licensed optional packages and capability tests, keep CPU reference authoritative, no mandatory GPU. Use independent numerical reference and adversarial tests, installed native cross-platform CI, measured benchmarks and explicit evidence ledger. No silent fallbacks, false measured-property claims or unverified native integrations. Do not modify neighboring repositories or automatically release/merge without user authority. Stop only with actual qualified results or explicit unresolved gates and precise continuation action.
```

## Appendix A — Executed independent reference calculations

The following self-contained Python harness was executed during handoff preparation using Python 3.13.5, NumPy 2.3.5 and SciPy 1.17.0 in the available local environment. It checks small analytical and arithmetic fixtures and a separately assembled spring matrix, force finite differences, phase hull via linear programming, and velocity-Verlet timestep behavior. This is NOT a test against future AetherMaterials application code, ASE, spglib, pymatgen, phonopy, LAMMPS, platform installers or UI. Core supported Python versions still need qualification. Two initially mis-entered numeric reference constants (FCC density and Bragg angle) were corrected from the stated formula using Decimal arithmetic and a separately evaluated math expression; tolerances were not relaxed. A campaign-table generation delimiter collision in C3 and J2 was repaired before structural audit, not a scientific change. Reference fixture code can be copied into `tests/reference/handoff_reference.py` as a standalone baseline and then used to write actual production-facing tests. Some checks are pure arithmetic sanity checks, not independent full solver validations.

```python
"""Independent small-domain reference calculations; not application tests."""
import itertools as it
import math
import sys
import numpy as np
import scipy
from scipy.optimize import linprog
from numpy.testing import assert_allclose as close

passed=[]
def check(name, actual, expected, rtol=1e-10, atol=1e-10):
    close(actual, expected, rtol=rtol, atol=atol)
    passed.append(name)
    print(f'PASS {name}: {np.asarray(actual)}')

rng=np.random.default_rng(20261204)
sc=np.array([[0,0,0.]])
bcc=np.array([[0,0,0],[.5,.5,.5]])
fcc=np.array([[0,0,0],[0,.5,.5],[.5,0,.5],[.5,.5,0]])
dia=np.vstack((fcc,fcc+.25))
images=np.array(list(it.product(range(-2,3),repeat=3)))
def shell(basis,A):
    d=(basis[:,None,:]+images[None,:,:]-basis[0])@A
    r=np.linalg.norm(d.reshape(-1,3),axis=1); r=r[r>1e-10]
    return r.min(),np.count_nonzero(np.isclose(r,r.min(),rtol=1e-10,atol=1e-10))
for name,basis,r,n in [('SC',sc,1,6),('BCC',bcc,math.sqrt(3)/2,8),('FCC',fcc,math.sqrt(.5),12),('diamond',dia,math.sqrt(3)/4,4)]:
    check(name+' first shell',shell(basis,np.eye(3)),[r,n])
a=np.array([[1.,0,0],[-.5,math.sqrt(3)/2,0],[0,0,math.sqrt(8/3)]])
check('ideal HCP coordination',shell(np.array([[0.,0,0],[2/3,1/3,.5]]),a),[1,12])
A=np.array([[3.,0,0],[1.,4,0],[.5,.2,5]])
B=2*np.pi*np.linalg.inv(A).T
check('reciprocal identity',A@B.T,2*np.pi*np.eye(3))
check('cubic d111',2*np.pi/np.linalg.norm(np.ones(3)@(2*np.pi/4*np.eye(3))),4/math.sqrt(3))
check('FCC density kg/m3',4*63.546*1.66053906660e-27/(3.615**3*1e-30),8934.544213452577,rtol=1e-10)
check('supercell volume ratio',np.linalg.det(np.diag([2,3,4])@A)/np.linalg.det(A),24)
A2=np.array([[1.,0,0],[.9,.2,0],[0,0,1.]])
s=np.array([.49,.49,0])
check('skew minimum image counterexample',np.linalg.norm((s+images)@A2,axis=1).min(),np.linalg.norm((s-[0,1,0])@A2))
assert np.linalg.norm(s@A2)>np.linalg.norm((s-[0,1,0])@A2)
for name,basis,h,expected in [('BCC 100',bcc,[1,0,0],0),('BCC 110',bcc,[1,1,0],4),('FCC 110',fcc,[1,1,0],0),('FCC 111',fcc,[1,1,1],16),('diamond 222',dia,[2,2,2],0),('diamond 220',dia,[2,2,0],64)]:
    check(name+' intensity',abs(np.exp(2j*np.pi*(basis@h)).sum())**2,expected)
check('Bragg 2theta degrees',np.degrees(2*np.arcsin(1.5406/(2*4/math.sqrt(3)))),38.96873821328759,rtol=1e-9)
E,nu=200.,.25
mu=E/(2*(1+nu)); la=E*nu/((1+nu)*(1-2*nu)); K=la+2*mu/3
check('isotropic shear/bulk GPa',[mu,K],[80,400/3])
e=np.diag([.001,0,0]); stress=la*np.trace(e)*np.eye(3)+2*mu*e
check('uniaxial strain stress GPa',np.diag(stress),[.24,.08,.08])
e=np.array([[0,.005,0],[.005,0,0],[0,0,0]])
stress=2*mu*e
check('engineering shear stress GPa',stress[0,1],.8)
check('pure shear von Mises',np.sqrt(1.5*np.sum(stress**2)),.8*np.sqrt(3))
C=np.diag([200.,200,200,50,50,50]); C[:3,:3]+=100*(np.ones((3,3))-np.eye(3))
check('cubic isotropic modulus eigenvalues',np.linalg.eigvalsh(C),[50,50,50,100,100,400])
check('cubic aggregate E',9*(400/3)*50/(400+50),400/3)
Cbad=C.copy(); Cbad[:3,:3]=np.full((3,3),220.); np.fill_diagonal(Cbad[:3,:3],200.)
assert np.min(np.linalg.eigvalsh(Cbad))<0; passed.append('positive diagonal not stable'); print('PASS positive diagonal not stable')
err=[]
for _ in range(100):
    x=rng.normal(size=(3,3)); e=(x+x.T)/2000
    st=la*np.trace(e)*np.eye(3)+2*mu*e
    W=.5*np.sum(e*st)
    q,_=np.linalg.qr(rng.normal(size=(3,3)))
    er=q@e@q.T; sr=la*np.trace(er)*np.eye(3)+2*mu*er
    err.append(abs(W-.5*np.sum(er*sr)))
check('100 tensor rotation energy residuals',max(err),0,atol=1e-12)
check('energy density conversion',1.602176634e-19/1e-30/1e9,160.2176634)
eps,sig=.01,2.5; rm=2**(1/6)*sig
U=lambda r:4*eps*((sig/r)**12-(sig/r)**6)
dU=lambda r:24*eps*((sig/r)**6-2*(sig/r)**12)/r
check('LJ minimum energy and derivative',[U(rm),dU(rm)],[-eps,0])
for r in [2.7,3.0,4.0]:
    h=1e-5; check('LJ finite difference '+str(r),(U(r+h)-U(r-h))/(2*h),dU(r),rtol=1e-8,atol=1e-11)
r=3.0; h=1e-5; V=64
check('pair tensile stress derivative',(U(r*(1+h))-U(r*(1-h)))/(2*h*V),r*dU(r)/V,rtol=1e-8,atol=1e-11)
vs=np.arange(8.,13.); es=-5+.1*(vs-10)**2
p=np.polyfit(vs-10,es,2); v0=10-p[1]/(2*p[0]); check('quadratic EOS V0,B0',[v0,2*p[0]*v0],[10,2])
def verlet(dt):
    x,v=1.,0.; E0=.5; drift=0
    for _ in range(round(10/dt)):
        v-=dt*x/2; x+=dt*v; v-=dt*x/2
        drift=max(drift,abs((x*x+v*v)/2-E0))
    return drift
ratio=verlet(.02)/verlet(.01); assert 3.9<ratio<4.1
passed.append('Verlet second-order energy drift'); print('PASS Verlet second-order energy drift:',ratio)
check('wrapped crossing MSD',(1.1-.9)**2,.04)
# Harmonic chain eigenvalues from explicit periodic spring matrix.
n=8; mat=2*np.eye(n)-np.roll(np.eye(n),1,axis=1)-np.roll(np.eye(n),-1,axis=1)
check('harmonic chain squared frequencies',np.linalg.eigvalsh(mat),np.sort(4*np.sin(np.pi*np.arange(n)/n)**2))
check('defect formation eV',-94-(-100)-(-1)*(-5),1)
check('symmetric slab excess eV/A2',(-90-20*(-5))/(2*10),.5)
fit=linprog([0,-.2,0],A_eq=[[1,1,1],[0,.5,1]],b_eq=[1,.25],bounds=(0,None),method='highs')
assert fit.success
check('phase hull energy above hull',-.05-fit.fun,.05)
check('classical harmonic variance',1/4,.25)
print('ENV',sys.version.split()[0], 'numpy',np.__version__,'scipy',scipy.__version__)
print('TOTAL',len(passed))

```

### A.1 Observed reference output

```text
PASS SC first shell: [1. 6.]
PASS BCC first shell: [0.8660254 8.       ]
PASS FCC first shell: [ 0.70710678 12.        ]
PASS diamond first shell: [0.4330127 4.       ]
PASS ideal HCP coordination: [ 1. 12.]
PASS reciprocal identity: [[ 6.28318531e+00  0.00000000e+00  0.00000000e+00]
 [ 0.00000000e+00  6.28318531e+00  0.00000000e+00]
 [-5.55111512e-17 -2.77555756e-17  6.28318531e+00]]
PASS cubic d111: 2.3094010767585034
PASS FCC density kg/m3: 8934.544213452575
PASS supercell volume ratio: 24.000000000000014
PASS skew minimum image counterexample: 0.10660675400742675
PASS BCC 100 intensity: 1.4997597826618576e-32
PASS BCC 110 intensity: 4.0
PASS FCC 110 intensity: 0.0
PASS FCC 111 intensity: 16.0
PASS diamond 222 intensity: 2.1596540870330746e-30
PASS diamond 220 intensity: 64.0
PASS Bragg 2theta degrees: 38.96873821328758
PASS isotropic shear/bulk GPa: [ 80.         133.33333333]
PASS uniaxial strain stress GPa: [0.24 0.08 0.08]
PASS engineering shear stress GPa: 0.8
PASS pure shear von Mises: 1.385640646055102
PASS cubic isotropic modulus eigenvalues: [ 50.  50.  50. 100. 100. 400.]
PASS cubic aggregate E: 133.33333333333334
PASS positive diagonal not stable
PASS 100 tensor rotation energy residuals: 8.673617379884035e-19
PASS energy density conversion: 160.21766339999996
PASS LJ minimum energy and derivative: [-1.00000000e-02  9.49532419e-18]
PASS LJ finite difference 2.7: -0.014582923614069735
PASS LJ finite difference 3.0: 0.008846773365701194
PASS LJ finite difference 4.0: 0.0031499530451454395
PASS pair tensile stress derivative: 0.00041469250028667394
PASS quadratic EOS V0,B0: [10.  2.]
PASS Verlet second-order energy drift: 3.9998512376735693
PASS wrapped crossing MSD: 0.04000000000000003
PASS harmonic chain squared frequencies: [-6.59194921e-17  5.85786438e-01  5.85786438e-01  2.00000000e+00
  2.00000000e+00  3.41421356e+00  3.41421356e+00  4.00000000e+00]
PASS defect formation eV: 1
PASS symmetric slab excess eV/A2: 0.5
PASS phase hull energy above hull: 0.05
PASS classical harmonic variance: 0.25
ENV 3.13.5 numpy 2.3.5 scipy 1.17.0
TOTAL 39
```


## Appendix B — Structural and assurance audit

Observed structural audit: 60 unique ordered IDs A1–L5; exactly five subcampaigns per campaign; each contains dependencies, requirement trace, implementation, deliverables, measurable acceptance and OPEN gate status; 172 unique prerequisite relationships (unique per dependent), all point to earlier valid IDs; acyclic by strict topological order; transitive closure of F5 includes all 30 A–F packages and closure of L5 includes all 60. No missing release coverage. Reference harness: 39/39 small reference check groups passed, including 100 seeded rotations. This confirms document structure and executed reference arithmetic only. Mathematical review also establishes explicit domain restrictions and corrective falsifiers, not general proof of production algorithms.

| Evidence item | Status |
|---|---|
| Campaign IDs, prerequisite DAG, closure and field presence | VERIFIED (document structural checks) |
| Reference calculations in Appendix A | VERIFIED (bounded reference harness) |
| AetherMathStudio and AetherScholar README inspection | OBSERVED (documented boundaries; not native API tests) |
| Other neighboring repositories and target source | UNVERIFIED (README requests returned 404) |
| ASE/spglib/pymatgen/phonopy/scikit-fem execution | UNVERIFIED (not installed in reference environment) |
| Gemmi integration | UNVERIFIED (available module observed, not qualified import implementation) |
| Actual application code, tests, platform installs, UI, CI, measured performance | OPEN / UNVERIFIED (implementation not requested in this session) |
| Native ecosystem compatibility, advanced external solvers and GPU | OPEN / UNVERIFIED |

Decisions without explicit user technology selection: choose ASE/spglib/Gemmi as required scientific adapters, teaching unit-scatterer diffraction before physical XRD, local browser with FastAPI, native wheel matrix Python 3.11/3.12, optional LAMMPS/phonopy/pymatgen/scikit-fem, bounded initial mechanics and MD, proposed Apache-2.0 subject to existing license and owner review. Treat these decisions as replaceable only with equivalent verified scientific and operational contracts. No repository modifications made. Next action: execute A1 in the separate implementation session; next Wave III specification: AetherBio.
