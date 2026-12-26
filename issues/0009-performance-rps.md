---
title: 性能优化：RPS 分核 + LAN 桥端口保障
labels: type/task, area/network, priority/P2
milestone: M4 质量、文档与发布
state: closed
---

## 背景
2 vCPU 小主机上单队列网卡（virtio/USB/PCIe）单流转发有 CPU 瓶颈；LAN 口无载波开机时可能未被 NM 激活进 br0。

## 目标
- `softbox-packet-steering.service`：WAN rx→CPU0，LAN rx→CPU1（借鉴 OpenWrt packet_steering）。
- `softbox-lan-port.service`：开机 `nmcli connection up lan-port-lan`，保证 LAN 桥端口挂入 br0。
- 记录 PCIe 透传网卡 vs USB 网卡吞吐差异与调优建议。

## 验收
- [x] 300–600MiB 单流经 SoftBox 实测约 101–107 MiB/s（PCIe RTL8168 + RPS）
- [x] 对比实验：RPS 分核约 +20%；USB 网卡明显低于 PCIe
- [x] 两服务安装/启用并可模拟验证
