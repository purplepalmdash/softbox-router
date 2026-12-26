# Roadmap

## v1.0.1（开源规范补全，已完成）

- [x] `CONTRIBUTING.md` / `SECURITY.md` / `CODE_OF_CONDUCT.md`
- [x] README 徽章与社区入口；交付包纳入社区文档
- [x] Issue 同步支持 `state: closed` 自动关闭已完成任务（0001–0010 已关闭）

## v1.0.0（首个公开版本，已完成）

- [x] 一键安装脚本：网卡自动探测（WAN=默认路由网卡 / LAN=第二块有线网卡 / WiFi=无线网卡），可用 `--wan-if/--lan-if/--wifi-if` 覆盖
- [x] LAN 网关 + nftables NAT/防火墙；`table ip router` 默认 drop 最小放行
- [x] dnsmasq DHCP/DNS + `/etc/dnsmasq.d` 静态租约
- [x] 2018 状态/配置面板（LAN/DHCP/WiFi/端口转发/Factory Reset）；写后校验 + 自动回滚
- [x] Wi-Fi AP（默认 5GHz 802.11ac VHT80 ch149，2.4GHz 回退模板）
- [x] 端口转发可视化 + 保留端口保护 + DNAT 规则校验
- [x] 备份/恢复脚本（整机/演练/单路径）；冷启动持久化验证
- [x] OpenWrt 迁移工具（`firewall`/`dhcp` → 端口转发 + 静态 DHCP）
- [x] RPS packet steering（借鉴 OpenWrt `packet_steering`；单流约 +20%）
- [x] v2rayA 2.5.18 集成（TPROXY 与 redirect 模式 nft 均兼容；DNS 分流）
- [x] 文档、截图、Issue/PM 模板与 CI；v1.0.0 交付包

## 后续（欢迎贡献）

- [ ] `--no-wifi` 模式：无无线网卡主机仅用有线 LAN
- [ ] IPv6（WAN DHCPv6/prefix delegation、LAN RA/DHCPv6）支持
- [ ] 多 WAN / 策略路由 / QoS（SQM 类）
- [ ] 面板增加信道/频段切换（2.4G/5G）与 DHCP 静态租约 UI 管理
- [ ] nftables flowtable 软件卸载开关（需按机型/驱动验证）
- [ ] WireGuard 服务端/客户端管理（含二维码导出）
- [ ] 容器化/CI 测试（多网卡模拟、hostapd 虚拟射频）
- [ ] 英文 README / 文档（i18n）

> AI生成
