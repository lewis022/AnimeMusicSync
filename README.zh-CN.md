# AnimeMusicSync v0.4.1 季番歌单助手

默认收录 OP、ED 和正片用过的插曲、角色歌、单曲附属曲。看番时听到并识别的歌曲可由本人确认。仅同专辑先待核，排除无关歌曲和纯配乐。沿用原歌单名。

[English](README.md) · [AI 与 Python 分工详解](WORKFLOW.zh-CN.md) · [使用规则](SKILL.md) · [验收记录](TESTING.md)

输入「收集 2025 年春季番歌曲，含插曲、角色歌和 B 面曲，使用国区，只预览」，让 AI 核对播出范围、官网署名和录音版本。Python 按作品日文名、用途（OP、ED、IN、CHAR、CW）和曲序排序，按 ISRC 合并同一录音。明确要求保存时自动新建歌单并回读，无需再次确认。


以 Oto Atlas 为主表，Anime Music Ranking 补缺。Python 冻结首稿，AI 抽查作品和用途，复核后发专辑、首发单曲及地区目录，修正后复测。分开报告首测与复测，无参考样本不报命中率。详见 [自验流程](SKILL.md#self-check)。

## 安装一次

需要能执行本地命令和联网检索的 Agent、Python 3.10 以上（含 venv）。同步需要有效 Apple Music 订阅。

[下载 ZIP](https://github.com/lewis022/AnimeMusicSync/archive/refs/tags/v0.4.1.zip)，解压后将文件夹改名为 anime-music-sync，整个放进客户端的技能目录。Codex 可放在 ~/.agents/skills/ 下，确保文件路径为 ~/.agents/skills/anime-music-sync/SKILL.md，重新开一个会话。

请按顺序执行各阶段。首次联网操作或运行 `python3 run.py test` 时，启动器会在 `~/.anime-music-sync/` 下安装依赖。Python 次版本或依赖清单变化后会使用新环境。安装中断时，等进程退出后再运行原命令，保留锁文件和 ready 标记。歌单写入中断时先核对保存状态。

## 直接对 Agent 说

- 帮我收集 2026 年 7 月动漫的 OPED 保存到 Apple Music。
- 把去年全年的动画主题曲保存到 Apple Music，按季度分开。
- 只预览 2018 年冬季番，不要保存。

1–3 月归冬季，4–6 月归春季，7–9 月归夏季，10–12 月归秋季。连续半年番全部归首季。支持不同年份，数据完整性取决于可查资料。

首次运行自动创建独立环境并安装依赖。Agent 核查来源、播出时间与歌曲版本，脚本自动识别账户地区、查曲、去重、排序和回读。明确要求保存即授权本次新建歌单，默认归入 anime_song，缺失时新建文件夹。仅收集不会写入。无需手动填表、输入命令或复制摘要。

登录由 [applemusic-mcp](https://github.com/epheterson/applemusic-mcp) 提供。按需在浏览器登录，系统可能要求 Safari 自动化授权或 Chrome。不要发送令牌。每个系统用户使用一个账号，避免并发。保留 ~/.anime-music-sync 内的断点。已有同名冲突、写入结果未知时停止，避免重复建单。来源缺失时会报告缺口。

本流程需要 Agent 执行检索与判断。仅下载或双击文件不会自动运行。[实测范围](TESTING.md) · [英文说明与架构](README.md)

## AniList 限流与续采

同一进程的 AniList 请求至少间隔 3 秒，额度低时自动减速。遇到 HTTP 429，先收集独立榜单，再按服务器指示恢复。没有有效时间时依次等待 65、130、260 秒。三次重试仍失败时保留进度，稍后重跑同一季度。已完成的历史分页可复用，当季隔日重新采集，完成后替换旧快照。缺页时只可参考已有数据，不算整季完成。此逻辑不重试 Apple Music 写入。
