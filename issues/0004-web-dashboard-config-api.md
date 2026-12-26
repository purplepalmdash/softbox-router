---
title: 2018 状态/配置面板（LAN/DHCP/WiFi/端口转发/Factory Reset）
labels: type/task, area/system, priority/P1
milestone: M2 管理面板与无线
state: closed
---

## 背景
需要零依赖的本地 Web 面板展示状态并提供配置能力，写配置要校验并回滚。

## 目标
- 只读状态页（系统/网络/无线/客户端/代理统计，2 秒刷新）；纯 Python 标准库，无外部资源。
- `/config` Basic(admin)：LAN 地址（含 force_clients）、DHCP、WiFi SSID/密码、端口转发、Factory Reset。
- 写后校验（nft -c、hostapd 状态轮询、nmcli 回滚、保留端口/子网检查）。

## 验收
- [x] LAN 切换/端口转发/WiFi 修改/Factory Reset 均实测成功并可回滚
- [x] v2rayA StatsService 端口自动识别（2.5.18 随机端口）
- [x] 面板接口名按实际网卡渲染
