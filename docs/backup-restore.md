# 备份与恢复

脚本：`scripts/backup-config.sh`（安装到 `/usr/local/sbin/router-backup-config.sh`）与 `scripts/restore-config.sh`（`/usr/local/sbin/router-restore-config.sh`）。

## 1. 备份

```bash
sudo bash /usr/local/sbin/router-backup-config.sh
# 产物：/root/router-backups/router-config-<YYYYMMDD-HHMMSS>.tar.gz (+ .sha256, .list)
```

- `umask 077`、产物 600；**包含** `/etc/v2raya`（订阅/节点）、`/etc/luci-lite`（管理密码、WiFi 默认值）、`/etc/hostapd/lan.conf`（WiFi 密码）等，**严禁提交到 Git/公开分享**。
- 打包清单：`/etc/nftables.conf`、`/etc/nftables.d`、`/etc/sysctl.d/99-softbox-router.conf`、`/etc/dnsmasq-lan.conf`、`/etc/dnsmasq.d`、`/etc/hostapd/lan.conf`、systemd 单元（dnsmasq-lan/hostapd-lan/luci-lite/softbox-packet-steering/softbox-lan-port 及对应 wants 链接、v2raya drop-in）、NetworkManager `lan-bridge`/`lan-port-lan` + `conf.d/99-unmanaged-wifi.conf`、`/etc/v2raya`、`/etc/luci-lite`。
- 只打包存在的文件/目录（缺失自动跳过）。

## 2. 恢复

```bash
# 整机恢复并重载服务（生产）
sudo bash /usr/local/sbin/router-restore-config.sh <backup.tar.gz> --apply

# 演练：只恢复到临时目录，不动线上（推荐每次发版前做）
sudo bash /usr/local/sbin/router-restore-config.sh <backup.tar.gz> --root /tmp/restore-drill

# 只恢复单个路径（可重复）
sudo bash /usr/local/sbin/router-restore-config.sh <backup.tar.gz> --only etc/dnsmasq-lan.conf

# 恢复前自动校验 .sha256（若存在）
```

`--apply` 仅对 `/` 生效：`sysctl -p`（如存在）、`nft -c -f && nft -f /etc/nftables.conf`、重启 `NetworkManager dnsmasq-lan hostapd-lan v2raya luci-lite`。

## 3. 建议流程

1. **每次大改前**（改 LAN 网段、端口转发、WiFi、升级前）先 `sudo bash /usr/local/sbin/router-backup-config.sh`。
2. 重大变更前可同时在宿主机/虚拟化平台做一次快照。
3. 演练：`--root` 恢复到临时目录后 `diff` 关键文件一致即可。
4. 恢复前先看 `.sha256` 校验是否通过。

## 4. 本机实测参考（项目维护者环境）

- 备份：29–32 entries 的 tar.gz；`--root /tmp/restore-drill` 恢复同条目数；`/etc/luci-lite`、`/etc/dnsmasq-lan.conf`、`/etc/hostapd/lan.conf`、`/etc/nftables.conf`、`/etc/sysctl.d/99-softbox-router.conf` 与线上逐字节一致。
- 恢复后检查：`ls -l /usr/local/sbin/router-*`、`/root/router-backups/` 权限（600/700）。
