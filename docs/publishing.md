# 发布到 GitHub / Gitee

## 1. 仓库信息建议

| 字段 | 建议值 |
| --- | --- |
| Repository name | `softbox-router` |
| Display name | SoftBox Router |
| Description（英文） | Turn an Ubuntu 22.04 Desktop mini PC into a fully configurable home soft router: DHCP/DNS, Wi-Fi AP, port forwarding, nftables NAT, web dashboard, backup/restore, OpenWrt migration and optional v2rayA TPROXY transparent proxy. |
| Description（中文，可放 README 顶部） | 把一台 Ubuntu 22.04 Desktop 小主机，快速变成一台可配置性极强的软路由。 |
| Topics | `soft-router` `home-router` `ubuntu` `ubuntu-2204` `nftables` `dnsmasq` `hostapd` `wifi-ap` `port-forwarding` `dhcp` `v2raya` `transparent-proxy` `linux-networking` |
| License | MIT |

## 2. 首次推送

```bash
cd softbox-router
git init -b main
git add -A
git commit -m "feat: SoftBox Router v1.0.0 — Ubuntu 22.04 小主机软路由一键安装与 2018 管理面板"
git remote add origin git@github.com:<owner>/softbox-router.git
git push -u origin main
# Gitee 镜像：git remote add gitee git@gitee.com:<owner>/softbox-router.git && git push gitee main
```

> 推送前确认 `.gitignore` 已忽略 `dist/`（交付包不随源码提交，而是作为 Release 附件上传），仓库中不含任何真实密码/订阅/MAC 清单/备份包。

## 3. 发布 Release v1.0.1

交付物由 GitHub Actions 自动构建并上传；本地也可用 `bash scripts/build-release.sh` 生成（`dist/` 不进 Git）：

- `dist/softbox-router-v1.0.1.tar.gz`
- `dist/softbox-router-v1.0.1.tar.gz.sha256`

自动方式（推荐）：推送标签 `v1.0.1`，`.github/workflows/release.yml` 会按标签构建交付包并创建/更新 Release、上传两个附件。

手动方式（GitHub 仓库 → **Releases → Draft a new release**）：

1. 打开 **Releases → Draft a new release**。
2. Tag：`v1.0.1`；Target：`main`；Title：`SoftBox Router v1.0.1`。
3. 描述：直接粘贴仓库根目录 `RELEASE_NOTES.md` 内容（或稍作精简）。
4. 附件上传：`softbox-router-v1.0.1.tar.gz` 与 `softbox-router-v1.0.1.tar.gz.sha256`。
5. 勾选 **Set as the latest release** → Publish release。
6. Gitee：仓库 → 发行版 → 新建发行版（标签 `v1.0.1`），上传同样两个附件。

CLI 方式（需 `gh`）：`gh release create v1.0.1 dist/softbox-router-v1.0.1.tar.gz dist/softbox-router-v1.0.1.tar.gz.sha256 --title "SoftBox Router v1.0.1" --notes-file RELEASE_NOTES.md`

## 4. 重新构建交付包

```bash
bash scripts/build-release.sh          # 输出 dist/softbox-router-v1.0.1.tar.gz + .sha256
bash install.sh --detect-only          # 可选：自检
```

如修改版本号：`VERSION=1.0.2 bash scripts/build-release.sh`（同时更新 `install.sh` 的 `VERSION` 与 `CHANGELOG.md`/`RELEASE_NOTES.md`）。

## 5. 发布后建议

- 仓库 About 区填写上面的 Description 与 Topics；勾选 README / License / Issues。
- CI 的 `github_sync.py all` 会按 `pm/labels.json` 创建 Labels/Milestones，并导入 `issues/` 的 10 条任务；`issues/*.md` 标为 `state: closed` 的任务会自动关闭对应 Issue。
- README 顶部已配置 CI / Release / License 徽章，截图随仓库：`docs/screenshots/dashboard-status.jpg`。
- 确认 GitHub Actions `validate` 与 `release-and-sync` 通过。

> AI生成
