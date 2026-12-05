# Qualification witness — 2026-12-05

Qualified source: `b6a3003984735aebf6ae8053d5bb6dc6bd1cf420`. Native run [47567911936](https://github.com/SaridakisStamatisChristos/AetherMaterials/actions/runs/47567911936). Scoped run [47567908162](https://github.com/SaridakisStamatisChristos/AetherMaterials/actions/runs/47567908162). Four native CI jobs were independently checked via job logs and actual downloaded artifact archives. Each JUnit suite has 80 tests, 0 failures, 0 errors, 0 skips. Each offline smoke executes all 16 gallery entries and repeats a frozen seeded NVE result; setup uses exact hash-locked no-index wheel installation. The local Python audit hook and browser route guard deny external runtime access. This is not a system-wide OS network sandbox.

| OS / Python | Job | Artifact | validation p95 ms | orbit p95 fps |
|---|---:|---:|---:|---:|
| Ubuntu 24.04 / 3.11 | 145823791801 | 15952359168 | 45.8 | 59.88 |
| Ubuntu 24.04 / 3.12 | 145823791628 | 15952947736 | 46.3 | 59.88 |
| Windows 2022 / 3.11 | 145823791855 | 15952888238 | 8.9 | 59.52 |
| Windows 2022 / 3.12 | 145823791435 | 15952104591 | 6.5 | 59.88 |

Actual artifact `trajectory.mp4` SHA-256 agrees with each sidecar; ffprobe records H.264, yuv420p, 1920×1080, 150 frames at 30 fps, 5 s. JUnit and frame maps retained. Ubuntu 3.11 actual Chromium full-page screenshot and 1920×1080 figure were inspected; the previous dark z-axis label and stale banner were identified for repair in the new candidate. The original scientific figure and screenshot are in [qualification artifact 15952359168](https://github.com/SaridakisStamatisChristos/AetherMaterials/actions/runs/47567911936/artifacts/15952359168).

Worst observed nearest-rank p95 of five workloads: neighbor list 0.084863892 s (3 s target); 10,486-hkl 64-site diffraction 0.138413 s (2 s); 1080p plate 0.3740497 s (1 s); 256-site 1000-step NVE 25.9580897 s (90 s); 720p 150-frame publication 43.6029011 s (120 s). All targets met. Browser validation threshold 200 ms, orbit threshold 20 fps, all passed. Shared CI runners, no comparative speedup claim. Raw repeats, RSS, CPU metadata and dependency inventories in the original archives.

A new version-target patch follows this evidence; it must be requalified independently. G–L remain OPEN, no native neighbor adapters claimed.
