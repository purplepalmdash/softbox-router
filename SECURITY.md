# 安全策略（Security Policy）

## 支持的版本

| 版本 | 支持状态 |
| --- | --- |
| 1.0.x | 接收安全报告与修复 |

## 报告安全问题

请**不要**通过公开 Issue 披露漏洞细节、利用代码、真实密码、订阅链接或节点凭据。

- 优先使用 GitHub 仓库的 **Security → Report a vulnerability**（私密漏洞报告，需要仓库开启 Private vulnerability reporting）。
- 若无法使用，请通过 GitHub 个人主页公开的联系方式私下联系维护者，并注明 “softbox-router security”。

报告请尽量包含：受影响版本/commit、配置片段（脱敏）、影响范围、复现步骤或 PoC、修复建议（如有）。

## 范围与已知安全边界

- 本项目定位为**家庭/可信 LAN** 软路由：2018 配置面板使用 HTTP Basic（明文 HTTP）；不要把 2018/2017 面板直接暴露到公网。
- 默认防火墙 `table ip router input/forward` 为 drop，仅放行 WAN 网卡与 br0 的 SSH/2017/2018，以及 br0 的 DHCP/DNS/透明代理相关端口；修改规则前请先 `nft -c` 校验。
- v2rayA 面板监听从 `0.0.0.0:2017` 启动，仅由 nftables 限制为 WAN/br0 可达；若 WAN 侧不可信，可改为只监听 LAN IP。
- 仓库不包含任何真实密码/订阅/节点；安装生成的密码保存在主机 `/root/router-install-info.txt`、`/etc/luci-lite/`、`/etc/hostapd/lan.conf`（权限 600），请勿提交到 Git 或公开分享。
- SSH 加固（禁用密码登录、仅密钥）由使用者自行负责，安装器不会修改 sshd 配置。

## 安全版本检查

```bash
# 检查是否有意外暴露的配置/凭据入库（在仓库根目录）
git grep -nE '(ADMIN_PASSWORD|WIFI_PASSWORD)=["'"'"']?[A-Za-z0-9_-]{9,}'
```
