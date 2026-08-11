#!/usr/bin/env python3
"""
=============================================================================
 setup_check.py
 Pre-flight Validation Script — Run this BEFORE any attack simulation.
=============================================================================
 Checks:
   1. Python version
   2. Scapy installation
   3. Npcap / libpcap availability
   4. Network interface listing
   5. TCP connectivity to the RPi server on port 9000
   6. Attack label IPC file path exists and is writable
   7. config/config.json is present and parseable

 Run from the attacks/ directory:
   python setup_check.py
=============================================================================
"""
import json
import socket
import struct
import sys
import os
from pathlib import Path

# ── Colour helpers ──────────────────────────────────────────────────────────
def _green(s):  return f"\033[92m{s}\033[0m"
def _red(s):    return f"\033[91m{s}\033[0m"
def _yellow(s): return f"\033[93m{s}\033[0m"
def _bold(s):   return f"\033[1m{s}\033[0m"

PASS  = _green("  ✓ PASS")
FAIL  = _red("  ✗ FAIL")
WARN  = _yellow("  ⚠ WARN")

results = []

def check(label: str, status: bool, detail: str = "", warn_only: bool = False):
    icon = (PASS if status else (WARN if warn_only else FAIL))
    line = f"{icon}  {label}"
    if detail:
        line += f"\n       → {detail}"
    print(line)
    results.append((label, status, warn_only))


# ── 1. Python version ────────────────────────────────────────────────────────
print(_bold("\n=== Pre-flight System Check ===\n"))
print(_bold("[ 1 ] Python Environment"))

py_ok = sys.version_info >= (3, 8)
check("Python ≥ 3.8", py_ok, f"Detected: {sys.version.split()[0]}")


# ── 2. Scapy ────────────────────────────────────────────────────────────────
print(_bold("\n[ 2 ] Scapy"))
try:
    import scapy
    from scapy.all import get_if_list, conf
    scapy_ok = True
    check("Scapy installed", True, f"Version: {scapy.__version__}")
except ImportError:
    scapy_ok = False
    check("Scapy installed", False,
          "Run:  pip install scapy\n"
          "       Also install Npcap (Windows): https://npcap.com/#download")


# ── 3. Npcap / libpcap ──────────────────────────────────────────────────────
print(_bold("\n[ 3 ] Packet Capture Driver"))
if scapy_ok:
    try:
        from scapy.all import sniff
        # Attempt a zero-packet sniff (0-second timeout) to test if capture driver works
        sniff(count=0, timeout=0, store=False)
        check("Capture driver (Npcap/libpcap)", True,
              "Packet capture is available")
    except Exception as e:
        check("Capture driver (Npcap/libpcap)", False,
              f"Error: {e}\n"
              "       Windows: download Npcap from https://npcap.com/#download\n"
              "       (Install with 'WinPcap API-compatible mode' checked)")
else:
    check("Capture driver (Npcap/libpcap)", False,
          "Skipped — Scapy not installed", warn_only=True)


# ── 4. Network interfaces ─────────────────────────────────────────────────
print(_bold("\n[ 4 ] Network Interfaces"))
if scapy_ok:
    ifaces = get_if_list()
    if ifaces:
        check(f"Interfaces detected ({len(ifaces)} found)", True,
              "\n       ".join(["Available interfaces:"] + [f"  • {i}" for i in ifaces]))
    else:
        check("Interfaces detected", False, "No interfaces found — check Npcap installation")

    # Load config and check configured interface
    config_path = Path("config/config.json")
    if config_path.exists():
        with open(config_path) as f:
            cfg = json.load(f)
        iface = cfg.get("network_interface", "eth0")
        iface_ok = iface in ifaces
        check(
            f"Configured interface '{iface}' available",
            iface_ok,
            "✓ Found in Scapy list" if iface_ok else
            f"Not found — auto-detection will run.\n"
            f"       To fix: set 'network_interface' in config/config.json to one of:\n"
            + "\n       ".join([f"  • {i}" for i in ifaces]),
            warn_only=not iface_ok,
        )
else:
    check("Network interfaces", False, "Skipped — Scapy not installed", warn_only=True)


# ── 5. TCP connectivity to RPi server ─────────────────────────────────────
print(_bold("\n[ 5 ] RPi Server Connectivity"))
config_path = Path("config/config.json")
if config_path.exists():
    with open(config_path) as f:
        cfg = json.load(f)
    server_ip   = cfg.get("server_ip",   "127.0.0.1")
    server_port = cfg.get("server_port", 9000)

    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(3.0)
        result = s.connect_ex((server_ip, server_port))
        s.close()
        tcp_ok = (result == 0)
        check(
            f"TCP {server_ip}:{server_port} reachable",
            tcp_ok,
            "Server is listening ✓" if tcp_ok else
            f"Cannot connect (error {result}).\n"
            f"       Make sure rpi/src/main.py is running FIRST:\n"
            f"       cd rpi/src && python main.py",
        )
    except Exception as e:
        check(f"TCP {server_ip}:{server_port} reachable", False, str(e))
else:
    check("RPi server connectivity", False, "config/config.json not found", warn_only=True)


# ── 6. Attack label IPC file ───────────────────────────────────────────────
print(_bold("\n[ 6 ] Attack Label IPC File"))
if config_path.exists():
    label_path = Path(cfg.get("label_file_path", "../src/EdgeNode/state/attack_label.txt"))
    label_dir  = label_path.parent

    dir_ok = label_dir.exists()
    if not dir_ok:
        try:
            label_dir.mkdir(parents=True, exist_ok=True)
            dir_ok = True
        except Exception as e:
            pass

    check(f"Label file directory exists: {label_dir}", dir_ok,
          "Created automatically ✓" if dir_ok else "Cannot create — check permissions")

    if dir_ok:
        # Try to write the default "Normal" label
        try:
            label_path.write_text("Normal", encoding="utf-8")
            check(f"Label file writable: {label_path}", True,
                  "Written 'Normal' baseline ✓")
        except Exception as e:
            check(f"Label file writable: {label_path}", False, str(e))
else:
    check("Label IPC file", False, "config/config.json not found", warn_only=True)


# ── 7. Config file ────────────────────────────────────────────────────────
print(_bold("\n[ 7 ] Configuration File"))
if config_path.exists():
    try:
        with open(config_path) as f:
            cfg = json.load(f)
        required_keys = ["network_interface", "server_ip", "server_port",
                         "label_file_path", "bpf_filter", "attack",
                         "replay", "flood", "injection", "fuzzing", "slowdrain"]
        missing = [k for k in required_keys if k not in cfg]
        if not missing:
            check("config/config.json — all keys present", True)
        else:
            check("config/config.json — missing keys", False,
                  f"Missing: {missing}")
    except json.JSONDecodeError as e:
        check("config/config.json parseable", False, str(e))
else:
    check("config/config.json exists", False, "File not found")


# ── Summary ────────────────────────────────────────────────────────────────
print("\n" + "=" * 60)
failures  = [r for r in results if not r[1] and not r[2]]
warnings  = [r for r in results if not r[1] and r[2]]
passes    = [r for r in results if r[1]]

print(f"  {_green(f'{len(passes)} passed')}  |  "
      f"{_yellow(f'{len(warnings)} warnings')}  |  "
      f"{_red(f'{len(failures)} failures')}")

if failures:
    print(_red("\n  ✗ SYSTEM NOT READY. Fix the failures above before running attacks."))
    sys.exit(1)
elif warnings:
    print(_yellow("\n  ⚠ SYSTEM READY WITH WARNINGS. Review warnings before starting."))
else:
    print(_green("\n  ✓ ALL CHECKS PASSED. System is ready for attack simulation!"))
    print("     Next step:  python run_all_attacks.py")

print("=" * 60 + "\n")
