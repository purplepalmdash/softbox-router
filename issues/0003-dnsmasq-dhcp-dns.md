---
title: dnsmasq DHCP/DNS 与静态租约
labels: type/task, area/network, priority/P1
milestone: M1 核心安装与网络
state: closed
---

## 背景
需要一个只服务 br0 的 DHCP/DNS 服务，并支持静态租约与开机自启。

## 目标
- `dnsmasq-lan.service` 只绑 br0；默认池 `.100–.250 / 12h`，网关/DNS 下发可配置，上游 223.5.5.5/180.76.76.76。
- `conf-dir=/etc/dnsmasq.d,*.conf` 加载静态租约（`dhcp-host=MAC,IP[,NAME]`）。

## 验收
- [x] veth 客户端获取 DHCP（地址/网关/DNS/租期正确），DNS 经网关与 223.5.5.5 可用
- [x] 伪造 MAC 命中静态租约
- [x] 重启后自动恢复
