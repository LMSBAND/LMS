#!/usr/bin/env python3
"""
LMS Hardware Bridge - Serial Daemon
====================================
Reads ESP32 units over USB serial, writes state to a tiny JSON file.
A Lua ReaScript inside REAPER polls this file and injects into gmem[].

ESP32 Protocol (plain text over serial):
    H:<device_id>:<device_type>    Handshake on boot
    P:<channel>:<value>            Pot value (0-1023)
    S:<channel>:<state>            Switch (0/1)
    B:<channel>:<state>            Button momentary (0/1)
    C:<command>                    Command string (e.g. "cycle")

Usage:
    python3 lms_bridge.py                    # auto-detect port
    python3 lms_bridge.py -p /dev/ttyUSB0    # specific port
"""

import serial
import serial.tools.list_ports
import argparse
import fcntl
import time
import json
import os
import signal

# --------------------------------------------------------------------------- #
#  Config
# --------------------------------------------------------------------------- #

BRIDGE_FILE = os.path.expanduser("~/.config/REAPER/Scripts/lms_hw_state.json")
LOCK_FILE   = os.path.expanduser("~/.config/REAPER/Scripts/lms_bridge.lock")
FLUSH_RATE  = 0.015   # ~66fps file writes, Lua reads at ~30fps
BAUD        = 115200

# The bridge exists only to feed REAPER. Left to itself it scans for a device
# forever, so every manual launch used to survive until reboot -- 177 of them
# had accumulated by 2026-08-01, burning 169% CPU between them and starving
# REAPER's audio thread badly enough to cause dropouts at a 64-sample buffer.
# Two independent guards now prevent that: an exclusive lock so a second copy
# can never start, and a watchdog so any copy outlives REAPER by at most
# REAPER_GRACE seconds.
REAPER_GRACE = 30.0   # seconds REAPER may be absent before the bridge quits
REAPER_POLL  = 2.0    # seconds between /proc scans
REAPER_CHECK = True   # set False by --no-reaper-check

# --------------------------------------------------------------------------- #
#  State
# --------------------------------------------------------------------------- #

state = {
    "ok": False,         # hardware connected?
    "id": "",            # device ID string
    "type": 0,           # device type (1=amp, 2=comp, etc.)
    "t": 0,              # timestamp
    "p": {},             # pots:   {"0": 512, "1": 1023, ...}
    "s": {},             # switches: {"0": 1, "1": 0, ...}
    "b": {},             # buttons:  {"0": 0, "1": 1, ...}
    "cmd": "",           # last command (cleared after Lua reads it)
}

running = True

def quit_handler(sig, frame):
    global running
    running = False

signal.signal(signal.SIGINT, quit_handler)
signal.signal(signal.SIGTERM, quit_handler)

# --------------------------------------------------------------------------- #
#  Helpers
# --------------------------------------------------------------------------- #

_reaper_last_seen  = 0.0
_reaper_last_check = 0.0


def reaper_alive():
    """True while REAPER is running, or within REAPER_GRACE of last being seen.

    Scans /proc directly rather than shelling out. Matches comm EXACTLY: the
    kernel runs a thread called `oom_reaper`, and a substring match would treat
    that as the DAW and never exit.
    """
    global _reaper_last_seen, _reaper_last_check
    now = time.time()

    if now - _reaper_last_check < REAPER_POLL:
        return (now - _reaper_last_seen) < REAPER_GRACE
    _reaper_last_check = now

    for entry in os.listdir("/proc"):
        if not entry.isdigit():
            continue
        try:
            with open(f"/proc/{entry}/comm", "r") as fh:
                if fh.read().strip() == "reaper":
                    _reaper_last_seen = now
                    return True
        except OSError:
            continue    # process exited mid-scan, or we can't read it

    return (now - _reaper_last_seen) < REAPER_GRACE


def watchdog_tick():
    """Stop the bridge once REAPER has been gone past the grace period."""
    global running
    if REAPER_CHECK and running and not reaper_alive():
        print("  REAPER is gone — shutting down.")
        running = False
    return running


def acquire_lock():
    """Take an exclusive lock for this bridge's lifetime, or return None.

    flock is used rather than a PID file because the kernel drops it when the
    process dies by ANY means, including SIGKILL and a hard power-off. There is
    no stale lock to clean up and no PID to misattribute after a reboot.

    The returned handle must stay referenced — closing it releases the lock.
    """
    ensure_dir()
    fh = open(LOCK_FILE, "w")
    try:
        fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        fh.close()
        return None
    fh.write(str(os.getpid()))
    fh.flush()
    return fh


def find_port():
    """Auto-detect ESP32 / CH340 / CP2102 on USB."""
    for p in serial.tools.list_ports.comports():
        info = f"{p.description} {p.manufacturer}".lower()
        if any(x in info for x in ["cp210", "ch340", "ch910", "esp32", "espressif", "silicon labs", "wch"]):
            return p.device
    return None

def ensure_dir():
    d = os.path.dirname(BRIDGE_FILE)
    if d:
        os.makedirs(d, exist_ok=True)

def write_state():
    state["t"] = time.time()
    tmp = BRIDGE_FILE + ".tmp"
    try:
        with open(tmp, "w") as f:
            json.dump(state, f, separators=(",", ":"))  # compact
        os.replace(tmp, BRIDGE_FILE)  # atomic on Linux
    except OSError:
        pass

def clear_state():
    state["ok"] = False
    state["id"] = ""
    state["cmd"] = ""
    write_state()

# --------------------------------------------------------------------------- #
#  Serial Parser
# --------------------------------------------------------------------------- #

def parse(line):
    """Parse one line from ESP32. Returns True if state changed."""
    line = line.strip()
    if not line:
        return False
    parts = line.split(":")
    t = parts[0]
    try:
        if t == "H" and len(parts) >= 2:
            state["ok"] = True
            state["id"] = parts[1]
            state["type"] = int(parts[2]) if len(parts) > 2 else 0
            print(f"  Device: {parts[1]} (type {state['type']})")
            return True
        elif t == "P" and len(parts) == 3:
            ch, val = parts[1], max(0, min(1023, int(parts[2])))
            if state["p"].get(ch) != val:
                state["p"][ch] = val
                print(f"  Pot {ch}: {val} ({val/1023*100:.0f}%)")
                return True
        elif t == "S" and len(parts) == 3:
            ch, val = parts[1], int(parts[2])
            if state["s"].get(ch) != val:
                state["s"][ch] = val
                print(f"  Switch {ch}: {'ON' if val else 'OFF'}")
                return True
        elif t == "B" and len(parts) == 3:
            ch, val = parts[1], int(parts[2])
            if state["b"].get(ch) != val:
                state["b"][ch] = val
                return True
        elif t == "C" and len(parts) >= 2:
            state["cmd"] = parts[1]
            return True
    except (ValueError, IndexError):
        pass
    return False

# --------------------------------------------------------------------------- #
#  Main
# --------------------------------------------------------------------------- #

def run_serial(port):
    print(f"  Connecting to {port}...")
    try:
        ser = serial.Serial(port, BAUD, timeout=0.01)
    except serial.SerialException as e:
        print(f"  Failed: {e}")
        return False

    time.sleep(0.3)  # let ESP32 boot
    ser.write(b'?')   # request handshake
    print(f"  Connected!")

    last_flush = 0
    dirty = False

    try:
        while watchdog_tick():
            try:
                if ser.in_waiting:
                    raw = ser.readline()
                    line = raw.decode("utf-8", errors="ignore")
                    if parse(line):
                        dirty = True

                now = time.time()
                if dirty and (now - last_flush) >= FLUSH_RATE:
                    write_state()
                    if state["cmd"]:
                        state["cmd"] = ""  # clear after flush
                    dirty = False
                    last_flush = now
                else:
                    time.sleep(0.001)

            except serial.SerialException:
                print("  Device disconnected!")
                return False
    finally:
        ser.close()
        clear_state()

    return True


def main():
    global REAPER_CHECK, _reaper_last_seen

    parser = argparse.ArgumentParser(description="LMS Hardware Bridge")
    parser.add_argument("-p", "--port", default=None)
    parser.add_argument("--once", action="store_true",
                        help="Exit on disconnect instead of reconnecting")
    parser.add_argument("--no-reaper-check", action="store_true",
                        help="Keep running with REAPER closed (bench testing). "
                             "Without this the bridge exits once REAPER has "
                             f"been gone for {REAPER_GRACE:.0f}s.")
    args = parser.parse_args()

    REAPER_CHECK = not args.no_reaper_check

    ensure_dir()

    # Refuse to be the second copy. This is the guard that actually stops the
    # pile-up; the watchdog below only bounds how long a single copy lingers.
    lock = acquire_lock()
    if lock is None:
        print("  Another bridge already holds the lock — exiting.")
        print(f"  (lock: {LOCK_FILE})")
        return

    clear_state()

    # Start the grace clock now, so launching the bridge before REAPER is fine.
    _reaper_last_seen = time.time()

    print("=" * 40)
    print("  LMS Hardware Bridge v0.1")
    print("  Serial → file → gmem[]")
    if REAPER_CHECK:
        print(f"  Exits {REAPER_GRACE:.0f}s after REAPER closes")
    else:
        print("  REAPER watchdog DISABLED (--no-reaper-check)")
    print("=" * 40)

    while watchdog_tick():
        port = args.port
        if not port:
            print("  Scanning for devices...")
            while watchdog_tick() and not port:
                port = find_port()
                if not port:
                    time.sleep(1)

        if not running:
            break

        run_serial(port)
        port = None  # re-scan on reconnect

        if args.once:
            break
        if running:
            print("  Reconnecting in 2s...")
            time.sleep(2)

    clear_state()
    print("  Goodbye.")


if __name__ == "__main__":
    main()
