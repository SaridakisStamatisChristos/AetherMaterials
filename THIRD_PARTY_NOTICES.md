# Dependency and distribution status

Core dependencies are separately installed from upstream distributions. NumPy, SciPy, ASE, spglib, Gemmi, Pydantic, FastAPI, Uvicorn, Matplotlib and their transitive dependencies are not vendored. Direct requirements are pinned in pyproject.toml; native qualification generates actual wheel SHA-256 locks, platform metadata, exact distribution license inventory and CycloneDX SBOM. The inventory reports installed distribution metadata rather than guessing SPDX terms for unknown packages.

ASE is LGPL. No copied ASE source or binary is included in this repository. Optional FFmpeg/ffprobe are separately installed by the user or CI; no encoder executable is bundled. Matplotlib and Chromium are upstream installed packages; no copied third-party fonts, JavaScript CDN assets, proprietary material database, pseudopotential or parameter dataset is redistributed. Gallery structures and values are synthetic or generic modeled fixtures.

Prepared wheelhouses are local install assets, not published combined distributions. Any future redistribution of a wheelhouse, third-party binaries or material datasets requires artifact-specific license review, retention of upstream license texts and notices, and fulfillment of applicable source or other obligations. No automatic release or bundled distribution is authorized here.

A09 of the master handoff reserves original-work license selection to the owner. Apache-2.0 is proposed, not granted by this document. Until approved, no original-code license grant is asserted.
