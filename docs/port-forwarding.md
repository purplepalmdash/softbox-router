# 端口转发

## 1. 通过 2018 面板管理

1. 打开 `http://<WAN或LAN地址>:2018/config` → 「端口转发」标签。
2. 填写：名称、协议（tcp / udp / both）、WAN 端口、LAN 目标 IP、LAN 端口、是否启用 → 保存。
3. 面板会先校验规则，再生成 `/etc/nftables.d/port-forwards.nft`，用 `nft -c -f` 语法校验后 `nft -f` 加载，同时把规则写入 `/etc/luci-lite/port-forwards.json`。

规则示例：

| 名称 | 协议 | WAN 端口 | LAN 目标 | 说明 |
| --- | --- | --- | --- | --- |
| `ssh-host1` | both | 10022 | `10.171.172.21` : 22 | 从 WAN 侧访问内网主机 SSH |
| `web-host2` | tcp | 48080 | `10.171.172.22` : 8080 | 发布内网 Web 服务 |
| `game-udp` | udp | 27015 | `10.171.172.23` : 27015 | UDP 转发 |

生成的 nft 规则（`table ip port_forward`）：

```
table ip port_forward {
  chain prerouting {
    type nat hook prerouting priority dstnat; policy accept;
    iifname "<wan-if>" tcp dport 10022 dnat ip to 10.171.172.21:22 comment "ssh-host1"
    iifname "<wan-if>" udp dport 10022 dnat ip to 10.171.172.21:22 comment "ssh-host1"
  }
}
```

## 2. 校验规则

- 最多 50 条规则；名称 1–32 字符（字母/数字/空格/`_` `.` `-`）。
- 端口 1–65535；WAN 端口唯一（按协议展开，`both` 同时占用 tcp+udp）。
- **保留端口**（禁止映射）：`22, 53, 67, 68, 2017, 2018, 52345, 52353, 20170, 20171, 20172`。
- 目标 IP 必须在当前 LAN 子网内，且不能是网络地址/广播地址/网关自身。
- 写临时文件 → `nft -c -f` 校验通过后替换旧文件并加载；失败保留旧规则。

## 3. 从旧 OpenWrt 批量导入

`scripts/openwrt-migrate.py` 可把 OpenWrt `/etc/config/firewall` 的 `config redirect` 转成上述规则格式并（可选）应用，详见 [openwrt-migration.md](openwrt-migration.md)。

## 4. 生效前提

- 从**外网**访问时，还需要在上级路由器（如 `192.168.1.1`）把对应端口端口映射/转发到本主机的 WAN IP（或使用上级的 DMZ 功能）。
- 从 LAN 内部访问 `<WAN IP>:<WAN端口>` 不会命中只匹配 `iifname "<WAN>"` 的 DNAT 规则（这是有意设计，避免 LAN 回环混淆）；请在 LAN 内直接访问 `LAN_IP:LAN端口`。
- 如果 LAN 网段被修改，已有转发规则的目标若不在新子网内，面板会提示更新。

## 5. API 直调（可选）

```bash
# 读取当前规则（Basic admin）
curl -s -u admin:"$ADMIN_PW" http://127.0.0.1:2018/api/config | python3 -m json.tool | grep -A20 portforwards

# 覆盖保存全部规则
curl -s -u admin:"$ADMIN_PW" -H 'Content-Type: application/json' \
  -d '{"rules":[{"name":"ssh-host1","proto":"both","wan_port":10022,"lan_ip":"10.171.172.21","lan_port":22,"enabled":true}]}' \
  http://127.0.0.1:2018/api/portforwards
```

> AI生成
