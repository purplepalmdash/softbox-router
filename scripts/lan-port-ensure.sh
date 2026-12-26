#!/bin/bash
# SoftBox Router: 确保 LAN 网桥端口连接 "lan-port-lan" 在开机后已激活并加入 br0
#
# 背景：LAN 有线口在开机时可能处于 NO-CARRIER（网线未插/交换机未上电）——NetworkManager
# 此时把设备标为 unavailable，不会自动激活桥端口，导致开机后桥里没有有线口。
# 本 unit 在开机后显式执行 `nmcli connection up lan-port-lan`（无载波也能把有线口挂进 br0）。
# 回滚/停用：sudo systemctl disable --now softbox-lan-port.service
set -u
CONN="lan-port-lan"
# 等 NetworkManager 与 lan-bridge 就绪，最多约 60s
for _ in $(seq 1 30); do
  if nmcli -t -f NAME,DEVICE connection show --active 2>/dev/null | grep -q "^${CONN}:"; then
    exit 0
  fi
  nmcli connection up "$CONN" >/dev/null 2>&1 && exit 0
  sleep 2
done
echo "softbox-lan-port: could not activate $CONN within 60s" >&2
exit 0