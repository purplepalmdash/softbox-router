# 配置管理（2018 `/config`）

> 入口：`http://<WAN或LAN地址>:2018/config`，用户 `admin`，密码见 `/root/router-install-info.txt`。所有写入都先校验、失败回滚；校验通过才落盘并重载对应服务。

## 1. 功能与行为

| 标签页 | 可改项 | 落盘 / 生效 | 校验与回滚 |
| --- | --- | --- | --- |
| **LAN 接口** | 地址、掩码；`force_clients`（让 WiFi 终端 deauth 重连、有线口 down/up 1 秒，强制重新 DHCP） | NetworkManager `lan-bridge` 地址；`/etc/nftables.conf` 的 masquerade 网段；`/etc/dnsmasq-lan.conf` 的 dhcp-range/router（按偏移平移）；清空旧租约（跨网段时）；重启 dnsmasq-lan、v2raya；重挂无线到 br0 | 地址/掩码合法性；不能是网络/广播地址；不能与 WAN 子网重叠；`nft -c` 先校验；`nmcli` 失败回滚旧地址；`dnsmasq`/`nft` 出错返回明确错误 |
| **DHCP** | 起止地址、租期（1–87600 整数小时；下拉含 60/100/360/500 天快捷值） | `/etc/dnsmasq-lan.conf`（`dhcp-range`, `dhcp-option=option:router`），重启 `dnsmasq-lan` | 地址必须在 LAN 内、非网关/广播/网络地址；start ≤ end；租期整数范围 |
| **WiFi 设置** | SSID、密码（解锁后显示当前值） | `/etc/hostapd/lan.conf`（600），重启 `hostapd-lan` | SSID 1–32 字节无控制字符；密码 8–63 可打印 ASCII；重启后 15 秒内轮询 `hostapd_cli status` 必须 `state=ENABLED` 且 SSID 一致，否则恢复旧配置并重启 |
| **端口转发** | 增删改、启停 | `/etc/luci-lite/port-forwards.json` + `/etc/nftables.d/port-forwards.nft`（`table ip port_forward`） | 名称/协议/端口范围/保留端口/目标 IP 必须在 LAN 内且非网关/重复 WAN 端口；先写临时文件 `nft -c -f` 通过后再替换并 `nft -f` |
| **Factory Reset** | 需输入 `RESET` 确认 | 恢复 `/etc/luci-lite/defaults.json` 中的 LAN、DHCP 默认、WiFi 默认；清空所有端口转发 | 不动 SSH、v2rayA 配置、2018 管理密码 |

## 2. "改 LAN 地址" 的连锁处理

`apply_lan_config()` 按顺序做：
1. 校验新地址/掩码不与 WAN 冲突；准备新 dnsmasq 文本（新旧网段按网络地址偏移平移 DHCP 池；若平移后无效则回退给网关两侧的可用范围）。
2. 用新网段生成 `/etc/nftables.conf` 的 masquerade 规则并用 `nft -c -f` 校验。
3. `nmcli connection modify lan-bridge ipv4.addresses <new>/<prefix>` + `connection up lan-bridge`；失败则改回旧地址并重新 up。
4. 若 `wlan0` 被移出 br0，重新 `ip link set <wifi> master br0`。
5. 写入 dnsmasq 文本；若跨网段先清空租约文件；替换 nftables 并 `nft -f`；重启 `dnsmasq-lan`、`v2raya`。
6. `force_clients`：WiFi 已关联终端 `deauthenticate`（让其重新 DHCP/重连），有线口 `down/up` 1 秒。
7. 检查已有端口转发目标是否仍在新的 LAN 子网内，不在则返回警告（规则保留，等待用户更新）。

**注意**：改 LAN 后旧 LAN 地址上的面板访问会失效，WAN 侧 `<WAN IP>:2018` 不受影响；LAN 客户端需要重新获取 DHCP 地址。

## 3. 已知边界

- 非 NetworkManager 管理的临时桥端口（如调试用 veth）在 `nmcli connection up lan-bridge` 后会被移出 br0——真实环境只有 LAN 有线口（NM 管理）和无线口（面板会自动重挂），不受影响。
- 修改 WiFi 只改 SSID/密码，不改变信道/频段（5GHz/2.4GHz 切换见 [wifi.md](wifi.md)）。
- `/etc/luci-lite/defaults.json` 是安装时的初始默认值；通过面板改 WiFi 不会回写 defaults，Factory Reset 会回到安装默认。
- 面板 HTTP Basic 明文，仅建议家庭/可信 LAN。

## 4. 命令行等价操作

不想用面板时可直接编辑文件 + 重载：

```bash
sudo nano /etc/dnsmasq-lan.conf && sudo service dnsmasq-lan restart     # DHCP
sudo nano /etc/hostapd/lan.conf && sudo service hostapd-lan restart     # WiFi
sudo nft -c -f /etc/nftables.conf && sudo nft -f /etc/nftables.conf     # nftables
```
