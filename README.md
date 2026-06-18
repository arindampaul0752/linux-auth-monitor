# Linux Auth Monitor

A real-time SSH authentication log monitoring tool for Linux that detects brute-force attackers using UFW.

---

## Features

- Monitors authentication logs in real time
- Detects repeated failed SSH login attempts
- Tracks failed login attempts per IP address
- Automatically blocks malicious IPs using UFW
- Automatically removes firewall rules after the configured ban duration
- Persists banned IP information in a JSON database
- Configurable through a seperate configuration file
- Runs as a systemd service
- Logs all actions to the system journal

---

## Project Structure

```
│
├─ auth_watcher.py		# Main minitoring script
├─ auth-monitor.conf 	# Configuration file
├─ auth-monitor.service # systemd service
├─ setup.sh				# Installation script
├─ banned_ips.json		# Persistant IP database (created automatically)
├─ .gitignore
└─ README.md
```

---

## Requirements

- Ubuntu Linux
- Python 3
- UFW
- systemd
- Root privileges

---

## Configuration

Example:

```ini
ban_thresold = 5
ban_time = 300

whitelist = [
	"127.0.0.1",
	":::1"
]
```

### Configurration Options

│ Option │ Description │
│--------│-------------│
│ ban_thresold │ Failed  attempts before banning │
│ ban_time │ Ban duration (seconds) │
│ whitelist │ IPs that will never be blocked │

---

## Installation

Clone the repository

```bash
git clone git@github.com:arindam0752/linux-auth-monitor.git
cd linux-auth-monitor
```

Run the setup script

```bash
chmod +x setup.sh
sudo ./setup.sh
```

Start the service

```bash
sudo systemctl  daemon-reload
sudo systemctl enable auth-monitor
sudo systemctl start auth-monitor
```

---

## Service Management

Check status

```bash
systemctl statuss auth-monitor
```

Restart

```bash
systemctl restart auth-monitor
```

View logs

```bash
journalctl -u auth-monitor -f
```

---

## How It Works

1. Continuously monitors authentcation logs.
2. Detects failed SSH login attempts.
3. Counts  failures for every source IP.
4. Once the configured thresold is reached:
	- Inserts a UFW deny rule.
	- Stores the banned IP in `banned_ips.json`.
5. After the configured ban time:
	- Removes the UFE rule.
	-  Deletes the IP from JSON database.
 ---

 ## Example Output

 ```

 [RAW] Failed password for invalid user fakeuser from 192.168.0.102
 [DETECTED] 192.168.0.102
 [COUNT] 192.168.0.102 -> 5
 [BAN] 192.168.0.102
 [EXEC STRING] /usr/sbin/ufw insert 1 deny from 192.168.0.102 to any port 22
 [UFW STDOUT] Rule inserted
 ```

 ---

 ## Tested Environment

 - Ubuntu Server
 - Widnows 11 attack machine
 - OpenSSH server
 - UFW Firewall
 - systemd

 ---

 ## Skills Demonstrated

 - Python
 - Linux Administration
 - systemd
 - SSH
 - UFW
 - Process Automation
 - Log monitoring
 - JSON Data Persistance
 - Regular Expressions
 - Linux Security

 ----

 ## Known Limitations

 - Currently  monitors SSH authentication events.
 - Uses UFW for firewall management.
 - Designed and tested on Ubuntu.
 - Does not currently support nftables, iptables, or firewalld.

 ---

 ## Future Improvements

 - Support multiple Linux distributions
 - Support nftables
 - Email notifications
 - IPv6 enhancemnets
 - Multiple service monitoring
 -  Automatic log rotation support
 - Docker deployment

 ---

 ## Author

 **Arindam Paul**

 Github: https://github.com/arindampaul0752

 ---
