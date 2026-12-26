#!/usr/bin/env python3
"""把 OpenWrt 的端口转发（firewall redirect）与静态 DHCP（config host）迁移到 SoftBox 软路由。

两步用法：

  # 1) 在能读到 OpenWrt 配置的地方转换（导出文件见 docs/openwrt-migration.md）
  python3 scripts/openwrt-migrate.py convert \
      --firewall /path/to/openwrt/firewall --dhcp /path/to/openwrt/dhcp \
      --lan-cidr 10.171.172.0/24 --out-dir /tmp/openwrt-import

  # 2) 在 SoftBox 主机上（root）应用：写 dnsmasq 静态租约 + 端口转发 JSON/nft 并重载
  sudo python3 scripts/openwrt-migrate.py apply --in-dir /tmp/openwrt-import

转换产物：
  port-forwards.json   与 2018 面板 /etc/luci-lite/port-forwards.json 同结构
  static-hosts.conf    dnsmasq 片段：dhcp-host=MAC,IP[,NAME]（放 /etc/dnsmasq.d/static-hosts.conf）
  port-forwards.nft    nft table ip port_forward（/etc/nftables.d/port-forwards.nft）
  report.md            迁移报告（含规则映射与告警）

注意：导出文件含真实 MAC/主机名/内网 IP，**不要提交到公开仓库**。
仅依赖 Python 3 标准库。
"""
from __future__ import annotations

import argparse
import hashlib
import ipaddress
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

WAN_IF = "enp1s0"
BRIDGE_IF = "br0"
RESERVED_WAN_PORTS = {22, 53, 67, 68, 2017, 2018, 52345, 52353} | set(range(20170, 20173))
NAME_RE = re.compile(r"[A-Za-z0-9 _.\-]{1,32}")
MAC_RE = re.compile(r"^[0-9a-fA-F]{2}(?::[0-9a-fA-F]{2}){5}$")

# --------------------------------------------------------------------------- #
# UCI 解析
# --------------------------------------------------------------------------- #
def parse_uci(path: Path) -> list[dict]:
    sections: list[dict] = []
    cur = None
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        if s.startswith("config "):
            parts = s.split()
            name = parts[2].strip("'\"") if len(parts) > 2 else ""
            cur = {"type": parts[1], "name": name, "options": {}}
            sections.append(cur)
            continue
        if cur is None:
            continue
        m = re.match(r"(option|list)\s+(\S+)\s+(.*)$", s)
        if not m:
            continue
        kind, key, val = m.groups()
        val = val.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in "'\"":
            val = val[1:-1]
        if kind == "list":
            cur["options"].setdefault(key, []).append(val)
        else:
            cur["options"][key] = val
    return sections


def opt(sec: dict, key: str, default: str = "") -> str:
    v = sec["options"].get(key, default)
    if isinstance(v, list):
        return " ".join(v)
    return str(v)


def optlist(sec: dict, key: str) -> list[str]:
    v = sec["options"].get(key)
    if v is None:
        return []
    return v if isinstance(v, list) else [str(v)]


def sanitize_name(raw: str) -> str:
    name = re.sub(r"[^A-Za-z0-9 _.\-]", "_", raw.strip())[:32].strip() or "rule"
    return name


# --------------------------------------------------------------------------- #
# 转换
# --------------------------------------------------------------------------- #
def convert_redirects(firewall: Path, lan_net: ipaddress.IPv4Network):
    sections = parse_uci(firewall)
    rules: list[dict] = []
    warnings: list[str] = []
    skipped: list[str] = []
    used_names: set[str] = set()
    seen_ports: dict[tuple[str, int], str] = {}
    for idx, sec in enumerate((s for s in sections if s["type"] == "redirect"), 1):
        label = opt(sec, "name") or sec["name"] or ("redirect#%d" % idx)
        if opt(sec, "disabled") == "1":
            skipped.append("%s（disabled=1）" % label)
            continue
        target = opt(sec, "target", "DNAT")
        src = opt(sec, "src", "wan")
        if target != "DNAT":
            skipped.append("%s（target=%s，非 DNAT）" % (label, target))
            continue
        if src != "wan":
            skipped.append("%s（src=%s，非 wan）" % (label, src))
            continue
        if opt(sec, "dest", "lan") != "lan":
            skipped.append("%s（dest 非 lan）" % label)
            continue
        proto_raw = opt(sec, "proto", "tcp udp").lower().split()
        proto_set = set(proto_raw)
        if proto_set & {"all", "tcpudp"} or proto_set == {"tcp", "udp"}:
            proto = "both"
        elif proto_set == {"tcp"}:
            proto = "tcp"
        elif proto_set == {"udp"}:
            proto = "udp"
        else:
            skipped.append("%s（不支持的 proto: %s）" % (label, opt(sec, "proto")))
            continue
        s_dport = opt(sec, "src_dport", "").strip()
        if not s_dport.isdigit():
            skipped.append("%s（src_dport 非单端口: %r）" % (label, s_dport))
            continue
        wan_port = int(s_dport)
        if not (1 <= wan_port <= 65535):
            skipped.append("%s（WAN 端口越界）" % label)
            continue
        if wan_port in RESERVED_WAN_PORTS:
            skipped.append("%s（WAN 端口 %d 被 SoftBox 保留）" % (label, wan_port))
            continue
        dest_ip_raw = opt(sec, "dest_ip", "").strip()
        try:
            dest_ip = ipaddress.IPv4Address(dest_ip_raw)
        except Exception:
            skipped.append("%s（dest_ip 无效: %r）" % (label, dest_ip_raw))
            continue
        if dest_ip not in lan_net or dest_ip in (lan_net.network_address, lan_net.broadcast_address):
            skipped.append("%s（dest_ip %s 不在目标 LAN %s 内）" % (label, dest_ip, lan_net))
            continue
        d_port = opt(sec, "dest_port", "").strip() or s_dport
        if not d_port.isdigit():
            skipped.append("%s（dest_port 非单端口: %r）" % (label, d_port))
            continue
        lan_port = int(d_port)
        if not (1 <= lan_port <= 65535):
            skipped.append("%s（LAN 端口越界）" % label)
            continue
        if proto == "both":
            proto_list = ["tcp", "udp"]
        else:
            proto_list = [proto]
        conflict = None
        for p in proto_list:
            if (p, wan_port) in seen_ports:
                conflict = (p, wan_port, seen_ports[(p, wan_port)])
                break
        if conflict:
            skipped.append("%s（WAN %s/%d 与「%s」冲突）" % (label, conflict[0], conflict[1], conflict[2]))
            continue
        name = sanitize_name(label)
        base = name
        n = 2
        while name in used_names:
            name = ("%s-%d" % (base[:28], n))
            n += 1
        used_names.add(name)
        for p in proto_list:
            seen_ports[(p, wan_port)] = name
        rid = hashlib.sha1(("%s|%s|%d|%s|%d" % (name, proto, wan_port, dest_ip, lan_port)).encode()).hexdigest()[:8]
        rules.append({
            "id": rid, "name": name, "proto": proto,
            "wan_port": wan_port, "lan_ip": str(dest_ip), "lan_port": lan_port,
            "enabled": True,
        })
        if s_dport != d_port:
            pass
    return rules, warnings, skipped


def convert_hosts(dhcp: Path, lan_net: ipaddress.IPv4Network):
    sections = parse_uci(dhcp)
    lines: list[str] = []
    hosts: list[dict] = []
    skipped: list[str] = []
    for idx, sec in enumerate((s for s in sections if s["type"] == "host"), 1):
        ip_raw = opt(sec, "ip", "").strip()
        try:
            ip_obj = ipaddress.IPv4Address(ip_raw)
        except Exception:
            skipped.append("host#%d（ip 无效: %r）" % (idx, ip_raw))
            continue
        if ip_obj not in lan_net or ip_obj in (lan_net.network_address, lan_net.broadcast_address):
            skipped.append("host#%d %s（不在目标 LAN %s）" % (idx, ip_raw, lan_net))
            continue
        macs = [m.strip().lower() for m in optlist(sec, "mac") if m.strip()]
        if not macs:
            skipped.append("host#%d %s（无 MAC）" % (idx, ip_raw))
            continue
        name = opt(sec, "name", "").strip()
        if name and any(c.isspace() for c in name):
            name = name.replace(" ", "-")
        for mac in macs:
            if not MAC_RE.match(mac):
                skipped.append("host#%d %s（MAC 无效: %r）" % (idx, ip_raw, mac))
                continue
            parts = [mac, str(ip_obj)]
            if name:
                parts.append(name)
            lines.append("dhcp-host=" + ",".join(parts))
            hosts.append({"mac": mac, "ip": str(ip_obj), "name": name})
    return lines, hosts, skipped


def render_pf_nft(rules: list[dict], wan_if: str = WAN_IF) -> str:
    out = [
        "#!/usr/sbin/nft -f",
        "# 端口转发规则（由 2018 状态面板 / OpenWrt 迁移脚本维护，请勿手工编辑）",
        "table ip port_forward",
        "delete table ip port_forward",
        "table ip port_forward {",
        "    chain prerouting {",
        "        type nat hook prerouting priority dstnat; policy accept;",
    ]
    for r in rules:
        if not r.get("enabled"):
            continue
        name = re.sub(r"[^A-Za-z0-9 _.-]", "", str(r.get("name", "rule")))[:32] or "rule"
        protos = ["tcp", "udp"] if r["proto"] == "both" else [r["proto"]]
        for proto in protos:
            out.append(
                '        iifname "%s" %s dport %d dnat ip to %s:%d comment "%s"'
                % (wan_if, proto, int(r["wan_port"]), r["lan_ip"], int(r["lan_port"]), name)
            )
    out += ["    }", "}", ""]
    return "\n".join(out)


def static_hosts_text(lines: list[str]) -> str:
    return (
        "# 由 scripts/openwrt-migrate.py 从 OpenWrt /etc/config/dhcp 的 config host 生成\n"
        "# 含 MAC 地址与主机名：仅保存在本机（0644/root），不要提交到公开仓库\n"
        "# 由 /etc/dnsmasq-lan.conf 的 conf-dir=/etc/dnsmasq.d,*.conf 加载\n"
        + "\n".join(lines) + "\n"
    )


def report_text(fw: Path, dhcp: Path, lan_net: ipaddress.IPv4Network, rules: list[dict],
                hosts: list[dict], skipped_red: list[str], skipped_host: list[str]) -> str:
    ts = time.strftime("%Y-%m-%d %H:%M:%S %Z")
    protos = {"both": "tcp+udp", "tcp": "tcp", "udp": "udp"}
    lines = [
        "# OpenWrt 迁移报告",
        "",
        "- 生成时间：%s" % ts,
        "- firewall 来源：%s" % fw,
        "- dhcp 来源：%s" % dhcp,
        "- 目标 LAN 子网：%s" % lan_net,
        "- 端口转发：%d 条；静态 DHCP：%d 条" % (len(rules), len(hosts)),
        "",
        "## 端口转发映射",
        "",
        "| # | 规则名 | 协议 | WAN 端口 | LAN 目标 |",
        "| --- | --- | --- | --- | --- |",
    ]
    for i, r in enumerate(rules, 1):
        lines.append("| %d | %s | %s | %d | %s:%d |" % (i, r["name"], protos[r["proto"]], r["wan_port"], r["lan_ip"], r["lan_port"]))
    if not rules:
        lines.append("| - | - | - | - | - |")
    lines += ["", "## 静态 DHCP 映射", "", "| MAC | IP | 主机名 |", "| --- | --- | --- |"]
    for h in hosts:
        lines.append("| %s | %s | %s |" % (h["mac"], h["ip"], h["name"] or "（无）"))
    if not hosts:
        lines.append("| - | - | - |")
    lines += ["", "## 跳过/告警", ""]
    for s in skipped_red:
        lines.append("- [端口转发跳过] " + s)
    for s in skipped_host:
        lines.append("- [静态 DHCP 跳过] " + s)
    note = ["OpenWrt redirect 未显式写 proto 时按 `tcp udp`（SoftBox 的 `both`）处理",
            "OpenWrt 的 `dest_port` 缺省时按 `src_dport` 处理"]
    if any(not h["name"] for h in hosts):
        note.append("有 Static DHCP 条目在 OpenWrt 中未命名（生成的 dnsmasq 仅含 MAC/IP）")
    lines.append("- [说明] " + "；".join(note) + "。")
    lines.append("")
    return "\n".join(lines)


def cmd_convert(args) -> int:
    fw = Path(args.firewall)
    dhcp = Path(args.dhcp)
    for p in (fw, dhcp):
        if not p.is_file():
            print("找不到文件: %s" % p, file=sys.stderr)
            return 2
    lan_net = ipaddress.IPv4Network(args.lan_cidr, strict=False)
    rules, _warn, skipped_red = convert_redirects(fw, lan_net)
    lines, hosts, skipped_host = convert_hosts(dhcp, lan_net)
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "port-forwards.json").write_text(json.dumps(rules, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "port-forwards.nft").write_text(render_pf_nft(rules, args.wan_if), encoding="utf-8")
    (out / "static-hosts.conf").write_text(static_hosts_text(lines), encoding="utf-8")
    (out / "report.md").write_text(report_text(fw, dhcp, lan_net, rules, hosts, skipped_red, skipped_host), encoding="utf-8")
    print("转换完成：%s" % out)
    print("  端口转发 %d 条（跳过 %d），静态 DHCP %d 条（跳过 %d）" % (len(rules), len(skipped_red), len(hosts), len(skipped_host)))
    for s in skipped_red + skipped_host:
        print("  [跳过] " + s)
    return 0


# --------------------------------------------------------------------------- #
# 应用（在 SoftBox 主机上，root）
# --------------------------------------------------------------------------- #
def run(cmd: list[str], check: bool = False) -> subprocess.CompletedProcess:
    r = subprocess.run(cmd, capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError("%s -> %s" % (" ".join(cmd), (r.stderr or r.stdout).strip()[:300]))
    return r


def current_br0_net() -> ipaddress.IPv4Network:
    out = run(["ip", "-j", "-4", "addr", "show", "dev", BRIDGE_IF]).stdout
    for link in json.loads(out or "[]"):
        for a in link.get("addr_info", []):
            if a.get("family") == "inet":
                return ipaddress.IPv4Network("%s/%s" % (a["local"], a["prefixlen"]), strict=False)
    raise RuntimeError("无法读取 %s 的 IPv4 地址" % BRIDGE_IF)


def validate_rules(rules: list[dict], lan_net: ipaddress.IPv4Network | None) -> list[str]:
    errors = []
    seen = {}
    for i, r in enumerate(rules):
        name = str(r.get("name", ""))[:32]
        if not NAME_RE.fullmatch(name):
            errors.append("规则名不合法: %r" % name)
        proto = r.get("proto")
        if proto not in ("tcp", "udp", "both"):
            errors.append("%s: proto 不合法 %r" % (name, proto))
            continue
        try:
            wp, lp = int(r["wan_port"]), int(r["lan_port"])
            ip = ipaddress.IPv4Address(r["lan_ip"])
        except Exception as e:
            errors.append("%s: 字段无效 %r" % (name, e))
            continue
        if not (1 <= wp <= 65535 and 1 <= lp <= 65535):
            errors.append("%s: 端口越界" % name)
        if wp in RESERVED_WAN_PORTS:
            errors.append("%s: WAN 端口 %d 被 SoftBox 保留" % (name, wp))
        if lan_net is not None and (ip not in lan_net or ip in (lan_net.network_address, lan_net.broadcast_address)):
            errors.append("%s: 目标 %s 不在当前 LAN %s" % (name, ip, lan_net))
        for p in (["tcp", "udp"] if proto == "both" else [proto]):
            if (p, wp) in seen:
                errors.append("%s: WAN %s/%d 与 %s 冲突" % (name, p, wp, seen[(p, wp)]))
            seen[(p, wp)] = name
    return errors


def add_dnsmasq_confdir(conf_path: Path):
    text = conf_path.read_text(encoding="utf-8")
    if re.search(r"^\s*conf-dir=/etc/dnsmasq\.d\b", text, re.M):
        return False
    if not text.endswith("\n"):
        text += "\n"
    text += "\n# 额外 dhcp-host 等配置片段（OpenWrt 迁移的静态租约写入 /etc/dnsmasq.d/）\nconf-dir=/etc/dnsmasq.d,*.conf\n"
    conf_path.write_text(text, encoding="utf-8")
    return True


def restart_service(name: str):
    if shutil.which("systemctl"):
        r = run(["systemctl", "restart", name])
        if r.returncode == 0:
            return
    run(["service", name, "restart"])


def cmd_apply(args) -> int:
    if os.geteuid() != 0 and not args.dry_run:
        print("apply 需要 root（sudo）", file=sys.stderr)
        return 2
    src = Path(args.in_dir)
    for f in ("port-forwards.json", "port-forwards.nft", "static-hosts.conf"):
        if not (src / f).is_file():
            print("缺少转换产物: %s" % (src / f), file=sys.stderr)
            return 2
    rules = json.loads((src / "port-forwards.json").read_text(encoding="utf-8"))
    nft_text = (src / "port-forwards.nft").read_text(encoding="utf-8")
    static_text = (src / "static-hosts.conf").read_text(encoding="utf-8")

    lan_net = None
    if not args.skip_lan_check:
        lan_net = current_br0_net()
    errors = validate_rules(rules, lan_net)
    if errors:
        print("校验失败（%d 项）：" % len(errors), file=sys.stderr)
        for e in errors[:30]:
            print("  - " + e, file=sys.stderr)
        print("\n若当前 LAN 尚未切到目标网段，请先切换（见 docs/openwrt-migration.md），或用 --skip-lan-check 跳过网段校验。", file=sys.stderr)
        return 1
    if args.dry_run:
        print("干跑通过：%d 条端口转发、静态租约 %d 条（当前 LAN: %s）" % (
            len(rules), len([l for l in static_text.splitlines() if l.startswith("dhcp-host=")]), lan_net))
        return 0

    # 1) dnsmasq 静态租约
    static_dir = Path(args.dnsmasq_dir)
    static_dir.mkdir(parents=True, exist_ok=True)
    (static_dir / "static-hosts.conf").write_text(static_text, encoding="utf-8")
    os.chmod(static_dir / "static-hosts.conf", 0o644)
    dnsmasq_conf = Path(args.dnsmasq_conf)
    added = add_dnsmasq_confdir(dnsmasq_conf)
    if added:
        print("已在 %s 追加 conf-dir=/etc/dnsmasq.d,*.conf" % dnsmasq_conf)

    # 2) 端口转发 nft + JSON
    pf_nft = Path(args.pf_nft)
    pf_nft.parent.mkdir(parents=True, exist_ok=True)
    tmp = pf_nft.with_name(pf_nft.name + ".migrate-tmp")
    tmp.write_text(nft_text, encoding="utf-8")
    chk = run(["nft", "-c", "-f", str(tmp)])
    if chk.returncode != 0:
        tmp.unlink(missing_ok=True)
        print("nft 校验失败: " + (chk.stderr or chk.stdout).strip()[:300], file=sys.stderr)
        return 1
    os.replace(tmp, pf_nft)
    os.chmod(pf_nft, 0o644)
    r = run(["nft", "-f", str(pf_nft)])
    if r.returncode != 0:
        print("nft 加载失败: " + (r.stderr or r.stdout).strip()[:300], file=sys.stderr)
        return 1
    pf_json = Path(args.pf_json)
    pf_json.parent.mkdir(parents=True, exist_ok=True)
    pf_json.write_text(json.dumps(rules, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.chmod(pf_json, 0o644)

    # 3) 重载 dnsmasq-lan
    restart_service("dnsmasq-lan")
    print("已应用：端口转发 %d 条（nft 已加载）；静态租约 %d 条（%s，dnsmasq-lan 已重启）" % (
        len(rules), len([l for l in static_text.splitlines() if l.startswith("dhcp-host=")]), static_dir / "static-hosts.conf"))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="OpenWrt 端口转发 + 静态 DHCP 迁移到 SoftBox 软路由")
    sub = ap.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("convert", help="从 OpenWrt firewall/dhcp 配置转换")
    c.add_argument("--firewall", required=True)
    c.add_argument("--dhcp", required=True)
    c.add_argument("--lan-cidr", default="10.171.172.0/24", help="目标 LAN 网段（默认 10.171.172.0/24）")
    c.add_argument("--wan-if", default=WAN_IF, help="SoftBox WAN 网卡名（默认 enp1s0）")
    c.add_argument("--out-dir", required=True)
    c.set_defaults(func=cmd_convert)

    a = sub.add_parser("apply", help="在 SoftBox 主机上应用转换产物")
    a.add_argument("--in-dir", required=True)
    a.add_argument("--dnsmasq-dir", default="/etc/dnsmasq.d")
    a.add_argument("--dnsmasq-conf", default="/etc/dnsmasq-lan.conf")
    a.add_argument("--pf-json", default="/etc/luci-lite/port-forwards.json")
    a.add_argument("--pf-nft", default="/etc/nftables.d/port-forwards.nft")
    a.add_argument("--skip-lan-check", action="store_true", help="不校验规则目标是否在当前 LAN 网段（不推荐）")
    a.add_argument("--dry-run", action="store_true")
    a.set_defaults(func=cmd_apply)

    args = ap.parse_args()
    try:
        return args.func(args)
    except Exception as e:
        print("错误: %s" % e, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())