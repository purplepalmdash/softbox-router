---
title: LAN 网关 + nftables NAT/防火墙（含 TPROXY/redirect 兼容）
labels: type/task, area/network, priority/P1
milestone: M1 核心安装与网络
state: closed
---

## 背景
需要 br0 LAN 网关（10.171.172.1/24）经 WAN 做 NAT，同时默认拒绝入站，并且兼容 v2rayA 的两种透明代理模式。

## 目标
- `table ip router`：input/forward 默认 drop，放行最小集（SSH/面板/DHCP/DNS/ICMP/TPROXY mark/v2rayA 端口）；`br0→WAN` 转发 + `masquerade`。
- `table ip port_forward` 由面板生成并 include；规则文件只管理自己的表，不 `flush ruleset`。

## 验收
- [x] veth 客户端可经 NAT 上网（DNS/HTTP 200），未放行端口默认被丢
- [x] 同时放行 `tcp 52345`、`tcp/udp 52353` 与 TPROXY mark 0x40，redirect/TPROXY 均可工作
- [x] 网卡名按实际探测结果渲染
