# v0.1.0 verification · 2026-12-15

| Scenario | Observed |
|---|---|
| macOS, Python 3.14.7, fresh virtual environment | Dependencies installed and authentication module imported |
| Synthetic demo vs original selection function | Both returned 1, 2 in order |
| Six unit tests | Sorting, duplicate suppression, quarter routing, B exclusion, ambiguous names, approval failure, wrong order, readback recovery and timeout handling covered with mocks |
| Existing CN session | Read-only search and single-song preflight passed after removing an unsupported limit parameter |
| Historical private implementation | 96/96 ordered IDs matched on one playlist. This measures write fidelity only. It does not establish season coverage or validate writes in this release. |

Run the commands in README to reproduce the offline cases. No live write was performed with this distribution. Full-season collection, other storefronts, Windows, Linux and automatic discovery in Codex and DeepSeek Harness remain unverified for this release. Site markup, rate limits and session expiry can interrupt collection. No personal library snapshots or source datasets are distributed.
