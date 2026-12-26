---
title: Wi-Fi AP（5GHz VHT80 默认，2.4GHz 可回退）
labels: type/task, area/network, priority/P1
milestone: M2 管理面板与无线
state: closed
---

## 背景
小主机无线网卡需作为 LAN AP 桥接进 br0；不同芯片能力不同。

## 目标
- hostapd + `bridge=br0`；默认 5GHz 802.11ac VHT80 ch149（80MHz），支持 2.4GHz 模板回退与换信道。
- NetworkManager 不管无线口；开机自启；SSID/密码面板可改。

## 验收
- [x] RTL8821CE 实测 5GHz VHT80 `AP-ENABLED`（80MHz center 5775），真实客户端可关联
- [x] 2.4GHz 回退模板实测可用
- [x] 支持 AP 判断方法与单射频限制写入文档
