# 架构说明

## 1. 组件总览

```mermaid
flowchart TB
  I((Internet)) --> R["上级路由器<br/>WAN 网段"]
  subgraph HOST["Ubuntu 22.04 Desktop 小主机（物理机 / VM）"]
    WAN["WAN 网卡（保持原地址/路由）"]
    BR["br0 网桥 10.171.172.1/24"]
    LANW["LAN 有线网卡<br/>板载 / USB / PCI透传"]
    LANWIFI["无线网卡（AP）<br/>hostapd bridge=br0"]
    NFT["nftables：table ip router<br/>input/forward 默认 drop · masquerade<br/>table ip port_forward：DNAT"]
    TP["v2rayA 透明代理入口 :52345 / DNS :52353"]
    NM["NetworkManager<br/>netplan-eth0 / lan-bridge / lan-port-lan"]
    DNS["dnsmasq-lan<br/>DHCP .100–.250 · DNS 223.5.5.5/180.76.76.76<br/>+ /etc/dnsmasq.d/*.conf 静态租约"]
    V2["v2rayA 2.5.18 :2017<br/>TPROXY 或 redirect · 大陆白名单 · DNS 分流"]
    UI["luci-lite :2018<br/>/ 只读状态 · /config 配置<br/>/api/status · /api/config"]
    RPS["softbox-packet-steering<br/>WAN rx→CPU0 / LAN rx→CPU1"]
    LP["softbox-lan-port<br/>开机确保 LAN 桥端口激活"]
  end
  subgraph LAN["LAN 10.171.172.0/24"]
    SW["交换机 → 有线终端"]
    WIFI["无线终端"]
  end
  R --> WAN --> NFT
  NFT --> BR
  BR --> LANW --> SW
  BR --> LANWIFI --> WIFI
  NFT --> TP --> V2
  V2 --> NFT
  NM -.-> BR
  DNS -.-> BR
  UI -->|"读写配置 + 采集 /proc /sys"| HOST
  RPS -.-> HOST
  LP -.-> NM
```

## 2. 文件与单元

| 路径 | 作用 |
| --- | --- |
| `/etc/nftables.conf` + `/etc/nftables.d/port-forwards.nft` | `table ip router`（NAT/防火墙）+ `table ip port_forward`（DNAT，面板维护） |
| `/etc/dnsmasq-lan.conf` + `/etc/dnsmasq.d/*.conf` | DHCP/DNS；静态租约放 `/etc/dnsmasq.d/static-hosts.conf` |
| `/etc/hostapd/lan.conf`（600） | Wi-Fi AP（默认 5GHz VHT80 ch149） |
| `/etc/NetworkManager/system-connections/{lan-bridge,lan-port-lan}.nmconnection` | br0 与 LAN 有线桥端口（WAN 连接保持原样） |
| `/etc/NetworkManager/conf.d/99-unmanaged-wifi.conf` | 无线网卡交给 hostapd |
| `/etc/sysctl.d/99-softbox-router.conf` | ip_forward=1、rp_filter=2、nf_conntrack_checksum=0 |
| `/etc/luci-lite/{admin_password,defaults.json,port-forwards.json}` | 面板密码、出厂默认、端口转发数据（前两者 600） |
| `/etc/v2raya/`（root） | v2rayA 面板/core 数据库与订阅/节点（用户配置，勿公开） |
| `/usr/local/lib/luci-lite/` | 2018 面板代码（Python 3 标准库，无第三方依赖） |
| `/usr/local/sbin/router-backup-config.sh`、`router-restore-config.sh` | 备份/恢复 |
| `/root/router-install-info.txt`（600） | 安装交付信息（密码/URL/步骤） |

## 3. systemd 单元

- `nftables.service`（系统自带，加载 `/etc/nftables.conf`）
- `dnsmasq-lan.service` — `dnsmasq --keep-in-foreground --conf-file=/etc/dnsmasq-lan.conf`
- `hostapd-lan.service` — `hostapd /etc/hostapd/lan.conf`
- `v2raya.service` + drop-in（`--address 0.0.0.0:2017`）
- `luci-lite.service` — `python3 -u /usr/local/lib/luci-lite/server.py --port 2018`
- `softbox-packet-steering.service` — 每此开机执行 RPS 分核脚本
- `softbox-lan-port.service` — 每此开机确保 `lan-port-lan` 激活（LAN 口无载波时也能挂入 br0）

## 4. 安全边界

- 防火墙默认 drop；管理面（22/2017/2018）只允许 WAN 网卡与 br0 访问，不对其它接口开放。
- v2rayA 面板监听 `0.0.0.0:2017`（便于重启时绑定不依赖 WAN IP），由 nftables 控制仅 WAN/br0 可达；如担心可在 drop-in 改为只绑 LAN IP。
- 2018 `/config` 为 HTTP Basic（明文 HTTP），设计用于家庭/可信 LAN，不建议暴露到公网。
- 面板与文档不落盘任何明文密码到仓库；密码只在主机 `/etc/luci-lite/`、`/etc/hostapd/lan.conf`、`/root/router-install-info.txt`（600）。
