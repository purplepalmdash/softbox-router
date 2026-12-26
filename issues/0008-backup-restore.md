---
title: 配置备份与恢复脚本
labels: type/task, area/system, priority/P1
milestone: M4 质量、文档与发布
state: closed
---

## 背景
软路由配置包括 nftables、dnsmasq、hostapd、NM、面板、v2rayA，误操作后需要可回退。

## 目标
- `backup-config.sh`：打包关键配置到 `/root/router-backups/`（600/umask 077）+ `.sha256`/`.list`。
- `restore-config.sh`：整机恢复、`--root` 演练、`--only` 单路径、`--apply` 重载。

## 验收
- [x] 备份 30+ 条目；演练恢复到临时根目录条目数一致、关键文件逐字节一致
- [x] 备份范围含 `/etc/dnsmasq.d` 与新增 unit
