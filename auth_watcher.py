#!/usr/bin/env bash
import sys
import json
import re
import subprocess
import logging
import time
from datetime import datetime
from collections import defaultdict
from pathlib import Path
sys.stdout.reconfigure(line_buffering=True)

LOG_FILE = "/var/log/auth.log"
CONFIG_FILE = "/etc/auth-monitor.conf"
LOG_PATH = "/var/log/auth-monitor.log"
ATTACKER_DB = "/var/log/auth_monitor_attackers.json"

config =  {
    "max_attempts": 5,
    "ban_time": 600,
    "whitelist": ["127.0.0.1"]
}

PATTERNS = [
    re.compile(r"Failed password.*from (\d+\.\d+\.\d+\.\d+)"),
    re.compile(r"Invalid user .* from (\d+\.\d+\.\d+\.\d+)"),
    re.compile(r"authentication failure.*rhost=(\d+\.\d+\.\d+\.\d+)")
]

failures = defaultdict(int)
banned_ips = {}
attacker_db = {}

logging.basicConfig(
    filename=LOG_PATH,
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s"
)

def load_config():
    if not Path(CONFIG_FILE).exists():
        print("[INFO] Using default config")
        return
    try:
        with open(CONFIG_FILE) as f:
            for line in f:
                if "=" not in line:
                    continue
                key, value = line.strip().split("=", 1)
                config[key.strip()] = value.strip()
        config["max_attempts"] = int(config["max_attempts"])
        config["ban_time"] = int(config["ban_time"])
        config["whitelist"]  = [
            ip.strip()
            for ip in config["whitelist"].split(",")
            if ip.strip()
        ]

    except Exception as e:
        print(f"[ERROR] Config load failed: {e}")

def load_attacker_db():
    global attacker_db

    if Path(ATTACKER_DB).exists():
        try:
            with open(ATTACKER_DB, "r") as f:
                attacker_db = json.load(f)
        except Exception as e:
            print(f"[ERROR] Failed to load attacker DB: {e}", flush=True)
            attacker_db = {}

def save_attacker_db():
    try:
        with open(ATTACKER_DB, "w") as f:
            json.dump(attacker_db, f, indent=4)
    except Exception as e:
        print(f"[ERROR] Failed to save attacker DB: {e}", flush=True)

def update_attacker(ip,service="ssh"):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    if ip not in attacker_db:
        attacker_db[ip] = {
            "first_seen": now,
            "last_seen": now,
            "attempts": 1,
            "bans": 0,
            "service": [service]
        }
    else:
        attacker_db[ip]["last_seen"] = now
        attacker_db[ip]["attempts"] += 1

        if service not in attacker_db[ip]["service"]:
            attacker_db[ip]["service"].append(service)
    save_attacker_db()

    
def block_ip(ip, port=22):
    if ip in config["whitelist"]:
        print(f"[SKIP] Whitelisted IP: {ip}")
        return

    if ip in banned_ips:
        return
        
    print(f"[BAN] {ip}", flush=True)

    cmd = f"/usr/sbin/ufw insert 1 deny from {ip} to any port {port}"
    print("[EXEC STRING]", cmd)
    
    try:
        result = subprocess.run(
            cmd,
            shell=True,
            executable="/bin/bash",
            capture_output=True,
            text=True
        )
        
        print("[UFW STDOUT]", result.stdout.strip())
        print("[UFW STDERR]", result.stderr.strip())

        if result.returncode != 0:
            logging.error(f"FAILED_TO_BLOCK {ip}")
            return

        banned_ips[ip] = {
            "time": time.time(),
            "port": port
        }

        if ip in attacker_db:
            attacker_db[ip]["bans"] += 1
            save_attacker_db()

        logging.info(f"BLOCKED {ip}")

    except Exception as e:
        print(f"[ERROR] {e}")
        logging.error(f"FAILED_TO_BLOCK {ip}")

def unblock_expired():
    now = time.time()

    for ip, data in list(banned_ips.items()):
        if now - data["time"] >= config["ban_time"]:
            port = data["port"]

            print(f"[UNBAN] {ip} port {port}")

            cmd = f"/usr/sbin/ufw delete deny from {ip} to any"
            print("[EXEC STRING]", cmd)
            
            try:
                result = subprocess.run(
                    cmd,
                    shell=True,
                    executable="/bin/bash",
                    capture_output=True,
                    text=True
                )
                
                print("[UNBLOCK STDOUT]", result.stdout.strip(), flsuh=True)
                print("[UNBLOCK STDERR]", result.stderr.strip(), flush=True)

                if result.returncode != 0:
                    logging.error(f"FAILED_TO_UNBLOCK {ip}")
                    continue

                del banned_ips[ip]
                failures.pop(ip, None)
                logging.info(f"UNBLOCKED {ip}")

            except Exception as e:
                print(f"[ERROR] {e}")
                logging.error(f"FAILED_TO_UNBLOCK {ip}")

def process_line(line):
    print("[RAW]", line.strip())

    if "Failed password" not in line:
        return
        
    ip = None

    for pattern in PATTERNS:
        match = pattern.search(line)
        if match:
            ip = match.group(1)
            break
    if "Failed password" not in line:
        return

    if not ip:
        return

    if ip in banned_ips:
        return

    print(f"[DETECTED] {ip}")

    update_attacker(ip)

    failures[ip] += 1
    print(f"[COUNT] {ip} -> {failures[ip]}")

    if failures[ip] >= config["max_attempts"]:
        block_ip(ip)

def watch_log():
    print("[*] Watching log...")

    while True:
        try:
            with open(LOG_FILE) as f:
                f.seek(0, 2)

                while True:
                    line = f.readline()

                    if not line:
                        unblock_expired()
                        time.sleep(0.5)
                        continue
                    process_line(line)
        except FileNotFoundError:
            print("[WARN] Log file not found. Retrying...", flush=True)
            time.sleep(1)

def main():
    print("[START] Auth monitor starting...", flush=True)
    load_config()
    load_attacker_db()
    watch_log()

if __name__ == "__main__":
    main()
