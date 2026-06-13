#!/usr/bin/env bash

set -euo pipefail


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
