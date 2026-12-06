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