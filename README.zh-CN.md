# AnimeMusicSync 季番歌单助手

[English](README.md) · [使用规则](SKILL.md) · [验收记录](TESTING.md)

输入「收集 2025 年春季番 OP 和 ED，使用国区，只预览」，让 AI 核对播出范围、官网署名和录音版本。Python 按日文名、OP 优先、曲序排序，按 ISRC 合并同一录音。确认后才新建歌单并回读。

## 安装与演示

需要 Git 和 Python 3.10 以上。以下命令适用于 macOS 终端。支持 Skill 的客户端可将整个目录放进其技能目录，保留 anime-music-sync 目录名并重新加载。也可以直接运行命令行。

```sh
git clone https://github.com/lewis022/AnimeMusicSync.git anime-music-sync
cd anime-music-sync
python3 scripts/sync.py preview example.json
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s scripts -v
```

示例有四条虚构记录，合并一条重复录音，排除一条春季曲目，输出顺序为 1、2。离线预览无需登录。

## 收集与核对

```sh
python scripts/season.py 2025 1
python scripts/themes.py data/2025-winter-scope.json
cp example.json review.json
```

季度 1–4 对应 winter、spring、summer、fall。数据保存在 data/，中断后用原目录续跑。清空 review.json 的 themes，修改 year、season、region、folder，可增加 name 指定歌单名。按示例逐条填写来源和归属季度。连续半年番的后半曲目归首季。仅核实原唱、完整版、录音室版本后标 A，存疑标 B，缺失单列。页面缺项时注明覆盖不全。

## 授权与写入

需要有效的 Apple Music 订阅。先在 Safari 登录本人账户，按 [上游登录指南](https://github.com/epheterson/applemusic-mcp/blob/main/docs/sign-in.md) 完成授权。凭据只留在本机。

```sh
export APPLEMUSIC_LEVEL=api
applemusic-mcp login
applemusic-mcp status
python scripts/sync.py search review.json --query "歌名 歌手"
python scripts/sync.py preview review.json
```

完整新歌单才把 mode 改为 new，运行 `python scripts/sync.py check review.json`。确认账户、地区、文件夹是否需新建、歌单名及有序 ID 后，才可用返回的摘要替换 DIGEST。

```sh
python scripts/sync.py apply review.json --approved-sha256 DIGEST
```

摘要用于检测变更，能执行命令的人也能自行批准。每个系统用户只绑定一个账户，避免并发。保留 ~/.anime-music-sync 的本地记录。中断先运行 check，结果未知时人工核对，禁止删记录重试。不会覆盖历史歌单。未包含后台调度或自动上传封面。架构图见[英文首页](README.md)。
