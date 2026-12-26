# SoftBox Router v1.0.1

在 v1.0.0 基础上补全开源项目规范与社区文档的维护版本；功能、安装流程与交付包内容向后兼容。

## 交付物

| 文件 | 说明 |
| --- | --- |
| `softbox-router-v1.0.1.tar.gz` | 离线交付包：`install.sh` + `configs/` + `dashboard/` + `scripts/` + `docs/` + `CONTRIBUTING.md` / `SECURITY.md` / `CODE_OF_CONDUCT.md` + README/ROADMAP/CHANGELOG/RELEASE_NOTES/LICENSE |
| `softbox-router-v1.0.1.tar.gz.sha256` | 校验文件 |

## 本次更新

- 新增 [CONTRIBUTING.md](https://github.com/purplepalmdash/softbox-router/blob/main/CONTRIBUTING.md)、[SECURITY.md](https://github.com/purplepalmdash/softbox-router/blob/main/SECURITY.md)、[CODE_OF_CONDUCT.md](https://github.com/purplepalmdash/softbox-router/blob/main/CODE_OF_CONDUCT.md)。
- README 增加 CI / Release / License 徽章；交付包包含上述社区文档。
- Issue 同步支持 `state: open|closed`：已完成任务在 `issues/*.md` 标记 `state: closed` 后自动关闭 GitHub Issue。
- `issues/0001`–`0010`（v1.0.0 开发任务）全部标记完成并关闭。

## 亮点

- **一键安装**：`sudo bash install.sh`；网卡名自动探测（`bash install.sh --detect-only` 预览），也支持 `--wan-if/--lan-if/--wifi-if`。
- **硬件方案灵活**：双有线网口直连；单板载网口 + USB 千兆网卡；虚拟机场景可把第二块有线网卡 **PCI 透传** 给 VM（实测 1GbE 满速）。
- **2018 面板**：状态页 + `/config`（LAN / DHCP / WiFi / 端口转发 / Factory Reset），改配置自动校验并回滚。
- **Wi-Fi AP**：默认 5GHz 802.11ac VHT80（RTL8821CE 实测可用），2.4GHz 回退模板。
- **端口转发/静态 DHCP**：可视化维护；支持从旧 OpenWrt 批量导入（`scripts/openwrt-migrate.py`）。
- **透明代理（可选）**：v2rayA 2.5.18，TPROXY 或 redirect 模式均兼容；DNS 防污染。
- **运维友好**：备份/恢复、Factory Reset、RPS 分核、桥端口开机自挂、服务精简。

## 快速开始

```bash
tar -xzf softbox-router-v1.0.1.tar.gz && cd softbox-router
bash install.sh --detect-only
sudo bash install.sh              # 保留桌面加 --keep-desktop
```

安装后查看 `/root/router-install-info.txt`（600）。完整指南见 `docs/install.md`；参与贡献见 `CONTRIBUTING.md`。

## 校验

```bash
sha256sum -c softbox-router-v1.0.1.tar.gz.sha256
```

## 已知限制

- 需要 WAN + LAN 有线 + 支持 AP 模式的无线网卡三块网卡；暂不支持无 WiFi 主机与 IPv6 下发。
- 透明代理需要用户自行在 v2rayA 面板注册/导入订阅/选择节点；DNS 默认境外上游 `tcp://8.8.8.8` 的出口必须设为 `proxy`。

## 致谢

设计参考 [purplepalmdash/lichee-pi4a-router](https://github.com/purplepalmdash/lichee-pi4a-router)。MIT License。

> AI生成
