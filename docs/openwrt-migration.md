# 从 OpenWrt 迁移端口转发与静态 DHCP

如果你的旧路由器是 OpenWrt（fw4 + dnsmasq），可以用 `scripts/openwrt-migrate.py` 把以下配置自动转到 SoftBox Router：

- `/etc/config/firewall` 的 `config redirect`（端口转发）→ 2018 面板 `port-forwards.json` + nft `table ip port_forward`
- `/etc/config/dhcp` 的 `config host`（静态租约）→ dnsmasq `dhcp-host`（`/etc/dnsmasq.d/static-hosts.conf`）

## 1. 导出（只读，不改旧路由）

在能 SSH 到旧 OpenWrt 的机器上：

```bash
mkdir -p openwrt-export
ssh root@<旧路由IP> 'cat /etc/config/firewall' > openwrt-export/firewall
ssh root@<旧路由IP> 'cat /etc/config/dhcp'     > openwrt-export/dhcp
ssh root@<旧路由IP> 'cat /etc/config/network'  > openwrt-export/network
```

> 导出文件包含真实 MAC/主机名/内网 IP：仅保存在你的本机，**不要提交到公开仓库**。

## 2. 转换

```bash
python3 scripts/openwrt-migrate.py convert \
  --firewall openwrt-export/firewall \
  --dhcp openwrt-export/dhcp \
  --lan-cidr 10.171.172.0/24 \
  --wan-if eth0 \
  --out-dir /tmp/openwrt-import
```

`--lan-cidr` 填 **SoftBox 将要使用的 LAN 网段**（默认 `10.171.172.0/24`）；旧 OpenWrt 的 LAN 网段如果不同，旧规则中的 `dest_ip` 若不在新 LAN 内会被跳过并告警，需要按实际地址调整后再导入（或先让 SoftBox 使用旧路由同网段）。

产物：

| 文件 | 内容 |
| --- | --- |
| `port-forwards.json` | 与 2018 面板同结构的规则数组（`id/name/proto/wan_port/lan_ip/lan_port/enabled`） |
| `port-forwards.nft` | `table ip port_forward`（每条 `both` 规则生成 tcp+udp 两条 DNAT） |
| `static-hosts.conf` | `dhcp-host=MAC,IP[,NAME]` 行（放 `/etc/dnsmasq.d/static-hosts.conf`） |
| `report.md` | 映射表、跳过项与告警（含真实 MAC/主机名，注意保密） |

转换规则（对齐 OpenWrt fw4 语义）：

| OpenWrt | SoftBox |
| --- | --- |
| `config redirect` / `src wan` / `target DNAT` / 未 disabled | 一条面板规则（`enabled: true`） |
| 未写 `proto`（fw4 默认 `tcp udp`） | `proto: "both"`（nft 生成 tcp、udp 各一条） |
| `proto 'tcp'` / `'udp'` | `tcp` / `udp` |
| `src_dport` | `wan_port`（单端口；范围/列表跳过并告警） |
| `dest_port` 缺省 | 按 `src_dport`（OpenWrt 缺省语义） |
| `dest_ip` | `lan_ip`（必须在 `--lan-cidr` 内） |
| `name` | 规则名（非法字符替换为 `_`，≤32 字符，重名追加序号） |
| 冲突 SoftBox 保留端口（22/53/67/68/2017/2018/52345/52353/20170–20172） | 跳过并告警 |
| `config host` 的 `list mac` + `ip` + `name` | `dhcp-host=<mac>,<ip>[,<name>]`（MAC 小写；无 name 省略） |

## 3. 在 SoftBox 主机上应用

把 `/tmp/openwrt-import` 拷到 SoftBox（`scp -r`），然后：

```bash
sudo python3 /root/softbox-router/scripts/openwrt-migrate.py apply --in-dir /tmp/openwrt-import
```

`apply` 会：

1. 用当前 `br0` 的 LAN 网段校验每条规则（目标必须在 LAN 内、端口不冲突、不是保留端口）；**若 SoftBox 当前 LAN 网段与 `--lan-cidr` 不一致会报错**（可先通过 2018 `/config` 改 LAN 网段，或 `--skip-lan-check` 跳过，不推荐）。
2. 写 `/etc/dnsmasq.d/static-hosts.conf`，必要时在 `/etc/dnsmasq-lan.conf` 追加 `conf-dir=/etc/dnsmasq.d,*.conf`。
3. 写 `/etc/luci-lite/port-forwards.json` 与 `/etc/nftables.d/port-forwards.nft`，先 `nft -c -f` 再 `nft -f`。
4. 重启 `dnsmasq-lan`。

```bash
# 干跑（只校验，不写文件/不重启）
sudo python3 scripts/openwrt-migrate.py apply --in-dir /tmp/openwrt-import --dry-run
```

> 也可以把 `port-forwards.json` 通过 2018 面板 API `POST /api/portforwards`（`{"rules":[...]}`）导入，面板会按同样规则校验并生成 nft 规则；静态租约文件直接复制到 `/etc/dnsmasq.d/static-hosts.conf` 后 `sudo service dnsmasq-lan restart`。

## 4. 验证

```bash
sudo nft list table ip port_forward | grep -c dport        # 应等于规则数×协议数（both 为 ×2）
grep -c '^dhcp-host=' /etc/dnsmasq.d/static-hosts.conf
# 在 LAN 客户端用静态租约 MAC 做一次 DHCP，应得到预留 IP
# 从 WAN 侧访问一条转发规则（如 ssh -p <WAN端口> user@<WAN IP>），确认 DNAT 生效
```

## 5. 注意

- 旧 OpenWrt 的 passwall/adblock/naiveproxy 等插件不在迁移范围；透明代理用 v2rayA 重新配置（见 [transparent-proxy.md](transparent-proxy.md)）。
- 旧 OpenWrt 的 DHCP 池/租期/静态地址约定可能与 SoftBox 默认不同，导入后可用 2018 `/config` 调整 DHCP 起止/租期以对齐。
- 若旧路由是 `firewall3/iptables` 的旧版 OpenWrt，导出的 `/etc/config/firewall` 语法基本相同，但转换器按 fw4 的 `redirect` 语义处理；请先看 `report.md` 的告警。
- 如新旧两台路由同时在线，不要把两者的 LAN 接到同一二层网络（默认都是 `10.171.172.1/24`，会 IP 冲突）；切换时先停旧路由。
