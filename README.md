# SoftBox Router

[![CI](https://github.com/purplepalmdash/softbox-router/actions/workflows/validate.yml/badge.svg?branch=main)](https://github.com/purplepalmdash/softbox-router/actions/workflows/validate.yml)
[![Release](https://img.shields.io/github/v/release/purplepalmdash/softbox-router)](https://github.com/purplepalmdash/softbox-router/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**把一台 Ubuntu 22.04 Desktop 小主机，快速变成一台可配置性极强的软路由。**

> SoftBox Router turns an Ubuntu 22.04 Desktop mini PC into a fully configurable home router —
> DHCP/DNS, Wi-Fi AP, port forwarding, nftables NAT/firewall, a built-in web dashboard,
> backup/restore, OpenWrt migration, RPS packet steering, and optional v2rayA TPROXY transparent proxy.

- 一条命令安装：`sudo bash install.sh`
- 浏览器管理 LAN/DHCP/Wi-Fi/端口转发/恢复出厂：`http://<主机IP>:2018/config`
- 状态监控（系统、流量、客户端、无线、代理）：`http://<主机IP>:2018/`
- 可选透明代理：v2rayA TPROXY + 大陆白名单 + DNS 防污染（面板 `:2017`）
- 参考并延续 [lichee-pi4a-router](https://github.com/purplepalmdash/lichee-pi4a-router) 的交付方式，面向通用 **x86_64 Ubuntu 22.04 Desktop 小主机**（含虚拟机 + PCI 透传网卡场景）

![状态面板](docs/screenshots/dashboard-status.jpg)

## 适用硬件

一台装好 **Ubuntu 22.04 Desktop（x86_64）** 的小主机（物理机或 KVM/VMware 虚拟机均可），需要三块网卡：

| 角色 | 要求 | 已实测的典型设备 |
| --- | --- | --- |
| **WAN** | 已有地址/默认路由的网卡（安装器不改其地址与路由） | virtio-net（`enp1s0`/`eth0`）、任意板载/PCIe/USB 有线网卡 |
| **LAN 有线** | 另一块有线网卡（接交换机/下联终端） | **PCI 透传 RTL8111/8168**（`r8169`，PCIe 千兆，实测 ~107 MiB/s）；USB RTL8153（`r8152`，可用，受 USB/单流限制约 40–50 MiB/s） |
| **LAN 无线** | 支持 **AP 模式** 的无线网卡（2.4GHz 或 5GHz） | **RTL8821CE**（`rtw88_8821ce`，5GHz 802.11ac VHT80 ch149 实测可用） |

- 如果你的小主机只有 **两个有线网口**（板载 + 第二块），直接可用；如果只有一个板载网口，**加一个 USB 千兆网卡**即可作为第二口；如果是虚拟机，建议把第二块有线网卡 **PCI 透传** 给 VM（性能最好）。
- 网卡名不需要手动猜：`bash install.sh --detect-only` 会自动探测 `WAN_IF / LAN_IF / WIFI_IF`，也可以用 `--wan-if / --lan-if / --wifi-if` 显式指定。
- 没有无线网卡、或无线网卡不支持 AP 模式的主机**不在当前支持范围**（欢迎提 Issue/PR 增加 `--no-wifi` 方案）。

拓扑示意（默认 LAN `10.171.172.0/24`，可改）：

```
Internet → 上级路由器 192.168.1.1
  └── 小主机（WAN 网卡，保持原配置）
        └── br0 网桥 10.171.172.1/24
              ├── LAN 有线（板载 / USB / PCI透传）→ 交换机 → 有线终端
              └── 无线网卡 → hostapd AP（默认 5GHz VHT80，SSID SoftBox-AP）
```

## 安装（一键）

```bash
git clone https://github.com/purplepalmdash/softbox-router.git
cd softbox-router

# 1) 先看自动探测到的网卡（不修改系统）
bash install.sh --detect-only

# 2) 一键安装（请确认当前是在主机本地终端/SSH 上操作，且 sudo 可用）
sudo bash install.sh
# 需要保留 Ubuntu 桌面（不精简为无桌面路由器）：
#   sudo bash install.sh --keep-desktop
# 自动探测不对或有多块网卡时，显式指定：
#   sudo bash install.sh --wan-if enp1s0 --lan-if enx00e04c680206 --wifi-if wlp5s0
```

安装完成后：

- 交付信息（LAN 地址、DHCP 范围、WiFi SSID/密码、2018 管理密码、v2rayA 步骤）写入主机 `/root/router-install-info.txt`（600）。
- 默认：LAN 网关 `10.171.172.1/24`；DHCP `10.171.172.100–250 / 12h`；SSID `SoftBox-AP`；WiFi 管理密码自动生成（可参数指定）。
- 状态面板 `http://<WAN或LAN地址>:2018/`（免密只读）；配置页 `http://<WAN或LAN地址>:2018/config`（用户 `admin`，密码见 info 文件）。
- 透明代理面板 `http://<WAN或LAN地址>:2017/`（v2rayA 已安装，首次需自行注册/导入订阅，见下文）。

常用参数（完整见 `sudo bash install.sh --help` 与 [docs/install.md](docs/install.md)）：

| 参数 | 默认 | 说明 |
| --- | --- | --- |
| `--wan-if NAME` | 自动探测（默认路由所在网卡） | WAN 网卡；**安装器不修改其地址/路由** |
| `--lan-if NAME` | 自动探测（第二块有线网卡） | LAN 有线网卡（接入 br0） |
| `--wifi-if NAME` | 自动探测（第一块无线网卡） | LAN 无线网卡（hostapd AP） |
| `--lan-ip IP` / `--lan-prefix N` | `10.171.172.1` / `24` | LAN 网关与掩码 |
| `--dhcp-start` / `--dhcp-end` / `--lease-hours` | `.100` / `.250` / `12` | DHCP 池与租期 |
| `--ssid` / `--wifi-password` / `--admin-password` | `SoftBox-AP` / 随机 / 随机 | WiFi 与管理密码 |
| `--v2raya-deb PATH` | 联网下载 + SHA256 校验 | 离线安装 v2rayA 2.5.18 x64 deb |
| `--keep-desktop` | 否（精简为无桌面路由器） | 保留 GNOME/显示管理器 |

> 安装会改动主机的网络与防火墙（`nftables input/forward` 默认 drop，WAN 口与 LAN 口已放行 SSH/2017/2018），并把桌面精简为无桌面路由器（可用 `--keep-desktop` 保留）。**不要在远程通过即将被改成 LAN 的口操作**；WAN 侧 SSH 全程可用。详细步骤/回滚见 [docs/install.md](docs/install.md)。

## 功能总览

| 能力 | 说明 | 入口/文件 |
| --- | --- | --- |
| LAN 网关 · NAT | `br0 10.171.172.1/24`，nftables `table ip router`（默认 drop、`br0→WAN` 转发、`masquerade`） | `/etc/nftables.conf` |
| DHCP / DNS | dnsmasq 只绑 `br0`；DHCP `.100–.250 / 12h`；静态租约放 `/etc/dnsmasq.d/*.conf` | [docs/dhcp-dns.md](docs/dhcp-dns.md) |
| 端口转发 | 面板可视化增删改（DNAT，上限 50 条，保留端口保护）；也支持从 OpenWrt 批量导入 | [docs/port-forwarding.md](docs/port-forwarding.md) |
| Wi-Fi AP | hostapd + `bridge=br0`；默认 **5GHz 802.11ac VHT80 ch149**；一键回退 2.4GHz | [docs/wifi.md](docs/wifi.md) |
| 状态 / 配置面板 | 2018 端口：状态页（CPU/内存/存储/接口/无线/客户端/代理/租约）+ `/config`（LAN/DHCP/WiFi/端口转发/Factory Reset） | [docs/dashboard.md](docs/dashboard.md) |
| 配置管理 API | 写后校验 + 自动回滚；LAN 改网段自动平移 DHCP 范围、更新 masquerade、重置客户端 | [docs/config-management.md](docs/config-management.md) |
| 透明代理（可选） | v2rayA 2.5.18：TPROXY（或 redirect）透明代理、规则分流、DNS 防污染；`nft` 兼容两种模式 | [docs/transparent-proxy.md](docs/transparent-proxy.md) |
| OpenWrt 规则迁移 | 解析旧 OpenWrt `/etc/config/{firewall,dhcp}` → SoftBox 端口转发 + 静态 DHCP | [docs/openwrt-migration.md](docs/openwrt-migration.md) |
| 备份 / 恢复 | 一键打包关键配置（`/etc` 下 nftables/dnsmasq/hostapd/NM/luci-lite/v2rayA 等），支持整机恢复/演练 | [docs/backup-restore.md](docs/backup-restore.md) |
| 性能优化 | 自动 RPS 分核（借鉴 OpenWrt `packet_steering`，单流 +约 20%）；确保桥端口开机挂载 | [docs/performance.md](docs/performance.md) |
| 服务精简 | 禁用 cups/avahi/ModemManager/openvpn 等无关服务；默认精简桌面 | [docs/install.md](docs/install.md) |

## 2018 面板能做什么

- **状态页**（免密）：系统/内核/负载、内存/存储、接口状态与实时流量、conntrack 连接数、WiFi 状态与关联终端、DHCP 租约/客户端在线状态、v2rayA 代理/直连统计（自动识别 StatsService 端口）。
- **配置页**（Basic `admin`）：
  - LAN 地址/掩码修改（`force_clients` 可让 WiFi/有线客户端重新 DHCP）
  - DHCP 起止地址、租期（1–87600 整数小时，含 60/180/360/500 天快捷值）
  - WiFi SSID/密码（hostapd 重启后 15s 内校验，失败自动回滚）
  - 端口转发（增删改、启停；端口/保留端口/目标子网校验；`nft -c` 校验后加载）
  - **Factory Reset**：恢复 LAN/DHCP/WiFi 默认值并清空端口转发（不动 SSH/v2rayA/管理密码）

![状态面板](docs/screenshots/dashboard-status.jpg)

## 透明代理（可选，v2rayA）

安装器只负责装好 v2rayA 并让面板 `:2017` 可访问；**注册管理员、导入订阅、选择节点、开启 TPROXY 需要你手工完成**：

1. 打开 `http://<主机IP>:2017/`，注册管理员并导入订阅、选中节点。
2. 设置 → 透明代理/系统代理：**大陆白名单模式**；实现方式选 **TPROXY**；开启「开启 IP 转发」。
3. DNS 设置：
   - `localhost` → 出口 `direct` → `geosite:private`
   - `223.5.5.5` → 出口 `direct` → `geosite:cn`
   - **`tcp://8.8.8.8` → 出口 `proxy`** → 域名留空（默认）
4. 保存并重启 core。

> 关键避坑：默认境外 DNS 上游 `8.8.8.8` 的出口**必须是 `proxy`**（不能是 `direct`），否则国内能通但 google/youtube 等境外域名会返回 SERVFAIL。面板切回 redirect 模式也可用（安装器已在 nft 放行 redirect 需要的 `tcp/52345` 与 DNS `52353`）。细节与排障见 [docs/transparent-proxy.md](docs/transparent-proxy.md) 与 [docs/troubleshooting.md](docs/troubleshooting.md)。

## 交付物 / Release

- 首个公开版本 **v1.0.0**，当前版本 **v1.0.1**：
  - 交付包：`dist/softbox-router-v1.0.1.tar.gz`（含 `install.sh`、`configs/`、`dashboard/`、`scripts/`、`docs/`、社区文档、README/ROADMAP/CHANGELOG 等）
  - 校验文件：`dist/softbox-router-v1.0.1.tar.gz.sha256`
  - Release 说明：[RELEASE_NOTES.md](RELEASE_NOTES.md)
- 自行构建交付包：`bash scripts/build-release.sh`（默认 VERSION=1.0.1）。
- 上传 GitHub 的仓库名/描述/topics/Release 步骤见 [docs/publishing.md](docs/publishing.md)。

## 目录结构

```
softbox-router/
├── README.md / ROADMAP.md / CHANGELOG.md / RELEASE_NOTES.md / LICENSE
├── CONTRIBUTING.md · SECURITY.md · CODE_OF_CONDUCT.md  # 贡献指南 / 安全策略 / 行为准则
├── install.sh                  # 一键安装（自动探测网卡；参数校验；配置渲染；服务启用；凭据输出）
├── configs/                    # 配置模板（canonical）
│   ├── nftables.conf · nftables.d/port-forwards.nft
│   ├── dnsmasq-lan.conf · hostapd-lan.conf.example
│   ├── NetworkManager/99-unmanaged-wifi.conf
│   ├── sysctl.d/99-softbox-router.conf · luci-lite-defaults.example.json
│   ├── systemd/{dnsmasq-lan,hostapd-lan,luci-lite,softbox-packet-steering,softbox-lan-port}.service
│   └── v2raya.service.d/override.conf
├── dashboard/luci-lite/        # 2018 面板（server.py / index.html / config.html，纯 Python 标准库）
├── scripts/
│   ├── backup-config.sh · restore-config.sh
│   ├── packet-steering.sh · lan-port-ensure.sh
│   ├── openwrt-migrate.py      # OpenWrt firewall/dhcp → 端口转发/静态 DHCP
│   ├── build-release.sh · github_sync.py
├── docs/                       # 使用与设计文档（见下）
├── issues/ · pm/               # 任务与项目管理数据（本地为事实源，可同步 GitHub）
├── vendor/                     # 可选离线 deb 放置处
└── .github/                    # Issue/PR 模板与 CI（语法检查、任务校验、敏感信息扫描）
```

## 文档索引

| 文档 | 内容 |
| --- | --- |
| [docs/install.md](docs/install.md) | 安装前准备、参数、自动探测、首次验证、卸载/回滚、v2rayA 手工步骤 |
| [docs/hardware.md](docs/hardware.md) | 硬件要求、网卡拓扑方案（双网卡 / USB 千兆 / PCI 透传）、无线 AP 兼容性、已测设备 |
| [docs/network.md](docs/network.md) | 拓扑、地址规划、端口清单、nftables 规则说明 |
| [docs/architecture.md](docs/architecture.md) | 组件架构、数据流、边界 |
| [docs/dashboard.md](docs/dashboard.md) | 2018 状态面板说明与截图 |
| [docs/config-management.md](docs/config-management.md) | `/config` 各项配置的校验、回滚与实测 |
| [docs/wifi.md](docs/wifi.md) | Wi-Fi AP 配置（5GHz VHT80 / 2.4GHz 回退 / 换信道 / 单射频限制） |
| [docs/port-forwarding.md](docs/port-forwarding.md) | 端口转发（面板 / API / OpenWrt 导入 / 保留端口） |
| [docs/dhcp-dns.md](docs/dhcp-dns.md) | dnsmasq DHCP/DNS、静态租约、上游 DNS |
| [docs/transparent-proxy.md](docs/transparent-proxy.md) | v2rayA TPROXY/redirect、DNS 分流、nft 配合、常见故障 |
| [docs/openwrt-migration.md](docs/openwrt-migration.md) | 从 OpenWrt 迁移端口转发与静态 DHCP（`scripts/openwrt-migrate.py`） |
| [docs/backup-restore.md](docs/backup-restore.md) | 备份/恢复脚本、演练 |
| [docs/performance.md](docs/performance.md) | RPS 分核、PCI/USB 网卡差异、实测吞吐与优化建议 |
| [docs/troubleshooting.md](docs/troubleshooting.md) | 排障手册（LAN 无法上网、DNS SERVFAIL、WiFi 5GHz、重启失联等） |
| [docs/project-management.md](docs/project-management.md) | issues/pm 结构与 GitHub 同步 |
| [docs/publishing.md](docs/publishing.md) | GitHub 仓库描述、topics、Release 上传步骤 |

## 已测范围与已知限制

- **已实测**：Ubuntu 22.04.5 x86_64（KVM 虚拟机，N100 宿主，2 vCPU / 8GB）；WAN virtio、LAN PCI 透传 RTL8111/8168、WiFi RTL8821CE。LAN 端到端实测约 **107 MiB/s（≈1GbE 线速）**；5GHz VHT80 ch149 AP 可用；30 条端口转发 / 7 条静态租约 / 8 服务冷启动自恢复；v2rayA TPROXY 下 google 204 / youtube 200 / DNS 正常。
- **未逐一验证**：所有无线网卡/驱动组合；无 WiFi 网卡主机；非 Ubuntu 22.04 的发行版；Wi-Fi 6/6E/7 高性能 AP；高并发多流极限性能。
- 详细基线、踩坑与参数说明见 `docs/`。

## 参与贡献与安全

- 欢迎 Issue / PR：贡献流程与本地自检见 [CONTRIBUTING.md](CONTRIBUTING.md)；路线图与后续可认领任务见 [ROADMAP.md](ROADMAP.md) 与 GitHub Issues（`help wanted` / `good first issue`）。
- 安全问题请按 [SECURITY.md](SECURITY.md) 私下报告，不要在公开 Issue 中贴出真实密码/订阅/节点/内网信息。
- 社区行为准则：[CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)。

## 致谢与许可

- 设计思路与交付方式参考 [purplepalmdash/lichee-pi4a-router](https://github.com/purplepalmdash/lichee-pi4a-router)（Sipeed Lichee Pi 4A 软路由）。
- [MIT License](LICENSE) © purplepalmdash

> AI生成
