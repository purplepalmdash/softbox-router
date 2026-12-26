---
title: OpenWrt 端口转发与静态 DHCP 迁移工具
labels: type/task, area/tooling, priority/P2
milestone: M3 透明代理与迁移
state: closed
---

## 背景
很多用户旧路由是 OpenWrt，手工重录几十条端口转发/静态租约很费时。

## 目标
- `scripts/openwrt-migrate.py convert/apply`：解析 OpenWrt `/etc/config/firewall` redirect 与 `/etc/config/dhcp` host，输出面板 JSON/nft/dhcp-host 并应用。
- 对齐 fw4 语义（未写 proto 按 tcp+udp；dest_port 缺省=src_dport）；保留端口/冲突/越界跳过并告警。

## 验收
- [x] 30 条 redirect / 7 条 host 样例全部转换，静态租约/DNAT 实测通过
- [x] `--dry-run`/`--skip-lan-check`/`--wan-if` 支持
- [x] 数据隐私说明（真实 MAC/主机名不入库）
