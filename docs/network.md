# 网络拓扑、地址规划与防火墙

## 1. 拓扑

```
Internet
  │
上级路由器（如 192.168.1.1，WAN 所在网段）
  │ WAN 网卡（保留原 IP/网关，安装器不改）
┌─┴─────────────────────────────────────────────┐
│ SoftBox Router 主机（Ubuntu 22.04 x86_64）     │
│   br0 网桥 10.171.172.1/24（never-default）    │
│    ├─ LAN 有线网卡（板载 / USB / PCI透传）→ 交换机 → 有线终端
│    └─ WiFi 网卡（hostapd bridge=br0）→ 无线终端
│   服务：nftables · dnsmasq-lan · hostapd-lan · │
│         v2rayA(:2017) · luci-lite(:2018)       │
└────────────────────────────────────────────────┘
```

## 2. 默认地址规划

| 项 | 默认值 | 说明 |
| --- | --- | --- |
| LAN 子网 | `10.171.172.0/24` | 可用 `--lan-ip/--lan-prefix` 修改；/config 也可改 |
| LAN 网关（br0） | `10.171.172.1` | 面板 LAN 地址；`never-default`（默认路由仍走 WAN） |
| DHCP 池 | `10.171.172.100–250` | 可改；自动避开网关/网络/广播地址 |
| DHCP 租期 | `12h` | 1–87600 小时可调 |
| 下发 DNS | `223.5.5.5, 180.76.76.76` | dnsmasq 上游同地址；开启 v2rayA 后 LAN 的 :53 会被重定向到 v2rayA DNS 模块 |
| WAN | 保持原配置 | 脚本不改 WAN 的地址/网关/DNS |

## 3. 端口与放行范围

| 端口 | 服务 | 放行范围 |
| --- | --- | --- |
| 22 | sshd | WAN 网卡、br0 |
| 67/53 | dnsmasq（br0 上 DHCP/DNS） | br0 |
| 2017 | v2rayA 面板（0.0.0.0 监听，nft 控制访问） | WAN 网卡、br0 |
| 2018 | luci-lite 状态/配置面板 | WAN 网卡、br0 |
| 52345 | v2rayA 透明代理入口（TPROXY / redirect 共用；redirect 模式 TCP 重定向到此端口） | br0（`tcp 52345` + TPROXY `mark 0x40`） |
| 52353 | v2rayA DNS（防污染） | br0（`tcp/udp 52353`） |
| 20170/20171/20172 | v2rayA 本地 socks/http/规则端口（仅本机） | 本机循环/本地访问，不对外放行 |
| 其他 | 无 | 默认 drop |

## 4. nftables 规则文件

`/etc/nftables.conf`（安装时按实际 WAN 网卡名渲染；模板 `configs/nftables.conf`）：

- `table ip router`
  - `input`（默认 drop）：`lo`；`ct state established,related`；WAN 网卡 DHCP 客户端回包（udp 67→68）；SSH 22（WAN/br0）；2017/2018（WAN/br0）；br0 的 67、53；**br0 `tcp 52345`（v2rayA redirect 模式）**；br0 `tcp/udp 52353`（v2rayA DNS）；br0 TPROXY `mark & 0xc0 == 0x40`；ICMP echo（WAN/br0）。
  - `forward`（默认 drop）：`established,related`；`ct status dnat accept`（端口转发回程/转发）；`iif br0 oif WAN`。
  - `postrouting`：`oif WAN ip saddr <LAN_CIDR> masquerade`。
- `table ip port_forward`（`/etc/nftables.d/port-forwards.nft`，由 2018 面板生成，`include` 进 `/etc/nftables.conf`）：`prerouting` DNAT（`iifname "<WAN>" ... dnat ip to lan_ip:lan_port`）。
- `table inet v2raya` / `table inet v2raya_dns`：v2rayA 启动时自动生成（TPROXY 时含 `mark 0x40`、`tproxy ip to 127.0.0.1:52345`、DNS 劫持；redirect 时含 `redirect to :52345`）；停止 v2rayA core 即自动移除，LAN 恢复直连。
- 规则文件只管理 `table ip router`，不会 `flush ruleset`，不会误伤 v2rayA 等其它表；改规则先 `sudo nft -c -f /etc/nftables.conf` 再 `sudo nft -f /etc/nftables.conf`。

## 5. 数据流

1. **普通上网**：LAN 客户端 → br0 → `forward`（br0→WAN）→ `postrouting masquerade` → WAN → 上级路由。
2. **透明代理（v2rayA TPROXY）**：LAN 流量在 `table inet v2raya` 被 mark 0x40 → `tproxy to 127.0.0.1:52345` → v2rayA core 按规则分流（直连/代理）→ 出站回到 `table ip router` → WAN。
3. **透明代理（redirect 模式）**：LAN TCP 被 `redirect to :52345`（需要 input 放行 `tcp 52345`），DNS 走 `:52353`；仅 TCP 被代理（除 DNS 外的 UDP 直连）。
4. **DNS（开启 v2rayA）**：LAN 的 :53 查询被 mark 并 redirect 到 `:52353`，由 v2rayA DNS 按规则分流（私有/国内直连，其余走 `tcp://8.8.8.8` 经 proxy）。
5. **端口转发**：WAN 入 → `table ip port_forward prerouting` DNAT → `forward` 的 `ct status dnat accept` 放行 → LAN 目标。

## 6. 改 LAN 网段（/config）

在 2018 `/config` 修改 LAN 地址/掩码后，`server.py` 会自动：
- 修改 NetworkManager `lan-bridge` 地址并 `nmcli connection up`（失败回滚）；
- 同步平移 DHCP 范围（保持主机偏移）与 router 选项、清空旧租约；
- 用新网段更新 `/etc/nftables.conf` 的 masquerade 规则（`nft -c` 校验后加载）；
- 重启 `dnsmasq-lan`、`v2raya`，必要时让 WiFi 终端重认证 + 有线口链路 down/up 1 秒；
- 检查端口转发目标是否仍在新的 LAN 子网内并给出提示。
