# AnimeMusicSync

[中文说明](README.zh-CN.md) · [Skill](SKILL.md) · [Test report](TESTING.md) · [MIT](LICENSE)

Turn a season of Japanese anime credits into a reviewed Apple Music playlist. The agent checks sources and recording versions. Python controls selection, ordering, approval and readback.

> Try asking “Collect spring 2025 OP and ED songs for my JP account. Show missing recordings and stop at preview.”

```mermaid
flowchart TD
  A[AniList scope] --> B[MyAnimeList credits]
  B --> C[Agent checks official sources and Apple catalog]
  C --> D[Python sorts and deduplicates]
  D --> E{User approves exact plan?}
  E -->|No| F[Preview only]
  E -->|Yes| G[Create in folder]
  G --> H[Verify membership and ordered IDs]
```

## Install and try offline

Use Python 3.10+ and Git. Clone into a new directory. For a skill-aware client, place the full checkout under its skills directory as **anime-music-sync** and reload the client. The CLI also works independently.

```sh
git clone https://github.com/lewis022/AnimeMusicSync.git anime-music-sync
cd anime-music-sync
python3 scripts/sync.py preview example.json
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s scripts -v
```

Four fictional credits become two IDs, 1 then 2. The opening precedes the ending, one recording repeats and one belongs to spring. No account required. The example blocks sync.

## Review a season

```sh
python scripts/season.py 2025 1
python scripts/themes.py data/2025-winter-scope.json
cp example.json review.json
```

Use 1–4 for winter through fall. Clear the example themes first. Set year, season, region, folder and optional name. Follow [the review rules](SKILL.md). The two collectors checkpoint in data/. Reuse the same directory to resume or use a fresh one for new source data. Source gaps require review.

## Connect your own account

Use a valid Apple Music subscription. [applemusic-mcp](https://github.com/epheterson/applemusic-mcp) (MIT, © 2024 Eric Pheterson) supplies authentication as a dependency. Follow its [login guide](https://github.com/epheterson/applemusic-mcp/blob/main/docs/sign-in.md). On Mac sign into Apple Music in Safari first. Keep secrets local.

```sh
export APPLEMUSIC_LEVEL=api
applemusic-mcp login
applemusic-mcp status
python scripts/sync.py search review.json --query "title artist"
python scripts/sync.py preview review.json
```

For a reviewed new playlist only, change mode to **new**. Run the following check. It may propose creating a folder.

```sh
python scripts/sync.py check review.json
```

Only after explicit approval replace DIGEST with the returned hash.

```sh
python scripts/sync.py apply review.json --approved-sha256 DIGEST
```

The hash detects changes. Whoever controls the shell can issue approval. Use one account per OS profile and one run at a time. Keep ~/.anime-music-sync private and intact. On timeout run check and inspect the library before any further action. A pending record requires manual reconciliation. Never delete it to force a retry. No automatic repair, background scheduler or cover upload. Availability and login can change. See [tested limits](TESTING.md).
