# AnimeMusicSync v0.4.1

Include in-show vocal inserts, character songs and B-sides by default. Episode credits, documented use or direct viewer recognition qualify. Album membership alone is insufficient. Exclude unrelated tracks and instrumental scores. Existing playlist names stay unchanged.

[中文说明](README.zh-CN.md) · [AI 与 Python 分工详解](WORKFLOW.zh-CN.md) · [Skill](SKILL.md) · [Test report](TESTING.md) · [MIT](LICENSE)

Turn a season of Japanese anime credits into a reviewed Apple Music playlist. The agent checks sources and selects recordings. Python searches the catalog, validates and orders the selections, then creates and verifies the playlist when requested.

> Try asking “Collect spring 2025 anime songs including in-show vocals for my JP account. Show missing recordings and stop at preview.”

```mermaid
flowchart TD
  A[Oto Atlas + Anime Music Ranking] --> B[Episode credits and in-show vocals]
  B --> C[Agent checks official sources and Apple catalog]
  C --> D[Python sorts and deduplicates]
  D --> E{Explicit save request?}
  E -->|No| F[Preview only]
  E -->|Yes| G[Create in folder]
  G --> H[Verify membership and ordered IDs]
```


Oto Atlas is the primary chart. Anime Music Ranking adds missing credits. The agent verifies work and role against official sources, checks catalog editions and reports first and corrected sample scores separately. No reference means no match percentage. See [self-check](SKILL.md#self-check).

## Install once

Use a shell-enabled agent with web access, Python 3.10+ including venv and an Apple Music subscription for sync. Download the [ZIP](https://github.com/lewis022/AnimeMusicSync/archive/refs/tags/v0.4.1.zip), extract it and rename the folder to **anime-music-sync**. Install the entire folder in your client's skills directory. For Codex use ~/.agents/skills/anime-music-sync/SKILL.md. Start a fresh session.

Run launcher stages one at a time. The first online stage or `python3 run.py test` installs dependencies under `~/.anime-music-sync/`. A changed Python minor version or requirements file selects a new environment. If installation stops, wait for the process to exit and rerun the command. Leave lock and ready files intact. For interrupted playlist writes, check the saved state before retrying.

## Just ask

- “Save summer 2026 anime openings and endings to Apple Music.”
- “Collect last year's anime themes and save to Apple Music.” Creates up to four playlists.
- “Preview spring 2019. Do not save.”

The agent manages dependencies, source research, batch catalog search and recording review. A direct save request authorizes new playlists in anime_song. It can create that folder. No second approval hash to copy. Collection alone never authorizes writing. The agent can handle other languages and normalize dates. This is an agent skill, not an unattended standalone chatbot.

[applemusic-mcp](https://github.com/epheterson/applemusic-mcp) (MIT, © 2024 Eric Pheterson) provides login. Complete sign-in in the browser if prompted. Safari permissions or Chrome and host approvals may be required. Never share tokens in chat. Keep ~/.anime-music-sync private. Use one account per OS profile and run one job at a time. Existing playlists are protected. Ambiguous writes stop for reconciliation.

## Developer checks

```sh
python3 run.py plan 'Save summer 2026 anime themes to Apple Music' --save
python3 scripts/sync.py preview example.json
python3 run.py test
```

Plan and preview run offline. The test command sets up dependencies on first use. See [verification and limits](TESTING.md) and [agent instructions](SKILL.md).

## AniList rate limits

Queries share a three-second minimum interval per process and slow down as quota runs low. During HTTP 429 cooldowns the collector can fetch independent charts. It follows server deadlines or waits 65, 130 and 260 seconds. After three retries, rerun the same quarter to resume. Historical pages are cached. Current-season scope refreshes daily and replaces the previous snapshot only on completion. Apple Music writes are excluded.
