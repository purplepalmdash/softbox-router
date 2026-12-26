#!/bin/bash
# SoftBox RPS packet steering —— 借鉴 OpenWrt /etc/init.d/packet_steering 的做法
#
# 2 vCPU 小主机上的单队列网卡（virtio / USB / PCIe 千兆）默认 RPS=0 时软中断集中在一个 CPU，
# 单流转发吞吐受限。本脚本把网卡收包处理分核（WAN→CPU0，LAN→CPU1）：
#   WAN  rx-0 rps_cpus=1 (CPU0)
#   LAN  rx-0 rps_cpus=2 (CPU1)
# 实测单流转发提升约 20%；具体网卡名在 install.sh 安装时替换为实际探测到的名字。
#
# 手动应用： sudo bash /usr/local/sbin/softbox-packet-steering.sh
# 关闭回退： echo 0 | sudo tee /sys/class/net/enp1s0/queues/rx-0/rps_cpus /sys/class/net/enx00e04c680206/queues/rx-0/rps_cpus
set -u

WAN_IF="enp1s0"
LAN_IF="enx00e04c680206"
WAN_MASK="1"   # CPU0
LAN_MASK="2"   # CPU1

# 等待接口/队列出现（开机或接口重建时）
for _ in $(seq 1 40); do
  if [ -d "/sys/class/net/$WAN_IF/queues" ] && [ -d "/sys/class/net/$LAN_IF/queues" ]; then
    break
  fi
  sleep 0.5
done

nprocs="$(nproc 2>/dev/null || echo 1)"
if [ "${nprocs:-1}" -lt 2 ]; then
  echo "softbox-packet-steering: only ${nprocs} cpu, RPS disabled" >&2
  exit 0
fi

apply_one() {
  local iface="$1" mask="$2" q
  local found=0
  for q in /sys/class/net/"$iface"/queues/rx-*/rps_cpus; do
    [ -e "$q" ] || continue
    if echo "$mask" > "$q" 2>/dev/null; then
      found=1
      echo "softbox-packet-steering: $iface rx rps_cpus=$mask ($q)"
    else
      echo "softbox-packet-steering: failed to set $q" >&2
    fi
  done
  [ "$found" -eq 1 ] || echo "softbox-packet-steering: no rx queue for $iface" >&2
}

apply_one "$WAN_IF" "$WAN_MASK"
apply_one "$LAN_IF" "$LAN_MASK"