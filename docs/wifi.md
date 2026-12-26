# Wi-Fi AP 配置

## 1. 工作方式

- `hostapd-lan.service` 运行 `/usr/sbin/hostapd /etc/hostapd/lan.conf`；配置 `bridge=br0`，hostapd 启动 AP 时自动把无线网卡加入网桥，与有线口共享 `10.171.172.0/24`，由同一份 dnsmasq 发地址。
- NetworkManager 不管理无线网卡（`/etc/NetworkManager/conf.d/99-unmanaged-wifi.conf`，安装时按实际网卡名渲染）。
- SSID/密码可在 2018 `/config` 修改（只改 SSID/密码，自动校验/回滚）。

## 2. 默认配置（5GHz 802.11ac VHT80，`/etc/hostapd/lan.conf`，600）

```
interface=<wifi-if>
driver=nl80211
ctrl_interface=/run/hostapd
ctrl_interface_group=0
bridge=br0

ssid=SoftBox-AP
utf8_ssid=1
hw_mode=a
channel=149
country_code=CN
ieee80211n=1
ieee80211ac=1
ht_capab=[HT40+]
vht_oper_chwidth=1
vht_oper_centr_freq_seg0_idx=155
wmm_enabled=1

auth_algs=1
ignore_broadcast_ssid=0
wpa=2
wpa_key_mgmt=WPA-PSK
rsn_pairwise=CCMP
wpa_passphrase=<安装时生成或 --wifi-password>
```

- 149–161 共 80MHz（中心索引 155）。5GHz 非 DFS 高频段干扰少、PHY 速率高（RTL8821CE 1×1 VHT MCS9 最高 390Mbps）。
- **单射频限制**：RTL8821CE 等 1×1 单射频网卡同一时间只能工作在一个频段（2.4G **或** 5G，`iw list` 报 `interface combinations are not supported`），不能同时双频开 AP。
- 穿墙/覆盖弱于 2.4GHz；老设备/IoT 可能只支持 2.4GHz。

## 3. 回退到 2.4GHz（或换 5GHz 信道）

编辑 `/etc/hostapd/lan.conf`：

- **2.4GHz 回退**：`hw_mode=a`→`hw_mode=g`、`channel=149`→`channel=6`，并**删掉** `ieee80211ac=1`、`ht_capab=[HT40+]`、`vht_oper_chwidth=1`、`vht_oper_centr_freq_seg0_idx=155`（保留 `ieee80211n=1`、`country_code=CN`）。
- **换 5GHz 信道**：`149/153/157/161` 配 80MHz 用中心索引 `155`；`36/40/44/48` 的 80MHz 中心索引 `42`；`52–64` 为 DFS（雷达检测，可能避让）；`100–144` 在 CN 规制下 disabled。仅要 20/40MHz 时删掉 `vht_oper_chwidth`/`vht_oper_centr_freq_seg0_idx` 两行，保留 `ieee80211n=1`、`ht_capab=[HT40+]`。

改完重启并确认：

```bash
sudo service hostapd-lan restart
sudo hostapd_cli -i <wifi-if> status | grep -E '^(state|ssid|channel|freq|vht_oper_chwidth)'
iw dev <wifi-if> info | grep -E 'ssid|channel|width'
```

期望（默认 5GHz）：`state=ENABLED`、`freq=5745`、`channel=149`、`vht_oper_chwidth=1`、`width: 80 MHz, center1: 5775 MHz`；2.4GHz 回退：`state=ENABLED`、`channel=6`、`freq=2437`。

## 4. 网卡支持 AP 的确认与常见问题

```bash
sudo iw list | grep -A8 "Supported interface modes"    # 需要包含 AP
sudo iw phy | grep -E "Band [0-9]|VHT|HT20/HT40|disabled|radar"
sudo rfkill list                                        # soft/hard blocked 需为 no
```

- RTL8821CE（`rtw88_8821ce`）实测 2.4GHz HT 与 5GHz VHT80（ch149，80MHz）均 `AP-ENABLED`；单射频。
- 其他支持 AP 的 Linux 无线芯片（mt76/ath9k/ath10k 等）通常可用，但未逐一验证。
- 若 `hostapd-lan` 启动失败：`journalctl -u hostapd-lan -n 50`；常见原因：网卡不支持 AP/驱动不支持 5GHz、信道被禁用（换 36–48 或 149–165）、被 NetworkManager/wpa_supplicant 占用、`rfkill` 阻塞。
- 如果无线网卡被用作 WAN（WAN=WiFi），无法同时做 AP；请让 WAN 使用有线网卡。
