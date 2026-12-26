# 透明代理（v2rayA + TPROXY / redirect + DNS 分流）

> 安装器只自动完成：装 `v2rayA 2.5.18`（x64 deb，sha256 校验）、drop-in 参数 `--address 0.0.0.0:2017`、nft 放行 WAN/br0 的 2017、启动服务。
> **注册管理员 / 导入订阅 / 选节点 / 开启 TPROXY / DNS 规则必须由用户在 `http://<主机IP>:2017/` 手工完成**（v2rayA 不提供无交互的订阅配置方式，且凭据只应保存在本机）。

## 1. 报名与手动配置步骤

1. 打开 `http://<主机IP>:2017/`（WAN 或 LAN 地址），注册管理员并登录。
2. 「订阅」→ 导入订阅链接；「代理」页选择一个节点并设为默认。
3. 「设置」→ 透明代理/系统代理：**大陆白名单模式**；实现方式：**TPROXY**；开启「开启 IP 转发」（`ipforward`）；规则端口分流模式：大陆白名单模式。
4. 「DNS 设置」三条规则（`dnsMode=hijack`）：

   | # | DNS 服务器 | 出口 | 域名列表 |
   | --- | --- | --- | --- |
   | 1 | `localhost` | `direct` | `geosite:private` |
   | 2 | `223.5.5.5` | `direct` | `geosite:cn` |
   | 3（默认） | `tcp://8.8.8.8` | **`proxy`** | 留空（默认） |

5. 保存并重启 core。看到「正在运行」后，LAN 终端无需任何设置即可透明代理；停止 core 即恢复直连。

> ⚠️ **关键避坑**：默认境外上游 `tcp://8.8.8.8` 的出口必须是 **`proxy`**。如果选成 `direct`，从国内直连 8.8.8.8:53 不通，google/youtube 等境外域名会返回 **SERVFAIL**（国内站点仍正常，因为走 `geosite:cn → 223.5.5.5 direct`）。改完设置记得重启 core；可在 `/etc/v2raya/config.json` 的 `dns_module.upstreams` 里确认 `8.8.8.8:53` 的 `proxy_tag` 是 `"proxy"`。

## 2. 两种实现方式的 nft 配合（安装器已同时兼容）

| v2rayA 设置 | v2rayA 自动生成 | 本机 `table ip router input` 需要的放行 | 备注 |
| --- | --- | --- | --- |
| **TPROXY**（推荐） | `table inet v2raya`（mark `0x40` + `tproxy ip to 127.0.0.1:52345`，TCP+UDP 都接管）、`table inet v2raya_dns`、`ip rule 32765: fwmark 0x40/0xc0 lookup 100` + `table 100 local default dev lo`、监听 `tcp/udp *:52345`、`*:52353` | `br0 meta mark & 0x000000c0 == 0x00000040 accept`（已包含在 `configs/nftables.conf`） | 支持 UDP（除 DNS 外也会被代理） |
| redirect | `table inet v2raya`（LAN TCP `redirect to :52345`、DNS 重定向 `:52353`；无 mark/ip rule）、监听 `tcp *:52345`、`tcp/udp *:52353` | `br0 tcp dport 52345 accept` + `br0 tcp/udp dport 52353 accept`（已包含） | 只代理 TCP；UDP（除 DNS）直连 |

- `configs/nftables.conf` 同时放行了 `tcp 52345`、`tcp/udp 52353` 与 TPROXY mark 0x40，因此两种模式切换后都无需再改防火墙。
- 曾遇到的问题：只放行 52353/TPROXY mark、漏了 `tcp/52345` 时，redirect 模式下 LAN 客户端 ping 通但所有 TCP/HTTP 超时（被 redirect 到 52345 后在 input 被 drop）。已在模板修复。
- 停止 v2rayA core 后 `table inet v2raya*` 与 `ip rule` 自动消失，LAN 恢复直连。
- 多网卡/局域网共享：v2rayA「允许局域网的连接」需打开（默认 TPROXY 透明代理配置会自动监听 `0.0.0.0:52345`）。

## 3. 本地端口

| 端口 | 用途 |
| --- | --- |
| 2017 | v2rayA Web 面板（nft 仅放行 WAN/br0） |
| 52345 | 透明代理入口（tcp/udp；TPROXY 无 mark 时无需可达） |
| 52353 | v2rayA DNS 模块（tcp/udp） |
| 20170 / 20171 / 20172 | 本机 socks / http / 规则分流端口（仅 127.0.0.1/本机） |
| 20170–20172 之外的 `api-in` | v2rayA core StatsService 随机端口（2018 面板自动从 `/etc/v2raya/config.json` 识别） |

## 4. 验证

从 LAN 客户端（例如接在 LAN 交换机上的电脑）：

```bash
# DNS：应返回公网 IP（不是 0.0.0.0/污染 IP）
getent ahosts www.google.com | head -1
getent ahosts www.youtube.com | head -1

# Web
curl -s -o /dev/null -w 'google: %{http_code} %{time_total}s
' --max-time 15 https://www.google.com/generate_204   # 204
curl -s -o /dev/null -w 'youtube: %{http_code} %{time_total}s
' --max-time 15 https://www.youtube.com/            # 200
curl -s -o /dev/null -w 'baidu: %{http_code} %{time_total}s
' --max-time 15 https://www.baidu.com/                # 200

# UDP DNS 查询（在 Linux 客户端）
python3 - <<'EOF'
import socket, struct
def q(server, name):
    s=socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.settimeout(4)
    pkt=struct.pack(">HHHHHH",0x1234,0x0100,1,0,0,0)+b"".join(bytes([len(p)])+p.encode() for p in name.split("."))+b"\x00"+struct.pack(">HH",1,1)
    s.sendto(pkt,(server,53)); d,_=s.recvfrom(512); print(server, name, "answers", struct.unpack(">H", d[6:8])[0])
q("223.5.5.5","www.google.com")
EOF
```

在 SoftBox 主机上：

```bash
ip rule | grep 0x40                                 # TPROXY 模式才有
sudo nft list tables                                # 应含 table inet v2raya / v2raya_dns（core 运行时）
sudo ss -lntup | grep -E '52345|52353'
```

## 5. 故障排查（详细见 troubleshooting.md）

| 症状 | 常见原因 / 处理 |
| --- | --- |
| LAN 客户端 ping 通但网页/DNS 超时 | 若 v2rayA 为 redirect 模式：检查 nft input 是否放行 `br0 tcp 52345`；TPROXY 模式检查 mark 0x40 放行与 `ip rule`/`table 100` 是否存在 |
| 国内站点正常、境外域名打不开且 `getent hosts www.google.com` 无结果 | v2rayA DNS 默认上游出口不是 proxy（`/etc/v2raya/config.json` → `dns_module.upstreams` 里 `8.8.8.8:53` 的 `proxy_tag` 应为 `"proxy"`）；面板 设置→DNS 把该上游出口改为 `proxy` 并重启 core |
| 面板/core 正常但所有网站都慢 | 节点质量/延迟问题；在 v2rayA 面板测速切换节点，或先停 core 确认直连正常 |
| 关闭 v2rayA 后 LAN 仍无法上网 | 检查 `table ip router` 是否存在、`ip_forward=1`、`masquerade` 规则；重载 `nft -f /etc/nftables.conf` |
| 想完全不用透明代理 | v2rayA 面板停止 core 即可恢复直连；也可 `sudo systemctl stop v2raya` |

## 6. 安全提示

- 订阅链接/节点凭据只在 `/etc/v2raya/`（root）中，请勿提交到 Git/公开分享；面板密码自管。
- 面板 `:2017` 仅由 nft 限制在 WAN/br0，若 WAN 侧不可信可改为只绑 LAN IP（修改 `/etc/systemd/system/v2raya.service.d/override.conf` 的 `--address`）。
