# 项目管理（Issues / PM）

本项目沿用 `lichee-pi4a-router` 的做法：**任务数据以仓库内文件为唯一事实来源**（`issues/` + `pm/`），再用脚本同步到 GitHub Issues / Milestones / Labels。

## 目录

| 路径 | 作用 |
| --- | --- |
| `issues/NNNN-*.md` | 任务/Issue：YAML 前置元数据（title / labels / milestone）+ 正文（背景/目标/验收/结果） |
| `pm/labels.json` | 标签定义（name/color/description） |
| `pm/milestones.json` | 里程碑定义（title/description） |
| `scripts/github_sync.py` | 校验与同步脚本（仅 Python 标准库，幂等） |

## 本地校验与同步

```bash
# 离线校验（CI 也跑这个）
python3 scripts/github_sync.py --dry-run

# 同步到 GitHub（token 只放环境变量，不入库）
GITHUB_TOKEN=xxx GITHUB_REPO=<owner>/softbox-router python3 scripts/github_sync.py all
# 支持 labels | milestones | issues | all；只新建不覆盖已有内容
```

## 发布检查（CI）

`.github/workflows/validate.yml` 在 push/PR 时执行：
- `bash -n install.sh scripts/*.sh`
- `python3 -m py_compile dashboard/luci-lite/server.py scripts/github_sync.py scripts/openwrt-migrate.py`
- `python3 scripts/github_sync.py --dry-run`
- 敏感信息扫描（真实密码/私钥/订阅/节点等模式，禁止入库）

## 约定

- 不把真实密码、WiFi 密码、订阅链接、节点、MAC/主机名清单、备份 tar.gz 写入仓库。
- 文档链接用相对路径，新增文档同步更新 README 索引。
- 提交前缀：`feat:` / `fix:` / `docs:` / `chore:` / `ci:`。
