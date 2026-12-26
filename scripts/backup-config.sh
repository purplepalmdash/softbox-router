#!/bin/bash
# 备份 SoftBox Router 配置
# 用法：sudo bash backup-config.sh
# 产物：/root/router-backups/router-config-<时间戳>.tar.gz（含凭据，仅 root 可读，禁止入库）
set -euo pipefail
umask 077

BACKUP_DIR="${BACKUP_DIR:-/root/router-backups}"
TS="$(date +%Y%m%d-%H%M%S)"
OUT="$BACKUP_DIR/router-config-${TS}.tar.gz"

if [ "$(id -u)" -ne 0 ]; then
  echo "需要 root 运行（sudo bash $0）" >&2
  exit 1
fi

CANDIDATES=(
  etc/nftables.conf
  etc/sysctl.d/99-softbox-router.conf
  etc/dnsmasq-lan.conf
  etc/hostapd/lan.conf
  etc/systemd/system/dnsmasq-lan.service
  etc/systemd/system/hostapd-lan.service
  etc/systemd/system/luci-lite.service
  etc/systemd/system/softbox-packet-steering.service
  etc/systemd/system/multi-user.target.wants/softbox-packet-steering.service
  etc/systemd/system/softbox-lan-port.service
  etc/systemd/system/multi-user.target.wants/softbox-lan-port.service
  etc/systemd/system/v2raya.service.d/override.conf
  etc/systemd/system/multi-user.target.wants/dnsmasq-lan.service
  etc/systemd/system/multi-user.target.wants/hostapd-lan.service
  etc/systemd/system/multi-user.target.wants/luci-lite.service
  etc/systemd/system/multi-user.target.wants/v2raya.service
  etc/systemd/system/sysinit.target.wants/nftables.service
  etc/NetworkManager/system-connections/lan-bridge.nmconnection
  etc/NetworkManager/system-connections/lan-port-lan.nmconnection
  etc/NetworkManager/conf.d/99-unmanaged-wifi.conf
  etc/v2raya
  etc/luci-lite
  etc/nftables.d
  etc/dnsmasq.d
)

FILES=()
for f in "${CANDIDATES[@]}"; do
  if [ -e "/$f" ] || [ -L "/$f" ]; then FILES+=("$f"); fi
done

mkdir -p "$BACKUP_DIR"
cd /
tar -czf "$OUT" "${FILES[@]}"
sha256sum "$OUT" > "$OUT.sha256"
tar -tzf "$OUT" > "$OUT.list"

echo "backup: $OUT"
echo "sha256: $(cut -d' ' -f1 "$OUT.sha256")"
echo "files:  $(wc -l < "$OUT.list")"
