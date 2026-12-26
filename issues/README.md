# 任务 / Issue 数据

本目录是项目任务的**唯一事实来源**，与 `pm/` 一起由 `scripts/github_sync.py` 同步到 GitHub Issues / Milestones / Labels。

- 文件格式：`NNNN-英文短名.md`，顶部 YAML 前置元数据：`title`、`labels`、`milestone`、`state`（标签/里程碑必须先在 `pm/` 定义）。
- 校验：`python3 scripts/github_sync.py --dry-run`
- 同步：`GITHUB_TOKEN=... GITHUB_REPO=owner/repo python3 scripts/github_sync.py all`

`0001`–`0010` 为 v1.0.0 的开发任务归档（均已完成，`state: closed`）；新任务取下一个编号，使用 `state: open`。完成时把验收项全部勾选并把 `state` 改为 `closed`，推送后 CI 会自动关闭对应 GitHub Issue。

> AI生成
