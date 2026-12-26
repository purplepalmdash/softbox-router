---
title: 一键安装脚本：网卡自动探测与参数校验
labels: type/task, area/tooling, priority/P1
milestone: M1 核心安装与网络
state: closed
---

## 背景
目标用户希望在小主机上“一条命令”完成软路由安装，但不同主机的网卡名不同（enp1s0/eth0/enx…/wlan0…），不能写死。

## 目标
- `install.sh` 自动探测 WAN（默认路由口）/LAN（第二块物理有线口）/WiFi（无线口），并支持 `--wan-if/--lan-if/--wifi-if` 覆盖与 `--detect-only` 预览。
- 参数校验（LAN/掩码/DHCP/租期/SSID/密码）；按实际网卡名渲染 nftables、hostapd、NM unmanaged、2018 面板与 RPS 脚本。

## 验收
- [x] `bash install.sh --detect-only` 在目标主机输出正确 WAN/LAN/WIFI
- [x] 显式参数可覆盖；非法参数给出中文错误
- [x] 在 Ubuntu 22.04 x86_64 上安装成功，8 个服务 active
