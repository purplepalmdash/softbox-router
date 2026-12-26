# 性能与优化

## 1. 实测基线（参考值）

测试环境：Ubuntu 22.04.5 x86_64 KVM VM（N100 宿主，2 vCPU / 8GB），WAN virtio、LAN PCI 透传 RTL8111/8168（`r8169`），WiFi RTL8821CE；LAN→WAN 单条 TCP 流经 SoftBox NAT 到上游同网段主机（`dd | ssh 'cat >/dev/null'`）。

| 网卡方案 / 配置 | 单流吞吐（300–600MiB） | 说明 |
| --- | --- | --- |
| USB RTL8153 LAN（r8152）+ 2 vCPU + 初始无 RPS | ≈40–50 MiB/s（≈330–400 Mbps） | 报告 100Mb/s 协商时更低；USB 网卡单队列 + 单流软中断瓶颈 |
| 同上 + RPS 分核 | +约 20%（≈48–50 MiB/s） | 见下节 |
| **PCI 透传 RTL8111/8168（r8169）+ RPS** | **≈101–107 MiB/s（≈1GbE 线速）** | 600MiB 5.60s；期间 2 vCPU 仅约 20% busy |
| 旁路（本机第二张 WAN 侧网卡直连目标） | ≈99–110 MB/s | 不经过 SoftBox，不计入路由性能 |

> 真实吞吐受 CPU（N100 等小核）、是否虚拟机、网卡队列（virtio 1 队列 vs PCIe 多队列）、WiFi 速率、对端磁盘、TCP 窗口等影响；上表为参考基线，非承诺值。

## 2. RPS packet steering（已自动启用）

2 vCPU 小主机上单队列网卡默认 RPS=0，会把收包软中断集中在同一 CPU；单流转发在 40–50MiB/s 就见顶。SoftBox 借鉴 OpenWrt `network.globals.packet_steering` 的做法：

- **WAN 网卡 rx-0 → CPU0**（`rps_cpus=1`）
- **LAN 有线网卡 rx-0 → CPU1**（`rps_cpus=2`）

由 `scripts/packet-steering.sh`（安装为 `/usr/local/sbin/softbox-packet-steering.sh`）在开机时经 `softbox-packet-steering.service` 设置（安装时脚本里的网卡名会替换为实际探测到的名字）。实测单流转发约 +20%（反向分配或两侧都写 3 都不如固定分接口）。

- 查看：`cat /sys/class/net/<wan>/queues/rx-0/rps_cpus /sys/class/net/<lan>/queues/rx-0/rps_cpus` → 期望 `1` / `2`
- 回退：`echo 0 | sudo tee /sys/class/net/<wan>/queues/rx-0/rps_cpus /sys/class/net/<lan>/queues/rx-0/rps_cpus`，并 `sudo systemctl disable --now softbox-packet-steering.service`

## 3. 优化建议（按收益从高到低）

1. **LAN 侧用 PCIe 网卡（板载直通/PCI 透传给 VM）而不是 USB 网卡**：项目实测从 USB RTL8153 的 40–50MiB/s 提升到 PCIe RTL8168 的 ~107MiB/s（≈1GbE）。若为虚拟机，把第二块有线网卡 **PCI 透传** 给 VM（需宿主机支持 IOMMU / `vfio-pci`）。
2. **确认协商速率**：`ethtool <lan-if> | grep -E 'Speed|Duplex'` 应为 1000Mb/s Full；`ethtool <wan-if>` 同样（virtio 可能显示 -1，以实际吞吐/上级口协商为准）。
3. **单流瓶颈在 CPU/每包路径**时，RPS 分核（本项目默认开启）可提升约 20%；多流并发可利用更多队列/核心（但单流仍有上限）。
4. **绕开软路由做一次大文件传输**：如果源/目标在同一 WAN 侧二层网络，直接走 WAN 侧网卡更快（不经过 NAT/VM）；临时加 host 路由或 `curl --interface` 可强制走不同路径做对比。
5. **避免不必要的压缩/加密**：大文件（如 qcow2/raw 镜像）通常不可压缩（zstd 抽样≈1.0），`scp -C` 只会增加 CPU；SSH 加密只在两端，不在路由器上。
6. **临时停掉高 CPU 服务**（v2rayA core、2018 面板轮询）对极端场景有帮助（约 5–10%）。
7. **高级（未默认开启）**：nftables `flowtable` 软件流卸载（内核 6.8 支持）可让已建立连接走 fast path，但需按机型/驱动实测；DPDK/VPP 不适用于 USB/virtio 小主机；硬件 NAT 卸载需网卡支持（RTL8168/virtio 通常不支持）。
8. **jumbo frame（MTU 9000）**：要求整条路径（源机、交换机、SoftBox WAN/LAN、目标）都支持且不影响 WAN 上网路径，风险高，默认不改（默认 MTU 1500）。

## 4. 排查手段

```bash
# 传输时看 SoftBox CPU（vmstat 或 top）
top -b -n1 | head -12          # 关注 sy/si/ksoftirqd；单流 CPU 打满=转发受限
# 看接口计数确认流量经过 VM
for i in <wan-if> <lan-if>; do cat /sys/class/net/$i/statistics/rx_bytes /sys/class/net/$i/statistics/tx_bytes; done
# 看协商速率/驱动
ethtool -i <lan-if>; ethtool <lan-if> | grep -E 'Speed|Duplex|Link detected'
ls /sys/class/net/<if>/queues | head
```
