#!/usr/bin/env bash

set -euo pipefail

if [[ $EUID -ne 0 ]]; then
	echo "Run this script with sudo."
	exit 1
fi

if ! grep -qi "ubuntu" /etc/os-release; then
	echo "[ERROR] This installer currently supports ubuntu only."
	exit 1
fi

command -v python3 >/dev/null 2>&1 || {
	echo "[ERROR] Python 3 is not installed."
	exit 1
}
command -v ufw >/dev/null 2>&1 || {
	echo "[ERROR] UFW is not installed."
	exit 1
}

command -v systemctl >/dev/null 2>&1 || {
	echo "[ERROR] systemd is not available."
	exit 1
}

if ! ufw status | grep -q "Status: active"; then
	echo "[WARNING] UFW is not enabled."
fi

cp auth_watcher.py /usr/local/bin/
chmod +x /usr/local/bin/auth_watcher.py

if [ ! -f /etc/auth-monitor.conf ]; then
	cp auth-monitor.conf /etc/
else
	echo "Config already exists, skipping..."
fi

cp auth-monitor.service /etc/systemd/system/

systemctl daemon-reload
systemctl enable auth-monitor
systemctl start auth-monitor

echo "Installation complete."
