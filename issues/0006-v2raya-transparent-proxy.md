---
title: v2rayA 2.5.18 集成（TPROXY / redirect + DNS）
labels: type/task, area/network, priority/P1
milestone: M3 透明代理与迁移
state: closed
---

## 背景
可选透明代理需要覆盖订阅、规则分流、DNS 防污染；安装器只自动化部署，凭据由用户手工配置。

## 目标
- 自动安装 v2rayA（x64 deb，sha256）/离线 deb 支持；面板 0.0.0.0:2017，nft 仅 WAN/br0 放行。
- 提供 TPROXY 与 redirect 两种模式的 nft 配合与文档；DNS 三条规则与关键避坑（8.8.8.8 出口必须 proxy）。

## 验收
- [x] TPROXY：`ip rule 0x40`、tproxy :52345 监听、google 204 / youtube 200 / DNS answers 8
- [x] redirect：`br0 tcp 52345` 放行后 LAN 正常
- [x] DNS 默认上游改 proxy 后境外域名解析恢复
