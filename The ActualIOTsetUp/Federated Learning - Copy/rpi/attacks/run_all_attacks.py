#!/usr/bin/env python3
"""
=============================================================================
 run_all_attacks.py
 Master Data Collection Orchestrator — runs the full attack simulation
 sequence and collects labeled datasets for ML training.
=============================================================================

 This script orchestrates the ENTIRE data collection campaign:

   Phase 0 — Pre-flight check (abort on failure)
   Phase 1 — Normal baseline  (configurable minutes)
   Phase 2 — Replay Attack
   Phase 3 — Flood / DoS Attack
   Phase 4 — Injection / Data Poisoning Attack
   Phase 5 — Malformed Packet Attack (Fuzzing)
   Phase 6 — Slow Drain Attack
   Phase 7 — Connection Reset Attack
   Phase 8 — Packet Loss Attack
   Phase 9 — Network Delay Attack
   Phase 10 — Device Spoofing Attack
   Phase 11 — Duplicate Packet Attack
   Phase 12 — Final summary (row counts, file sizes)

 Each attack:
   • Writes the attack label to the IPC file BEFORE starting
   • Restores "Normal" label AFTER finishing (try/finally)
   • Has a configurable cooldown period between attacks so the
     server's window buffer fully flushes to Normal before the next attack

 Usage (run from the attacks/ directory):
   python run_all_attacks.py

 Dataset output (rpi/src/EdgeNode/):
   physical/physical_data.csv  — one row per valid packet (all attacks)
   cyber/cyber_data.csv        — one row per 2s window  (all attacks)
=============================================================================
"""
import json
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

# ── Colour helpers ──────────────────────────────────────────────────────────
def _green(s):   return f"\033[92m{s}\033[0m"
def _red(s):     return f"\033[91m{s}\033[0m"
def _yellow(s):  return f"\033[93m{s}\033[0m"
def _cyan(s):    return f"\033[96m{s}\033[0m"
def _bold(s):    return f"\033[1m{s}\033[0m"
def _magenta(s): return f"\033[95m{s}\033[0m"

# ── Configuration ────────────────────────────────────────────────────────────
CONFIG_PATH   = Path("config/config.json")
LABEL_DEFAULT = "Normal"

# Campaig timings (seconds) — tune to your needs
NORMAL_BASELINE_SEC  = 120   # 2 minutes of normal data before attacks
BETWEEN_ATTACKS_SEC  = 30    # cooldown between attacks (let windows flush)

# ── Helpers ──────────────────────────────────────────────────────────────────

def _load_config() -> dict:
    if not CONFIG_PATH.exists():
        print(_red(f"[FATAL] config/config.json not found. Run setup_check.py first."))
        sys.exit(1)
    with open(CONFIG_PATH, encoding="utf-8") as f:
        return json.load(f)

def _print_banner(phase: str, attack: str, detail: str = ""):
    width = 62
    print("\n" + "═" * width)
    print(f"  {_bold(_cyan(phase))}  —  {_magenta(attack)}")
    if detail:
        print(f"  {detail}")
    print("═" * width)

def _tcp_reachable(ip: str, port: int, timeout: float = 3.0) -> bool:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(timeout)
        result = s.connect_ex((ip, port))
        s.close()
        return result == 0
    except Exception:
        return False

def _write_label(label_path: Path, label: str):
    try:
        label_path.parent.mkdir(parents=True, exist_ok=True)
        label_path.write_text(label, encoding="utf-8")
    except Exception as e:
        print(_red(f"  [WARNING] Could not write label file: {e}"))

def _count_csv_rows(csv_path: Path) -> int:
    if not csv_path.exists():
        return 0
    try:
        with open(csv_path, encoding="utf-8") as f:
            return max(0, sum(1 for _ in f) - 1)   # subtract header
    except Exception:
        return -1

def _file_size_kb(path: Path) -> float:
    if not path.exists():
        return 0.0
    return path.stat().st_size / 1024

def _cooldown(seconds: int, reason: str):
    print(f"\n  {_yellow(f'⏳ Cooldown: {seconds}s — {reason}')}")
    for remaining in range(seconds, 0, -10):
        print(f"     {remaining}s remaining...", end="\r", flush=True)
        time.sleep(min(10, remaining))
    print(" " * 40, end="\r")   # clear line

def _run_attack_module(attack_name: str):
    """
    Run a single attack by invoking main.py with the attack name patched
    into the config. This avoids importing Scapy in this orchestrator
    (Scapy requires Npcap and may need elevated privileges).
    """
    import copy, importlib, sys as _sys

    # Temporarily patch the config to set the desired attack
    cfg = _load_config()
    original_attack = cfg.get("attack", "Replay")

    # Write a patched config
    tmp_cfg = copy.deepcopy(cfg)
    tmp_cfg["attack"] = attack_name
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(tmp_cfg, f, indent=4)

    try:
        # We use subprocess to avoid Scapy global state contaminating this process
        proc = subprocess.run(
            [sys.executable, "main.py"],
            cwd=Path(__file__).parent,
            capture_output=False,
        )
        if proc.returncode != 0:
            print(_red(f"  [WARNING] Attack '{attack_name}' exited with code {proc.returncode}"))
    finally:
        # Restore original attack name in config
        cfg["attack"] = original_attack
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=4)


# ── Main orchestration ────────────────────────────────────────────────────────

def main():
    _print_banner("DATA COLLECTION CAMPAIGN", "Initializing...")

    cfg         = _load_config()
    server_ip   = cfg.get("server_ip", "127.0.0.1")
    server_port = cfg.get("server_port", 9000)
    label_path  = Path(cfg.get("label_file_path", "../src/EdgeNode/state/attack_label.txt"))

    # Dataset output paths (relative to rpi/src/ where server runs)
    base_data   = Path("../src/EdgeNode")
    phys_csv    = base_data / "physical" / "physical_data.csv"
    cyber_csv   = base_data / "cyber"    / "cyber_data.csv"

    # ── Phase 0: Pre-flight ────────────────────────────────────────────────
    _print_banner("Phase 0", "Pre-flight Check")

    print(f"  Checking TCP server at {server_ip}:{server_port}...")
    attempts = 0
    while not _tcp_reachable(server_ip, server_port):
        attempts += 1
        if attempts == 1:
            print(_red(
                f"  ✗ Server not reachable at {server_ip}:{server_port}.\n"
                f"    Make sure to run the RPi server FIRST:\n"
                f"    cd ../src && python main.py\n"
                f"    Waiting 15s and retrying..."
            ))
        time.sleep(15)
        if attempts >= 4:
            print(_red("  Giving up. Start the server first, then re-run this script."))
            sys.exit(1)

    print(_green(f"  ✓ Server reachable at {server_ip}:{server_port}"))

    # Write baseline Normal label to ensure clean start
    _write_label(label_path, LABEL_DEFAULT)
    print(_green(f"  ✓ Label file initialised → 'Normal'"))

    rows_before_phys  = _count_csv_rows(phys_csv)
    rows_before_cyber = _count_csv_rows(cyber_csv)
    print(f"\n  Dataset starting point:")
    print(f"    physical_data.csv : {rows_before_phys} existing rows")
    print(f"    cyber_data.csv    : {rows_before_cyber} existing rows")

    campaign_start = time.time()

    # ── Phase 1: Normal Baseline ───────────────────────────────────────────
    _print_banner("Phase 1", "Normal Baseline",
                  f"Collecting {NORMAL_BASELINE_SEC}s of normal traffic (label='Normal')")

    _write_label(label_path, "Normal")
    print(f"\n  Collecting normal data for {NORMAL_BASELINE_SEC}s...")
    print("  (Make sure the ESP32 is running and the motor/shaker is ON)")
    _cooldown(NORMAL_BASELINE_SEC, "Recording normal baseline vibration data")

    rows_after_normal = _count_csv_rows(cyber_csv)
    print(_green(f"  ✓ Normal baseline complete — "
                 f"{rows_after_normal - rows_before_cyber} new cyber windows collected"))

    # ── Phase 2: Replay Attack ─────────────────────────────────────────────
    _print_banner("Phase 2", "Replay Attack",
                  "Captures real packets then replays them to inject stale data")
    print(_yellow("  NOTE: ReplayAttack uses Scapy sniff — requires elevated privileges."))
    _run_attack_module("Replay")
    _cooldown(BETWEEN_ATTACKS_SEC, "Letting window buffer flush to Normal")

    # ── Phase 3: Flood Attack ──────────────────────────────────────────────
    _print_banner("Phase 3", "Flood / DoS Attack",
                  f"High-rate packet flood for {cfg.get('flood',{}).get('duration_sec',60)}s")
    _run_attack_module("Flood")
    _cooldown(BETWEEN_ATTACKS_SEC, "Letting window buffer flush to Normal")

    # ── Phase 4: Injection Attack ──────────────────────────────────────────
    _print_banner("Phase 4", "Packet Injection / Data Poisoning",
                  "Injects fake sensor readings with inflated vibration values")
    _run_attack_module("Injection")
    _cooldown(BETWEEN_ATTACKS_SEC, "Letting window buffer flush to Normal")

    # ── Phase 5: Fuzzing Attack ────────────────────────────────────────────
    _print_banner("Phase 5", "Protocol Fuzzing Attack",
                  "Sends malformed/randomized packets to test parser integrity")
    _run_attack_module("Fuzzing")
    _cooldown(BETWEEN_ATTACKS_SEC, "Letting window buffer flush to Normal")

    # ── Phase 6: Slow Drain Attack ─────────────────────────────────────────
    _print_banner("Phase 6", "Slow Drain / Low-Rate Timing Attack",
                  f"Throttles to 1 pkt/{cfg.get('slowdrain',{}).get('interval_sec',20)}s "
                  f"for {cfg.get('slowdrain',{}).get('duration_sec',60)}s")
    _run_attack_module("Slowdrain")
    _cooldown(BETWEEN_ATTACKS_SEC, "Final flush to Normal")

    # ── Phase 7: Connection Reset Attack ───────────────────────────────────
    _print_banner("Phase 7", "Connection Reset Attack",
                  f"Rapid connection cycling for {cfg.get('connectionreset',{}).get('duration_sec',30)}s")
    _run_attack_module("Connectionreset")
    _cooldown(BETWEEN_ATTACKS_SEC, "Letting window buffer flush to Normal")

    # ── Phase 8: Packet Loss Attack ────────────────────────────────────────
    _print_banner("Phase 8", "Packet Loss Attack",
                  f"Simulating dropped packets for {cfg.get('packetloss',{}).get('duration_sec',30)}s")
    _run_attack_module("Packetloss")
    _cooldown(BETWEEN_ATTACKS_SEC, "Letting window buffer flush to Normal")

    # ── Phase 9: Network Delay Attack ──────────────────────────────────────
    _print_banner("Phase 9", "Network Delay / Jitter Attack",
                  f"Random packet delays for {cfg.get('delay',{}).get('duration_sec',30)}s")
    _run_attack_module("Delay")
    _cooldown(BETWEEN_ATTACKS_SEC, "Letting window buffer flush to Normal")

    # ── Phase 10: Device Spoofing Attack ───────────────────────────────────
    _print_banner("Phase 10", "Device Spoofing Attack",
                  f"Identity impersonation for {cfg.get('devicespoof',{}).get('duration_sec',30)}s")
    _run_attack_module("Devicespoof")
    _cooldown(BETWEEN_ATTACKS_SEC, "Letting window buffer flush to Normal")

    # ── Phase 11: Duplicate Packet Attack ──────────────────────────────────
    _print_banner("Phase 11", "Duplicate Packet Attack",
                  f"Active identical packet storm for {cfg.get('duplicate',{}).get('duration_sec',30)}s")
    _run_attack_module("Duplicate")
    _cooldown(BETWEEN_ATTACKS_SEC, "Final flush to Normal")

    # Ensure label is Normal at the end
    _write_label(label_path, "Normal")

    # ── Phase 12: Summary ──────────────────────────────────────────────────
    _print_banner("Phase 12", "Campaign Summary")
    duration_min = (time.time() - campaign_start) / 60

    rows_final_phys  = _count_csv_rows(phys_csv)
    rows_final_cyber = _count_csv_rows(cyber_csv)

    print(f"\n  {'Dataset':<30} {'Rows added':>12}  {'Total rows':>12}  {'Size':>10}")
    print("  " + "─" * 68)
    print(f"  {'physical_data.csv':<30} "
          f"{rows_final_phys - rows_before_phys:>12,}  "
          f"{rows_final_phys:>12,}  "
          f"{_file_size_kb(phys_csv):>9.1f}KB")
    print(f"  {'cyber_data.csv':<30} "
          f"{rows_final_cyber - rows_before_cyber:>12,}  "
          f"{rows_final_cyber:>12,}  "
          f"{_file_size_kb(cyber_csv):>9.1f}KB")
    print(f"\n  Total campaign time: {duration_min:.1f} minutes")
    print(_green("\n  ✓ Data collection complete! Datasets are ready for ML training."))
    print(f"\n  Files:")
    print(f"    {phys_csv.resolve()}")
    print(f"    {cyber_csv.resolve()}")
    print("\n" + "═" * 62 + "\n")


if __name__ == "__main__":
    # Graceful Ctrl+C handling
    def _sigint(signum, frame):
        print(_yellow("\n\n  [!] Interrupted. Restoring 'Normal' label..."))
        cfg = _load_config()
        lp  = Path(cfg.get("label_file_path", "../src/EdgeNode/state/attack_label.txt"))
        try:
            lp.write_text("Normal", encoding="utf-8")
        except Exception:
            pass
        print(_yellow("  Label restored. Exiting."))
        sys.exit(0)

    signal.signal(signal.SIGINT,  _sigint)
    signal.signal(signal.SIGTERM, _sigint)
    main()
