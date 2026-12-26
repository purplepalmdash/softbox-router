# 2018 状态 / 配置面板（luci-lite）

> 端口 `2018`，绑定 `0.0.0.0`（nft 仅放行 WAN 网卡与 br0）。实现：`dashboard/luci-lite/{server.py,index.html,config.html}`，**仅用 Python 3 标准库**，所有数据来自本机 `/proc`、`/sys` 与本地命令，不加载任何外部资源。

![状态面板](screenshots/dashboard-status.jpg)

## 状态页（`/`，免密，2 秒刷新）

- 系统：主机名、型号、架构、系统版本（读 `/etc/os-release`）、内核、运行时间、负载、CPU 总/每核、温度/风扇（虚拟机无传感器时显示 `-`）。
- 内存/交换、根分区与 `/boot` 存储。
- 网络接口（WAN、br0、WiFi、LAN 有线）：状态、IPv4、链路速率、实时/累计流量；conntrack 活动连接数（仅统计 LAN 网段）。
- Wi-Fi：radio 状态、SSID、信道/频率、BSSID、加密方式、关联终端（信号/噪声/速率/流量）。
- 活跃客户端与 DHCP 租约：主机名、IP、MAC（页面展示）、信号、租约剩余、连接数、在线状态。
- v2rayA：面板/core 进程状态、RSS、代理/直连实时速率与累计流量（通过 `v2raya_core api statsquery`，**自动读取 `/etc/v2raya/config.json` 的 api-in 端口**，兼容 2.5.18 每次启动随机分配端口）。

所有接口名（WAN/LAN/WiFi）在安装时由 `install.sh` 按实际探测结果渲染进面板，不写死。

## 配置页（`/config`，HTTP Basic 用户名 `admin`）

见 [config-management.md](config-management.md)。配置页解锁后可见当前 WiFi 密码、管理默认值等敏感信息，请仅在可信 LAN 使用。

## 接口（供脚本/诊断参考）

| 路径 | 方法 | 认证 | 说明 |
| --- | --- | --- | --- |
| `/` `/static/*` | GET | 无 | 状态页 |
| `/api/status` | GET | 无 | 状态 JSON |
| `/config` | GET | Basic(admin) | 配置页 HTML |
| `/api/config` | GET | Basic | 当前 LAN/DHCP/WiFi/端口转发快照 |
| `/api/lan` | POST | Basic | 修改 LAN 地址/掩码（`{"address","netmask","force_clients"}`） |
| `/api/dhcp` | POST | Basic | 修改 DHCP 起止/租期 |
| `/api/wifi` | POST | Basic | 修改 SSID/密码 |
| `/api/portforwards` | POST | Basic | 保存端口转发规则数组 |
| `/api/factory-reset` | POST | Basic | 恢复出厂（需 `{"confirm":"RESET"}`） |

## 截图

![状态面板](screenshots/dashboard-status.jpg)

> 截图来自测试环境（已对 MAC/BSSID 打码）。页面所有数值实时采集，无外部依赖。
