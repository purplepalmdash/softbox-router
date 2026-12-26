# DHCP 与 DNS（dnsmasq-lan）

## 1. 默认配置

`/etc/dnsmasq-lan.conf`（安装生成；模板 `configs/dnsmasq-lan.conf`）：

```
interface=br0
bind-interfaces

dhcp-range=10.171.172.100,10.171.172.250,255.255.255.0,12h
dhcp-authoritative
dhcp-option=option:router,10.171.172.1
dhcp-option=option:dns-server,223.5.5.5,180.76.76.76
dhcp-leasefile=/var/lib/misc/dnsmasq.leases

no-resolv
server=223.5.5.5
server=180.76.76.76

cache-size=1000
domain-needed
bogus-priv

conf-dir=/etc/dnsmasq.d,*.conf
```

- 只绑定 `br0`（LAN 侧）；动态租约 `/var/lib/misc/dnsmasq.leases`。
- dnsmasq 本身**:53**（`10.171.172.1:53`）可回答 LAN 客户端查询；下发的 DNS 为公共 DNS `223.5.5.5/180.76.76.76`。
- 开启 v2rayA 透明代理后，LAN 的 :53 查询会在 nft prerouting 被截获重定向到 v2rayA DNS 模块 `:52353`，由 v2rayA 按分流规则解析（此时上游 DNS 的可用性由 v2rayA DNS 配置决定，见 [transparent-proxy.md](transparent-proxy.md)）。

## 2. 静态 DHCP 租约（`dhcp-host`）

把静态租约写入 `/etc/dnsmasq.d/*.conf`（推荐 `static-hosts.conf`），无需改主配置：

```
# /etc/dnsmasq.d/static-hosts.conf
dhcp-host=aa:bb:cc:11:22:33,10.171.172.21,desktop-pc
dhcp-host=aa:bb:cc:44:55:66,10.171.172.22,laptop
dhcp-host=aa:bb:cc:77:88:99,10.171.172.23
```

- 格式：`dhcp-host=<MAC>,<IP>[,<主机名>]`；MAC 不区分大小写；主机名可省略（以上为示例，替换为你的设备 MAC/IP）。
- 静态 IP 可以落在 DHCP 池内（dnsmasq 会保留不动态分配）或池外（仍在 `br0` 子网内）。
- 修改后重载：`sudo service dnsmasq-lan restart`；验证：

```bash
grep -c '^dhcp-host=' /etc/dnsmasq.d/static-hosts.conf
journalctl -u dnsmasq-lan -n 20 --no-pager
```

> 脚本 `scripts/openwrt-migrate.py` 可以把旧 OpenWrt `/etc/config/dhcp` 的 `config host` 自动转换成此文件（见 [openwrt-migration.md](openwrt-migration.md)）。

## 3. 通过 2018 面板修改

`/config` → 「DHCP」可改起止地址、租期（1–87600 整数小时，含 60/100/360/500 天快捷值）。保存即写入 `/etc/dnsmasq-lan.conf` 的 `dhcp-range`/`dhcp-option=option:router` 并重启 `dnsmasq-lan`；地址必须在当前 LAN 内且非网关/网络/广播地址。

## 4. 主机自身 DNS

- 本机 `/etc/resolv.conf` 保持公共 DNS（如 `223.5.5.5`/`180.76.76.76`）或由 v2rayA 写入 `127.2.0.17:53`；`/etc/resolv.conf` 若指向已失效的 VPN DNS（如 `10.0.0.2`）会导致主机全部域名解析失败，先检查这里。
- 主机访问互联网走自己的路由（默认 WAN 网关），与 LAN 客户端是否开启透明代理无关。

## 5. 排障速查

```bash
# 租约
cat /var/lib/misc/dnsmasq.leases
# 客户端是否拿到地址/网关/DNS（在客户端）
ip -br a; ip route; cat /etc/resolv.conf
# 本机验证 DHCP/DNS 服务
sudo ss -lntup | grep -E ':53 |:67 '
# 抓包看重启/续租（可选）
sudo tcpdump -ni br0 port 67 or port 68
```
