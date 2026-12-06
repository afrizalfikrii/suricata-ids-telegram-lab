# Suricata IDS & Real-Time Telegram Alerting Lab

Implementasi sistem *Network Intrusion Detection System* (NIDS) berbasis **Suricata** yang terintegrasi dengan **Telegram Bot API** untuk mendeteksi dan mengirimkan notifikasi ancaman jaringan secara *real-time* pada lingkungan simulasi *Damn Vulnerable Web Application* (DVWA).

---

## Arsitektur & Topologi Sistem

![Network Topology](screenshots/00-network-topology.jpg)

### Alur Kerja Deteksi
1. **Simulasi Serangan:** VM **Kali Linux** (`192.168.56.20`) mengirimkan lalu lintas pengintaian dan eksploitasi menuju target **Ubuntu Server** (`192.168.56.10`) melalui jaringan terisolasi *Host-Only* (`192.168.56.0/24`).
2. **Inspeksi Paket:** Engine **Suricata IDS** memantau antarmuka jaringan internal dan mencocokkan paket terhadap *custom signature* pada `/etc/suricata/rules/local.rules`.
3. **Pencatatan Log Terstruktur:** Setiap anomali yang cocok dicatat secara instan ke dalam `/var/log/suricata/eve.json`.
4. **Forwarding & Rate-Limit Control:** Layanan *background daemon* berbasis Python (`suricata-telegram.service`) memantau baris baru pada `eve.json`, menyaring duplikasi menggunakan mekanisme *cooldown* per pasangan `(src_ip, signature)`, dan meneruskan peringatan terformat ke **Telegram Bot API** melalui jalur NAT.

---

## Spesifikasi Lingkungan Lab

| Komponen | Spesifikasi / Peran | Alamat IP / Antarmuka |
| :--- | :--- | :--- |
| **Target & Sensor IDS** | Ubuntu Server (Suricata 8.0.8, Apache/DVWA, OpenSSH, Python 3) | `192.168.56.10` (`enp0s8`) |
| **Attacker Node** | Kali Linux (Nmap, Hydra, Firefox, curl) | `192.168.56.20` (`eth1`) |
| **Segmen Lab** | VirtualBox Host-Only Adapter | `192.168.56.0/24` |
| **Jalur Notifikasi** | VirtualBox NAT Adapter (HTTPS Outbound ke Telegram API) | `10.0.2.0/24` |

---

## Struktur Repositori

```text
suricata-ids-telegram-lab/
├── rules/
│   └── local.rules          # Custom Suricata signatures (SID 1000001 - 1000013)
├── scripts/
│   └── telegram_alert.py    # Real-time EVE JSON log tailer & Telegram notifier
├── screenshots/             # Dokumentasi visual arsitektur, pengujian, dan hasil alert
├── .env.example             # Template konfigurasi token bot dan Chat ID Telegram
├── .gitignore               # Pengecualian file sensitif (.env) dan cache Python
└── README.md                # Dokumentasi teknis proyek
```

---

## Daftar Custom Signatures (`rules/local.rules`)

| SID | Nama Rule / Alert | Protokol & Port | Logika Deteksi |
| :--- | :--- | :--- | :--- |
| `1000001` | ICMP Ping Terdeteksi | `ICMP` (`any`) | Mendeteksi paket ICMP Echo Request (`itype:8`). |
| `1000002` | Kemungkinan Nmap SYN Scan | `TCP` (`any`) | Mendeteksi >= 15 paket TCP `SYN` dari sumber yang sama dalam 5 detik. |
| `1000003` | Kemungkinan SSH Brute Force | `TCP` (`22`) | Mendeteksi >= 5 percobaan koneksi TCP `SYN` ke port SSH dalam 10 detik. |
| `1000004` | Percobaan SQL Injection (UNION) | `HTTP` (`80`) | Mendeteksi kata kunci `UNION` (case-insensitive) pada `http.uri`. |
| `1000005` | Percobaan SQL Injection Tautology (`1=1`) | `HTTP` (`80`) | Mendeteksi pola `1=1` pada `http.uri`. |
| `1000006` | Percobaan XSS Payload (`<script>`) | `HTTP` (`80`) | Mendeteksi tag `<script>` mentah pada `http.uri` (Reflected XSS). |
| `1000007` | Kemungkinan Brute Force Login DVWA | `HTTP` (`80`) | Mendeteksi >= 5 permintaan ke `/vulnerabilities/brute/` dalam 10 detik. |
| `1000008` | Percobaan XSS Encoded pada URL | `HTTP` (`80`) | Mendeteksi tag ter-encode `%3Cscript` pada `http.uri.raw`. |
| `1000009` | Percobaan Stored XSS pada Request Body | `HTTP` (`80`) | Mendeteksi tag `<script` mentah pada `http.request_body` (metode POST). |
| `1000011` | Percobaan Stored XSS Encoded pada POST Body | `HTTP` (`80`) | Mendeteksi tag ter-encode `%3Cscript` pada `http.request_body` dari browser. |
| `1000013` | Percobaan SQL Injection Tautology (`'1'='1`) | `HTTP` (`80`) | Mendeteksi pola hex <code>&#124;27&#124;1&#124;27&#124;=&#124;27&#124;1</code> pada endpoint `/vulnerabilities/sqli/`. |

---

## Matriks Pengujian & Bukti Deteksi

| Skenario Uji | Metode / Payload dari Kali Linux | SID Terpicu | Status Alert Telegram |
| :--- | :--- | :--- | :--- |
| **ICMP Ping Sweep** | `ping -c 3 192.168.56.10` | `1000001` | Terdeteksi & Terkirim |
| **Port Scanning** | `nmap -sS -p 1-100 192.168.56.10` | `1000002` | Terdeteksi & Terkirim |
| **SSH Brute Force** | `hydra -l afrizalfikri -P pass.txt ssh://192.168.56.10 -t 4` | `1000003` | Terdeteksi & Terkirim |
| **SQL Injection** | `1' OR '1'='1` & `1 UNION SELECT user,password FROM users#` | `1000004`, `1000013` | Terdeteksi & Terkirim |
| **XSS (Reflected & Stored)** | `<script>alert('IDS-XSS')</script>` via Firefox & `curl` | `1000006`, `1000008`, `1000011` | Terdeteksi & Terkirim |

### Dokumentasi Visual

1. **Status Layanan Suricata & Systemd Forwarder**
   ![Services Status](screenshots/01-architecture-services.png)

2. **Simulasi Reconnaissance & Brute Force (Kali Linux)**
   ![Attack Recon & Brute Force](screenshots/02-attack-recon-bruteforce.png)

3. **Simulasi Eksploitasi Web SQLi & XSS (DVWA)**
   ![Web Attack DVWA](screenshots/03-attack-web-dvwa.png)

4. **Log Deteksi Real-Time (`eve.json`)**
   ![Suricata EVE Log](screenshots/04-suricata-eve-log.png)

5. **Notifikasi Peringatan Dini pada Telegram Bot**
   ![Telegram Alerts](screenshots/05-telegram-alerts.png)

---

## Panduan Instalasi Singkat (*Quick Start*)

1. **Salin aturan deteksi ke direktori Suricata dan validasi konfigurasi:**
   ```bash
   sudo cp rules/local.rules /etc/suricata/rules/local.rules
   sudo suricata -T -c /etc/suricata/suricata.yaml
   sudo systemctl restart suricata
   ```

2. **Konfigurasi kredensial Telegram Bot:**
   ```bash
   cp .env.example .env
   nano .env
   # Isi TELEGRAM_BOT_TOKEN dan TELEGRAM_CHAT_ID
   ```

3. **Jalankan layanan forwarder di latar belakang:**
   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable --now suricata-telegram
   sudo systemctl status suricata-telegram
   ```