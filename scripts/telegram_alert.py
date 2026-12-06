#!/usr/bin/env python3
import os
import time
import json
import requests
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, ".env"))

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
EVE_LOG = os.getenv("EVE_LOG_PATH", "/var/log/suricata/eve.json")

# Cooldown (detik) per kombinasi (src_ip, signature) agar Telegram tidak kena rate-limit saat Nmap/Hydra
COOLDOWN_SECONDS = 10
last_alert_time = {}

def send_telegram(message: str):
    if not BOT_TOKEN or not CHAT_ID:
        print("[ERROR] TELEGRAM_BOT_TOKEN atau TELEGRAM_CHAT_ID belum diatur di .env")
        return
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": CHAT_ID,
        "text": message,
        "parse_mode": "HTML"
    }
    try:
        resp = requests.post(url, json=payload, timeout=10)
        if resp.status_code != 200:
            print(f"[WARN] Gagal kirim Telegram: {resp.text}")
    except Exception as e:
        print(f"[ERROR] Exception Telegram: {e}")

def tail_eve_log(filepath: str):
    while not os.path.exists(filepath):
        print(f"[INFO] Menunggu file {filepath}...")
        time.sleep(2)

    with open(filepath, "r", encoding="utf-8") as f:
        f.seek(0, os.SEEK_END)
        print(f"[INFO] Memantau alert Suricata pada {filepath}...")
        while True:
            line = f.readline()
            if not line:
                time.sleep(0.2)
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue

            if event.get("event_type") == "alert":
                alert = event.get("alert", {})
                signature = alert.get("signature", "Unknown Alert")
                category = alert.get("category", "-")
                severity = alert.get("severity", "-")
                src_ip = event.get("src_ip", "-")
                src_port = event.get("src_port", "-")
                dest_ip = event.get("dest_ip", "-")
                dest_port = event.get("dest_port", "-")
                proto = event.get("proto", "-")
                timestamp = event.get("timestamp", "-")

                key = (src_ip, signature)
                now = time.time()
                if now - last_alert_time.get(key, 0) < COOLDOWN_SECONDS:
                    continue
                last_alert_time[key] = now

                msg = (
                    f"<b>🚨 SURICATA IDS ALERT</b>\n"
                    f"<b>Signature:</b> {signature}\n"
                    f"<b>Category:</b> {category} (Severity: {severity})\n"
                    f"<b>Source:</b> <code>{src_ip}:{src_port}</code>\n"
                    f"<b>Target:</b> <code>{dest_ip}:{dest_port}</code> ({proto})\n"
                    f"<b>Time:</b> <code>{timestamp}</code>"
                )
                send_telegram(msg)

if __name__ == "__main__":
    send_telegram("✅ <b>Suricata IDS Alert Service</b> aktif dan mulai memantau jaringan lab.")
    tail_eve_log(EVE_LOG)
