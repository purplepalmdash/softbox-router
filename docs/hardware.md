# 硬件与拓扑方案

## 1. 最低配置

| 项 | 要求 |
| --- | --- |
| 架构 | x86_64（脚本按 `x86_64` 检查） |
| 系统 | Ubuntu 22.04 Desktop（其他版本未验证） |
| CPU / 内存 | 2 vCPU / 2GB 起可用；2 vCPU / 8GB 已实测可作为 NAT+WiFi+透明代理一体机 |
| 磁盘 | 10GB 以上可用空间（安装包含 v2rayA/依赖） |
| 网卡 | **3 块**：WAN（已有默认路由）、LAN 有线、LAN 无线（支持 AP 模式） |

> 本项目假设 **WAN 网卡已配置好 IP 和默认路由**、能联网；安装脚本不会修改 WAN 的地址/网关。

## 2. 三种常见网卡方案

### 方案 A：小主机自带双有线网口（推荐，最省心）

```
板载网口 1（WAN，已有地址/默认路由） + 板载网口 2（LAN 有线 → 交换机） + 无线网卡（AP）
```

- `install.sh --detect-only` 通常能自动分配：默认路由口=WAN，另一块有线口=LAN，剩余无线=WiFi。
- 性能取决于板载网卡与 CPU；千兆网口 + 常见 x86 小主机可跑满 1GbE（取决于 CPU/内核）。

### 方案 B：只有一个板载网口 → 加一个 **USB 千兆网卡**

```
板载网口（WAN） + USB 有线网卡（LAN 有线） + 内置无线网卡（AP）
```

- 常见 USB 千兆芯片：RTL8153（`r8152`）、AX88179 等。安装后确认驱动加载、`ethtool <if>` 显示 1000Mb/s。
- 注意：USB 网卡为单队列/共享 USB 总线，2 vCPU 小主机上单流转发实测约 **40–50 MiB/s**（约 330–400Mbps）；跑满千兆建议方案 A 或 C。
- 多块 USB 网卡/板载网卡并存时，请用 `--lan-if` 指定 LAN 口。

### 方案 C：虚拟机 + **PCI 透传** 有线网卡（性能最好，本项目主打实测方案）

```
宿主机（KVM/Proxmox/libvirt 等）
  └── Ubuntu 22.04 Desktop VM（2 vCPU / 8GB）
        ├─ WAN：virtio-net（或直通）保持原 IP/网关
        ├─ LAN 有线：PCI 透传 RTL8111/8168（r8169）→ 交换机
        └─ LAN 无线：PCI 透传 RTL8821CE（可选 USB/PCIe 无线网卡）
```

- 在 libvirt/QEMU 中把宿主机第二块有线网卡（如 `05:00.0` RTL8111/8168）与无线网卡（如 `08:00.0` RTL8821CE）作为 `hostdev` 透传给 VM。
- 透传后的网卡在 VM 里为普通 PCIe 设备（不再是 virtio），纯软件转发 CPU 占用更低；本项目在 N100 宿主 + 2 vCPU VM 上实测 LAN→WAN 转发 **≈107 MiB/s（≈1GbE 线速）**。
- 无线网卡透传给 VM 后可直接做 AP（hostapd），无需宿主机侧 hostapd。
- 注意：VM 的 guest `reboot` 后，部分 libvirt 配置（`on_reboot=destroy`/`-no-reboot`）可能不会自动启动，需要宿主机执行 `virsh start <domain>`。

## 3. 无线网卡支持 AP 的确认

安装前在目标主机上确认：

```bash
sudo iw list | grep -A8 "Supported interface modes"   # 应包含 AP
sudo iw phy | grep -E "Band [0-9]|VHT|HT20/HT40"       # 确认 2.4G/5GHz、VHT/80MHz
```

已实测：
- **Realtek RTL8821CE**（`rtw88_8821ce`）：1×1 单射频，2.4GHz 802.11n 与 5GHz 802.11ac VHT80 均可用（默认 5GHz ch149，80MHz，实测 `AP-ENABLED`，真实客户端可关联）。单射频限制：同一时间只能 2.4G 或 5G 二选一。
- 其它常见 Linux 支持的 AP 网卡（ath9k/ath10k/ath11k、mt76、iwlwifi 部分型号）理论上可用，但未逐一验证；欢迎提 Issue 报告兼容性。

**不支持 AP 模式的无线网卡**（部分老 Realtek/部分 `iwlwifi` 固件）装不上 hostapd AP；当前版本没有 `--no-wifi` 选项。

> AI生成
