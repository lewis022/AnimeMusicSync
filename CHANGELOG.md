# Changes

## v0.4.1

同一进程的 AniList 请求至少间隔 3 秒，额度低时自动减速。遇到 HTTP 429，先收集独立榜单，再按服务器指示恢复。没有有效时间时依次等待 65、130、260 秒。三次重试仍失败时保留进度，稍后重跑同一季度。已完成的历史分页可复用，当季隔日重新采集，完成后替换旧快照。缺页时只可参考已有数据，不算整季完成。此逻辑不重试 Apple Music 写入。


## v0.4.0 · 2026-12-24

- 默认收录 OP、ED 和正片使用的插曲（IN）、角色歌（CHAR）、单曲附属曲（CW / B 面曲）。同一录音只收一次。
- 新增三类需有片尾署名、分集核实、官方使用说明或观众本人确认。仅同专辑先待核。排除纯配乐、无关歌曲，不整张导入 OST，符合条件的演唱曲可单独收录。
- Collect in-show inserts, character songs and B-sides alongside openings and endings. Order by OP, ED, IN, CHAR and CW within each title and deduplicate recordings.
- For the three new roles, record usage evidence from credits, an episode, official confirmation or viewer recognition. Album membership alone is insufficient. Exclude instrumental scores and unrelated tracks. Assess soundtrack vocals individually.

## v0.3.1

- Shorten Skill instructions and generate quarterly review templates with plan.
- Matched finish requires a reviewed, self-checked draft. For saves set scope_verified=true only after checking full seasonal scope, remove mode and rerun selfcheck. Source-only collection and offline example preview remain available.

## v0.3.0 · 2026-12-19

- Add Oto Atlas and supplemental Anime Music Ranking credits.
- Add regional catalog self-check, frozen comparisons and repeatable sampling. Rerun search for older reviews missing catalog fields before saving.

## v0.2.1

Serialize concurrent installs, verify imports and versions before marking an environment ready, recover after interrupted setup and run tests via `python3 run.py test`. Existing account data and playlists are unchanged.

## v0.2.0

Agent-managed setup, browser login recovery, storefront detection, flexible seasons, annual requests, batch search and direct save intent. Existing v0.1 CLI retained.

## v0.1.0

First standalone Skill with seasonal discovery, configurable review, offline preview, approval checks and playlist readback.
