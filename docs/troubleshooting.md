# 排障手册（FAQ）

> 所有命令在 SoftBox 主机上执行（`ssh <user>@<主机IP>`，可 `sudo`）。先看 `/root/router-install-info.txt` 与 `journalctl -u <service> -n 100 --no-pager`。

## 1. LAN 客户端完全无法上网（但能 ping 通网关）

**典型现象**：LAN 客户端 ping 网关/外部 IP 通，但网页/DNS 超时；SoftBox 主机自己却能上网（主机出站走 output 链，不经过 input 过滤）。

**检查顺序**：
1. 是否启用了 v2rayA：
   - `sudo nft list tables` 看是否有 `table inet v2raya`（v2rayA core 在跑）。
   - **redirect 模式**：v2rayA 把 LAN TCP 重定向到本机 `52345`，`nft` 的 `input` 必须放行 `tcp 52345`（本仓库模板已包含 `iifname "br0" tcp dport 52345 accept`；旧版本可能漏了这条 → 手动补上并 `sudo nft -f /etc/nftables.conf`）。
   - **TPROXY 模式**：检查 `ip rule` 有 `fwmark 0x40/0xc0 lookup 100`、`ip route show table 100` 为 `local default dev lo`、nft input 有 `br0 meta mark & 0xc0 == 0x40 accept`。
   - 临时验证：`sudo systemctl stop v2raya`（停止面板/core 并移除 v2raya 表）→ 若 LAN 立即恢复直连上网，说明是 v2rayA 配置/节点问题；确认直连路由 (`ip_forward=1`、masquerade、`table ip router` 存在) 正常。
2. 检查 NAT/转发：
   ```bash
   cat /proc/sys/net/ipv4/ip_forward          # 1
   sudo nft list table ip router | grep -E 'masquerade|iifname|oifname|policy'
   sudo nft -c -f /etc/nftables.conf && sudo nft -f /etc/nftables.conf
   ```
3. 检查 LAN 口/网桥：`sudo bridge link` 应看到 LAN 有线口与无线口都在 `br0`；Linux 客户端看 `ip route` 默认网关是否为 LAN IP。

## 2. 国内网站正常，google/youtube 打不开；`getent hosts www.google.com` 无结果

**根因**：v2rayA DNS 默认境外上游（通常是 `tcp://8.8.8.8`）的**出口是 `direct`**（直连 8.8.8.8:53 从国内不通）→ 返回 SERVFAIL。
**修复**：v2rayA 面板 → 设置 → DNS 设置：默认/第 3 条规则 `tcp://8.8.8.8` 的出口选 **`proxy`**，保存并重启 core。确认：

```bash
sudo python3 - <<'EOF'
import json
d=json.load(open("/etc/v2raya/config.json"))
for u in (d.get("dns_module") or {}).get("upstreams", []): print(u.get("addr"), u.get("protocol"), u.get("proxy_tag"))
EOF
# 期望 8.8.8.8:53 tcp proxy
```

验证数据面是否正常（绕过 DNS）：`curl --resolve www.google.com:443:<已知google IP> -s -o /dev/null -w '%{http_code}
' https://www.google.com/generate_204` 若 204，说明只差 DNS 出口。

## 3. DNS 查询返回 SERVFAIL / 网页解析很慢

- 同第 2 节（默认上游 direct）。
- 客户端 DNS 被本地其他 DNS 覆盖（检查客户端 `cat /etc/resolv.conf` 是否指向 223.5.5.5/网关）。
- SoftBox 主机自身 `/etc/resolv.conf` 指向不可达 DNS（如旧 VPN 的 `10.0.0.2`）→ 改成 `223.5.5.5`/`180.76.76.76` 或检查 v2rayA 写入的 `127.2.0.17`。

## 4. Wi-Fi 搜不到 / 连不上 / 只有 2.4GHz 没有 5GHz

- 检查 AP：`sudo hostapd_cli -i <wifi-if> status | grep -E '^(state|ssid|channel|freq|vht_)'`；`sudo iw dev <wifi-if> info | grep -E 'ssid|channel|width'`。
- `hostapd-lan` 没起来：`sudo journalctl -u hostapd-lan -n 50 --no-pager`；确认无线网卡支持 AP（`iw list` 含 `AP`）、`rfkill list` 无阻塞、信道在 CN 规制下可用（5GHz 用 36–48 或 149–165；52–64 为 DFS；100–144 disabled）。
- 5GHz 搜不到：RTL8821CE 等单射频卡同一时间只能 2.4G/5G 二选一（不能双频）；不支持 5GHz 的客户设备或距离远都会导致搜不到/信号弱——回退 2.4GHz 见 [wifi.md](wifi.md) 第 3 节。
- 开机后 `bridge link` 里没有 LAN 有线口：检查 `systemctl status softbox-lan-port`；无载波时该 unit 仍会 `nmcli connection up lan-port-lan` 把 LAN 口挂进 br0。手动：`sudo nmcli connection up lan-port-lan`。

## 5. 面板打不开（2018 / 2017）

- nft 只放行 **WAN 网卡与 br0** 到 22/2017/2018：确认从这两个网络访问；`sudo nft list chain ip router input | grep -E '2017|2018'`。
- 服务状态：`systemctl is-active luci-lite v2raya`；端口：`sudo ss -lntup | grep -E '2017|2018'`。
- 2018 只读状态页免密；`/config` 与 `/api/config` 需 Basic `admin` + `/etc/luci-lite/admin_password`。
- 日志：`journalctl -u luci-lite -n 100 --no-pager`。

## 6. 主机能上网但容器/其他接口被拦 / 端口被 drop

- `table ip router input/forward` 默认 drop：只放行了 `lo`、established、WAN 口 DHCP 客户端回包、WAN/br0 的 22/2017/2018、br0 的 67/53/52345/52353/mark 0x40、ICMP。需要额外端口请用端口转发或自行在 `/etc/nftables.conf` 添加并 `nft -c/-f`。
- 端口转发校验失败：WAN 端口不能是保留端口（22、53、67、68、2017、2018、52345、52353、20170–20172）；目标必须在 LAN 子网内且非网关/广播/网络地址。

## 7. 改 LAN 网段后连不上

- 面板改 LAN 后旧 LAN 地址失效，用 WAN 侧 `<WAN IP>:2018` 或新 LAN 地址访问；LAN 客户端需重新拿 DHCP（`force_clients` 会踢 WiFi 重认证 + 有线口 bounce 1s）。
- 若在改 LAN 时断链：`ip -br a show br0` 看地址；`sudo nmcli connection modify lan-bridge ipv4.addresses <地址>/<前缀> && sudo nmcli connection up lan-bridge`；检查 `/etc/nftables.conf` masquerade 网段是否新网段。
- 端口转发目标不在新子网时会收到警告，需要更新规则。

## 8. 重启后失联（尤其 VM）

- 虚拟机场景：guest `sudo reboot` 后若宿主机没有自动重新启动（如 libvirt `on_reboot=destroy` 或 QEMU `-no-reboot`），需在宿主机执行 `sudo virsh start <domain>`（或控制台查看）。配置本身在重启前已落盘。
- 物理机：确认 WAN 口灯/协商正常；`nftables` 默认 drop 但不影响已建立的 SSH；如果改了 WAN 网卡名，需重新运行 `install.sh` 或手动修 nft 中的 WAN 网卡名（`sed`/重装）。

## 9. 安装脚本报错

| 报错 | 处理 |
| --- | --- |
| `未能自动探测 WAN/LAN/WiFi 网卡` | 用 `--detect-only` 看探测结果；用 `--wan-if/--lan-if/--wifi-if` 显式指定；无线网卡必须存在且支持 AP |
| `WAN 当前是无线网卡 ... 无法同时作为 AP` | WAN 需用有线网卡；`--wan-if` 指定有线口，无线留给 AP |
| `等待 dpkg 锁超时` | Ubuntu 后台 `unattended-upgrades` 正在更新；等它结束或 `pgrep -a unattended-upgrade` 查看，脚本会等待最长 30 分钟 |
| `找不到网卡 xxx` | 网卡尚未出现/名称不对；`ip -br link` 确认 |
| `apt 安装失败` | 检查 WAN 是否可上网/DNS；先修好网络或手动 `sudo apt-get install nftables dnsmasq-base hostapd iw ethtool` 后重试 |
| `v2rayA 下载失败` | 用 `--v2raya-deb /path/installer_debian_x64_2.5.18.deb` 离线安装（sha256 见 `install.sh` 顶部） |

## 10. 常用“一键恢复”手段

- 面板 **Factory Reset**（`/config` 里输入 RESET）：恢复默认 LAN `.172.1/24`、默认 DHCP、默认 WiFi、清空端口转发。
- 备份恢复：`sudo bash /usr/local/sbin/router-restore-config.sh <backup.tar.gz> --apply`。
- 重新跑安装：`sudo bash install.sh`（幂等：保留已有端口转发/静态租约/默认密码；会对齐配置）。

> AI生成
