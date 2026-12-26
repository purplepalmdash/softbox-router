---
title: 文档体系、截图、Issue/PM 数据与 v1.0.0 交付包（Release）
labels: type/docs, area/tooling, priority/P1
milestone: M4 质量、文档与发布
state: closed
---

## 背景
项目要能公开发布并让新用户照文档复刻；需要完整 README/安装/硬件/排障/代理/迁移等文档与可下载交付包。

## 目标
- 文档：README（中英要点）、install/hardware/network/architecture/dashboard/config/wifi/port-forwarding/dhcp-dns/transparent-proxy/openwrt-migration/backup-restore/performance/troubleshooting/project-management/publishing。
- Issue/PM 数据、CI（语法/任务校验/敏感信息扫描）；`build-release.sh` 产出 `dist/softbox-router-v1.0.0.tar.gz` + `.sha256`；`RELEASE_NOTES.md`。

## 验收
- [x] 文档链接无死链；截图已脱敏（MAC/BSSID 打码）
- [x] `bash scripts/build-release.sh` 产出交付包 + 校验文件
- [x] `scripts/github_sync.py --dry-run` 与 CI 检查通过
