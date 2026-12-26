# 安装指南

> 适用：Ubuntu 22.04 Desktop x86_64（物理机或 KVM 等虚拟机），WAN + LAN 有线 + 支持 AP 的无线网卡三块网卡。
> 自动化一键安装，默认把主机精简为无桌面路由器（`--keep-desktop` 可保留桌面）。

## 1. 安装前准备

1. 系统：**Ubuntu 22.04 Desktop**（`lsb_release -ds` 确认），能访问互联网（`apt` / GitHub 可用，或用 `--v2raya-deb` 提供离线包）。
2. 三块网卡在位：`ip -br link` 能看到 WAN（已有默认路由）、第二块有线网卡、无线网卡。无线网卡需支持 AP 模式（RTL8821CE 已实测；多数 `rtw88/mt76/ath` 芯片支持，可先 `iw list | grep -A6 "Supported interface modes"` 确认含 `AP`）。
3. 当前 WAN 正常联网、有默认路由（`ip route show default`）。
4. 当前通过 WAN 侧 SSH/本地终端操作；sudo 可用。
5. **备份**：仓库里有 `scripts/backup-config.sh` 用于安装后备份；安装前如需保留原主机配置，请自行备份 `/etc/netplan`、`/etc/NetworkManager` 等。

> ⚠️ 安装会修改防火墙（`nftables input/forward` 默认 drop，仅放行 WAN/`br0` 的 SSH、2017、2018、br0 的 DHCP/DNS 等），并修改 LAN 有线口/无线口配置；WAN 网卡（默认路由口）的地址/路由不会被修改，WAN 侧 SSH 全程保持可用。

## 2. 预览网卡自动探测

```bash
bash install.sh --detect-only
# WAN_IF=eth0
# LAN_IF=eth1
# WIFI_IF=wlan0
```

规则：
- **WAN** = 默认路由所在网卡
- **LAN 有线** = 除 WAN 外的另一块物理以太网卡（必须有 `/sys/class/net/<if>/device`，自动跳过 docker0/virbr/veth 等虚拟口）
- **WiFi** = 第一块无线网卡（`/sys/class/net/<if>/phy80211` 或 `wireless`）

探测不对、或有多块候选网卡时，显式指定：`--wan-if NAME --lan-if NAME --wifi-if NAME`。

## 3. 一键安装

```bash
cd softbox-router

# 默认：精简为无桌面路由器
sudo bash install.sh

# 保留 Ubuntu 桌面（GNOME / 显示管理器等）
sudo bash install.sh --keep-desktop

# 显式指定网卡 + 自定义 WiFi/面板密码
sudo bash install.sh   --wan-if enp1s0 --lan-if enx00e04c680206 --wifi-if wlp5s0   --ssid SoftBox-AP --wifi-password 'YourWifiPass8+' --admin-password 'YourAdminPass9+'

# 离线 v2rayA deb（先下载 installer_debian_x64_2.5.18.deb）
sudo bash install.sh --v2raya-deb /path/to/installer_debian_x64_2.5.18.deb
```

### 参数一览

| 参数 | 默认 | 说明 |
| --- | --- | --- |
| `--wan-if NAME` | 自动探测 | WAN 网卡（不改其地址/路由） |
| `--lan-if NAME` | 自动探测 | LAN 有线网卡（加入 br0） |
| `--wifi-if NAME` | 自动探测 | LAN 无线网卡（hostapd AP 加入 br0） |
| `--lan-ip IP` / `--lan-prefix N` | `10.171.172.1` / `24` | LAN 网关地址与前缀 |
| `--dhcp-start IP` / `--dhcp-end IP` | 自动 `.100` / `.250` | DHCP 地址池（必须在 LAN 内且避开网关/广播） |
| `--lease-hours N` | `12` | DHCP 租期（1–87600 整数小时） |
| `--ssid NAME` | `SoftBox-AP` | WiFi SSID（1–32 字节） |
| `--wifi-password PWD` | 随机生成 | 8–63 位可打印 ASCII |
| `--admin-password PWD` | 随机生成 | 2018 `/config` 面板密码（用户名 `admin`） |
| `--v2raya-deb PATH` | 联网下载 + sha256 校验 | 离线 v2rayA 2.5.18 x64 deb |
| `--keep-desktop` | 否 | 保留桌面/显示管理器等服务 |
| `--detect-only` | — | 只打印探测到的网卡并退出 |
| `-h, --help` | — | 帮助 |

### 安装脚本流程

1. 依赖：`nftables`、`dnsmasq-base`、`network-manager`、`hostapd`、`iw`、`ethtool`、`python3`；`v2rayA 2.5.18`（下载失败自动改用 GitHub API asset，重新校验 SHA256）。
2. 写配置：sysctl（ip_forward / rp_filter / nf_conntrack_checksum=0）、`/etc/nftables.conf`（按实际 WAN 网卡名渲染）、`/etc/dnsmasq-lan.conf`、`/etc/hostapd/lan.conf`（默认 5GHz VHT80 ch149）、`/etc/luci-lite/{admin_password,defaults.json}`、systemd unit、2018 面板（按实际网卡名渲染）。
3. 服务精简：停用 `cups/cups-browsed/avahi-daemon/ModemManager/openvpn`；默认（无 `--keep-desktop`）还切到 `multi-user.target` 并停用桌面相关服务。
4. NetworkManager：创建 `lan-bridge`（`br0`，`LAN_IP/PREFIX`，`never-default`）与 `lan-port-lan`（绑定 LAN 有线口，桥端口）；无线口设为 unmanaged 交给 hostapd。
5. 防火墙/服务：`nft -c/-f` 加载配置；启用 `nftables`、`dnsmasq-lan`、`hostapd-lan`、`v2raya`、`luci-lite`、`softbox-packet-steering`、`softbox-lan-port`。
6. 输出凭据与后续步骤到 `/root/router-install-info.txt`（600）。

## 4. 安装后第一次检查

```bash
# 从 WAN 侧或 LAN 侧 SSH（LAN 侧：10.171.172.1）
cat /root/router-install-info.txt

# 服务（期望 8 个 active）
systemctl is-active NetworkManager nftables dnsmasq-lan hostapd-lan v2raya luci-lite softbox-packet-steering softbox-lan-port

# 网络
ip -br a show br0; ip route | head -3
sudo bridge link                      # LAN 有线口 + wlan0 均在 br0
sudo hostapd_cli -i <wifi-if> status | grep -E '^(state|ssid|channel|freq)'

# nft
sudo nft list tables                  # table ip router / table ip port_forward
# 面板
curl -s http://127.0.0.1:2018/api/status | head -c 300
```

把一台终端接到 LAN 交换机（或 WiFi `SoftBox-AP`）后应自动获得 `10.171.172.100–250` 地址、网关 `10.171.172.1`、DNS `223.5.5.5, 180.76.76.76`，即可上网。
如果 LAN 口暂时没有插网线（NO-CARRIER），`softbox-lan-port.service` 仍会把它挂进 br0；插线后自动 Link Up。

## 5. 下一步

- 管理面板：`http://<WAN或LAN地址>:2018/config`（用户 `admin`，密码见 info 文件）；可改 LAN/DHCP/WiFi/端口转发/Factory Reset。
- v2rayA 透明代理（可选，需手工配置）：见 [transparent-proxy.md](transparent-proxy.md)。
- 备份：`sudo bash /usr/local/sbin/router-backup-config.sh` → `/root/router-backups/`，详见 [backup-restore.md](backup-restore.md)。

## 6. 卸载 / 回滚

安装脚本没有提供一键卸载（避免误删用户网络配置），手工回滚思路：

```bash
# 停用并禁用 SoftBox 服务
sudo systemctl disable --now luci-lite v2raya hostapd-lan dnsmasq-lan softbox-packet-steering softbox-lan-port nftables
# 恢复 nftables（清空或恢复原 /etc/nftables.conf）
sudo nft flush ruleset
# 删除桥与 LAN 连接，恢复原 LAN 网卡连接
sudo nmcli connection delete lan-bridge lan-port-lan
# 把原来的 LAN 地址加回网卡（示例）
sudo ip addr add <原LAN地址>/24 dev <lan-if>; sudo ip link set <lan-if> up
# 无线网卡交还 NetworkManager
sudo nmcli device set <wifi-if> managed yes
sudo rm -f /etc/systemd/system/{dnsmasq-lan,hostapd-lan,luci-lite,softbox-packet-steering,softbox-lan-port}.service
sudo rm -rf /usr/local/lib/luci-lite /etc/luci-lite
```

若安装前做过整机快照/备份，优先回滚快照。更多排障见 [troubleshooting.md](troubleshooting.md)。

## 7. v2rayA 手工配置（必须由用户完成）

1. 打开 `http://<主机IP>:2017/`，注册管理员，导入订阅并选择节点。
2. 设置 → 透明代理/系统代理：**大陆白名单模式**；实现方式：**TPROXY**；打开「开启 IP 转发」。
3. DNS 设置三条规则：

   | 规则 | DNS 服务器 | 出口 | 域名列表 |
   | --- | --- | --- | --- |
   | 1 | `localhost` | `direct` | `geosite:private` |
   | 2 | `223.5.5.5` | `direct` | `geosite:cn` |
   | 3 | `tcp://8.8.8.8` | **`proxy`** | 留空（默认） |

4. 保存并重启 core；LAN 终端无需任何配置即透明代理；面板停止 core 即恢复直连。

> 关键：规则 3 的出口必须是 `proxy`，不能是 `direct`（否则境外域名 DNS 返回 SERVFAIL）。详见 [transparent-proxy.md](transparent-proxy.md)。

> AI生成
