# 参与贡献（Contributing）

欢迎提 Issue、报告兼容性、改进文档或提交 PR。这个项目面向“把 Ubuntu 22.04 Desktop 小主机变成可配置软路由”的实际使用场景，任何能让安装更省心、面板更好用、兼容更多网卡的改动都很有价值。

## 报告问题 / 提需求

- 先搜索已有 [Issues](https://github.com/purplepalmdash/softbox-router/issues)，避免重复。
- 提 Bug 请附上：主机/系统（`lsb_release -ds`、`uname -r`）、网卡型号与驱动（`ethtool -i <if>`、`iw list` 相关片段）、复现命令/步骤、`journalctl -u <service> -n 100 --no-pager` 关键日志。
- **脱敏！** 发 Issue/PR 前请删除：真实密码、WiFi SSID（如不愿公开）、订阅链接/节点、真实 MAC 地址、真实公网 IP、带个人信息的截图。
- 新功能/路线图建议见 [ROADMAP.md](ROADMAP.md)；标有 `help wanted` / `good first issue` 的任务欢迎认领。

## 本地开发与自检

```bash
git clone https://github.com/purplepalmdash/softbox-router.git
cd softbox-router

# 1) 语法/数据/链接/敏感信息检查（与 CI 一致）
bash -n install.sh scripts/*.sh
bash install.sh --help >/dev/null
bash install.sh --detect-only                # 在目标主机上看网卡自动探测
python3 -m py_compile dashboard/luci-lite/server.py scripts/github_sync.py scripts/openwrt-migrate.py
python3 scripts/github_sync.py --dry-run
bash scripts/build-release.sh                # 生成 dist/softbox-router-v<ver>.tar.gz + .sha256
```

- 修改 `install.sh` 时要保持 `--detect-only`、`--help` 与显式 `--wan-if/--lan-if/--wifi-if` 可用；不要写死网卡名。
- 修改面板 `dashboard/luci-lite/` 时保持 **纯 Python 标准库、无外部资源**；新增配置写入必须校验并在失败时回滚。
- 修改配置模板（`configs/`）时同步更新对应 `docs/` 与 `docs/install.md` 参数说明。
- 文档中的示例只用占位/假数据（如 `aa:bb:cc:11:22:33`、`10.171.172.21`、`<WAN-IP>`），不要写入真实环境信息。
- 提交前缀建议：`feat:`、`fix:`、`docs:`、`ci:`、`chore:`；PR 关联对应 Issue。
- PR 检查清单见 [.github/PULL_REQUEST_TEMPLATE.md](.github/PULL_REQUEST_TEMPLATE.md)。

## 发布流程（维护者）

1. 更新 `CHANGELOG.md` / `RELEASE_NOTES.md` / `install.sh` 的 `VERSION`。
2. 提交并推送 `main`；推送标签 `vX.Y.Z`。
3. 仓库的 `release-and-sync` workflow 会自动构建交付包并上传到 GitHub Release；`issues/`、`pm/` 变更会自动同步 Issues/Labels/Milestones。
