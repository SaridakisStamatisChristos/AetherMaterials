# Native installation and reproducibility

Supported target matrix: Ubuntu 24.04 x86-64 and Windows Server 2022 x86-64 (desktop Windows Python wheels are compatible in principle, actual desktop Windows verification separate), Python 3.11/3.12. CPU only. No account, GPU, Node, or runtime downloads.

## Standard
- Ubuntu: `bash install.sh`, then `bash materials.sh doctor`.
- Windows: `powershell -ExecutionPolicy Bypass -File .\install.ps1`, then `.\materials.ps1 doctor`.

## Offline
On an internet-connected machine of the same OS, architecture and Python major/minor, install the build frontend once:
```text
python -m pip install build==1.2.2.post1
python scripts/wheelhouse.py prepare wheelhouse-core
```
Transfer the entire wheelhouse directory, including requirements.lock, platform.json and SBOM. On the offline machine:
```text
python scripts/wheelhouse.py install wheelhouse-core .venv
```
The installer verifies the recorded SHA-256 for each wheel and runs pip with --no-index and --require-hashes. Never use a Linux wheelhouse on Windows. The separate test wheelhouse is prepared using --test. The release workflow generates platform-specific locks as evidence artifacts; an online resolver is not equivalent to a frozen lock.

FFmpeg/ffprobe with H.264 support are optional for computation, required for video qualification. Install separately with your OS package manager; binaries are not vendored. No external runtime data fetch. The Python offline smoke audit blocks nonloopback DNS/connect; the Chromium test rejects nonlocal requests. This is application-level isolation, not an OS-wide sandbox.

Launch the local studio with `aethermaterials serve --workspace workspace --port 0`. The bound URL is printed; port 0 uses an available port. Use the console command or wrappers to launch without admin rights.
