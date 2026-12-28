# v0.4.1 verification

35 offline tests passed on macOS with Python 3.12. Simulated AniList responses cover pacing, quota, cooldown persistence, retry limits and page recovery. No live rate limit or Apple Music write was triggered. Windows remains unverified.

# v0.4.0 verification

macOS · 31 offline tests passed. Three new tests cover source labels, role ordering, duplicate recordings, usage evidence and rejection of unsupported roles. Fixtures verify the rules only. No live Apple Music login, playlist writes, Windows or Linux tests.

# v0.3.1 verification

macOS, 28 offline tests passed. Skill metadata validated. SKILL.md dropped from 7,354 to 1,515 Unicode characters including whitespace. The test ceiling is 2,000. Language changes affect token counts.

- Intent and dates: monthly and annual routing, conditional and negative requests, plan templates.
- Collection: source priority, outage reporting and two-cour ownership. Official credits, aliases, source sufficiency and split seasons still need agent research.
- Review: metadata, duplicate protection, frozen comparison, catalog conflicts, changed drafts, missing evidence and preview isolation. Scope is an agent attestation. Tests cannot prove real catalog completeness or correct artistic attribution.
- Delivery: mocked login and writes, pending state, ordering and readback. No live account, playlist writes or Windows/Linux verification in this patch.

# v0.3.0 verification · 2026-12-19

macOS local run of the 23 offline tests passed. Live public chart parsing for winter 2024 returned 126 primary and 114 supplemental rows, 169 merged usages before alias review. These are parser checks, not coverage or accuracy measurements. Synthetic tests exercise frozen scoring, changed reviews, missing references and catalog conflicts. No private data is bundled. No live login, playlist mutation or Windows/Linux run in this release.

# v0.2.1 verification · 2026-12-16

On macOS with Python 3.14.7, a fresh isolated installation and repeat dependency checks succeeded. `python3 run.py test` passed 18 tests. Five installer tests use subprocesses with simulated package installation to check concurrent startup, termination, failed installation, invalid dependencies and marker recovery. The offline July 2026 plan selected Q3 without saving. Preview returned IDs 1 and 2 in order.

Skill metadata validation passed. Windows and Linux, live login and playlist writes were not exercised in this release.

# v0.2.0 verification · 2026-12-15

- macOS, Python 3.14.7. Empty temporary home, launcher created a virtual environment and installed dependencies without prompts. The offline synthetic preview returned ordered IDs 1 and 2.
- Codex CLI 0.177.4 app-server skills/list returned anime-music-sync enabled in an isolated profile. DeepSeek Harness 0.2.2-rc.5 headless profile loaded with filesystem skill components. DSH discovery and model-driven execution were not verified.
- Existing session, read only. Detected CN, catalog search returned 12 candidates. One AniList series and three MAL credit entries were retrieved. Candidate count does not establish accuracy or coverage.
- 13 tests cover months, relative years, annual and cross-year routing, two-cour ownership, save intent, login and expiry mocks, deduplication, rejection, interrupted writes and ordered recovery. Run python3 -m unittest discover -s scripts with dependencies installed.
- No live account mutation. Interactive login from a clean account, end-to-end autonomous season runs, links on devices, non-CN accounts, Windows and Linux are unverified. Shell policies, missing Python, permissions, MFA, rate limits and source gaps can require intervention. The agent must perform the review. The launcher alone cannot infer a recording from credits.

## v0.1.0 verification · 2026-12-15

| Scenario | Observed |
|---|---|
| macOS, Python 3.14.7, fresh virtual environment | Dependencies installed and authentication module imported |
| Synthetic demo vs original selection function | Both returned 1, 2 in order |
| Six unit tests | Sorting, duplicate suppression, quarter routing, B exclusion, ambiguous names, approval failure, wrong order, readback recovery and timeout handling covered with mocks |
| Existing CN session | Read-only search and single-song preflight passed after removing an unsupported limit parameter |
| Historical private implementation | 96/96 ordered IDs matched on one playlist. This measures write fidelity only. It does not establish season coverage or validate writes in this release. |

Run the commands in README to reproduce the offline cases. No live write was performed with this distribution. Full-season collection, other storefronts, Windows, Linux and automatic discovery in Codex and DeepSeek Harness remain unverified for this release. Site markup, rate limits and session expiry can interrupt collection. No personal library snapshots or source datasets are distributed.
