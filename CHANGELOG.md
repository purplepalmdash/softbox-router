# Changelog

本项目遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/) 风格。

## [1.0.1] - 2026-12-26

开源项目规范与社区文档补全。

### Added

- `CONTRIBUTING.md`：问题报告、本地开发/自检、PR 与发布流程。
- `SECURITY.md`：支持的版本、私密漏洞报告渠道与已知安全边界。
- `CODE_OF_CONDUCT.md`：社区行为准则。
- README 增加 CI / Release / License 徽章与「参与贡献与安全」入口；详细路线图与后续可认领任务。
- `github_sync.py` 支持 `issues/*.md` 的 `state: open|closed`：`state: closed` 会自动关闭 GitHub 上同标题的打开 Issue（`state_reason=completed`），不会自动重开。
- `build-release.sh` 交付包纳入 `CONTRIBUTING.md`、`SECURITY.md`、`CODE_OF_CONDUCT.md`。

### Changed

- `issues/0001`–`issues/0010` 标记为 `state: closed`（v1.0.0 交付任务均已完成）；由 `release-and-sync` workflow 自动同步关闭。
- `install.sh` / `build-release.sh` 版本号升至 `1.0.1`；更新 `docs/project-management.md`、`docs/publishing.md`、`ROADMAP.md`。

## [1.0.0] - 2026-12-26

首个公开版本（SoftBox Router）：把 Ubuntu 22.04 Desktop x86_64 小主机变成可配置软路由。

### Added

- **一键安装** `install.sh`：自动探测 WAN/LAN/WiFi 网卡（`--detect-only` 可预览）；`--wan-if/--lan-if/--wifi-if` 显式覆盖；依赖安装（nftables/dnsmasq-base/hostapd/iw/ethtool/NetworkManager/v2rayA）；按实际网卡名渲染 nftables、hostapd unit、NM unmanaged、2018 面板、RPS 脚本。
- **LAN + NAT**：`br0`（默认 `10.171.172.1/24`）+ `table ip router`（input/forward 默认 drop、`br0→WAN`、`masquerade`）；`table ip port_forward`（端口转发 DNAT，面板维护）。
- **DHCP/DNS**：`dnsmasq-lan`（只绑 br0；`.100–.250/12h`；上游 223.5.5.5/180.76.76.76；`conf-dir=/etc/dnsmasq.d,*.conf` 加载静态租约）。
- **Wi-Fi AP**：`hostapd-lan`（默认 5GHz 802.11ac VHT80 ch149，SSID `SoftBox-AP`，WPA2-PSK，`bridge=br0`；2.4GHz 回退模板文档化）。
- **2018 面板**：状态页（系统/内存/存储/接口流量/conntrack/客户端/无线/v2rayA 统计），配置页 `/config`（LAN/DHCP/WiFi/端口转发/Factory Reset，校验+回滚）；HTTP Basic（admin）。
- **透明代理**：v2rayA 2.5.18（面板 `:2017`，drop-in 0.0.0.0:2017，nft 仅放行 WAN/br0）；TPROXY 与 redirect 两种模式的 nft 配合（`mark 0x40`、`tcp 52345`、`52353`）。
- **迁移工具** `scripts/openwrt-migrate.py`：OpenWrt `firewall` redirect → 面板 `port-forwards.json` + nft `port_forward`；`dhcp` host → dnsmasq `dhcp-host`。
- **备份/恢复**：`backup-config.sh` / `restore-config.sh`（整机恢复、`--root` 演练、`--only` 单路径、`--apply` 重载）。
- **性能**：`softbox-packet-steering`（RPS：WAN→CPU0 / LAN→CPU1；单流转发约 +20%）；`softbox-lan-port`（开机确保 LAN 桥端口挂入 br0，即使无载波）。
- **服务精简**（默认无桌面；`--keep-desktop` 保留）；文档体系、Issue/PM 数据、CI（shell/python 语法、任务校验、敏感信息扫描）。

### Verified

- 环境：Ubuntu 22.04.5 x86_64（KVM/N100，2 vCPU / 8GB）；WAN virtio；LAN PCI 透传 RTL8111/8168（`r8169`）；WiFi RTL8821CE（`rtw88_8821ce`）。
- 实测：LAN 经 SoftBox 转发 600MiB/5.60s ≈ 107 MiB/s（≈1GbE）；5GHz VHT80 ch149 AP `ENABLED` 且真实客户端关联；30 条端口转发（nft 60）/ 7 条静态租约冷启动恢复；v2rayA TPROXY 下 google 204（0.39–0.93s）、youtube 200、DNS answers 8；`2018`/`2017` 面板 200。
- 历史踩坑（均已形成文档）：v2rayA redirect 模式 `br0 tcp/52345` 未放行导致 LAN TCP 超时；v2rayA DNS 默认上游 `tcp://8.8.8.8` 出口必须为 `proxy`；VM guest 重启后可能需宿主 `virsh start`。

### Known limitations

- 需要三块网卡（WAN/LAN 有线/LAN 无线 AP）；无线网卡需支持 AP 模式；暂不支持无 WiFi 主机与 IPv6 下发。
- 其余硬件/驱动组合未逐一验证。

> AI生成
