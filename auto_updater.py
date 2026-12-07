import os
import json
import re
import requests

BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
CHANNEL_ID = str(os.environ.get("TELEGRAM_CHANNEL_ID", "")).strip()
SHORTENER_API = os.environ.get("SHORTENER_API_KEY")

DB_FILE = "database.json"

def load_db():
    if os.path.exists(DB_FILE):
        with open(DB_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"models": [], "last_update_id": 0}

def save_db(data):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def generate_monetized_link(raw_url):
    if not SHORTENER_API:
        return raw_url
    try:
        api_url = f"https://gplinks.in/api?api={SHORTENER_API}&url={raw_url}"
        res = requests.get(api_url, timeout=10).json()
        if res.get("status") == "success":
            return res.get("shortenedUrl")
    except Exception:
        pass
    return raw_url

def detect_flashing_method(text):
    text_lower = text.lower()
    if any(k in text_lower for k in ["mtk", "mediatek", "helio", "dimensity", "preloader"]):
        return "MediaTek (BROM / Preloader Mode) - Use SP Flash Tool / UnlockTool / Pandora"
    elif any(k in text_lower for k in ["qualcomm", "snapdragon", "edl", "9008", "firehose"]):
        return "Qualcomm (EDL 9008 Mode via Test Point) - Use QFIL / UMT / EasyJTAG"
    elif any(k in text_lower for k in ["samsung", "exynos", "odin", "sm-"]):
        return "Samsung (Download Mode) - Use Odin Tool (AP, BL, CP, CSC)"
    elif any(k in text_lower for k in ["unisoc", "spd", "spreadtrum", "pac"]):
        return "Unisoc / SPD (Boot Key Mode) - Use ResearchDownload / CM2SP2"
    elif any(k in text_lower for k in ["isp", "pinout", "emmc", "ufs"]):
        return "Direct ISP Pinout (CLK, CMD, DAT0 / TX, RX) - Use EasyJTAG Plus / UFI / Medusa Pro"
    return "Standard USB / Fastboot / Recovery Flashing"

def get_telegram_file_link(file_id):
    res = requests.get(f"https://api.telegram.org/bot{BOT_TOKEN}/getFile?file_id={file_id}").json()
    if res.get("ok"):
        file_path = res["result"]["file_path"]
        return f"https://api.telegram.org/file/bot{BOT_TOKEN}/{file_path}"
    return None

def fetch_updates():
    db = load_db()
    offset = db.get("last_update_id", 0) + 1
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/getUpdates?offset={offset}"
    
    response = requests.get(url).json()
    if not response.get("ok"):
        print("Telegram API Error:", response)
        return

    for update in response.get("result", []):
        db["last_update_id"] = update["update_id"]
        post = update.get("channel_post") or update.get("message")
        if not post:
            continue

        chat_id = str(post.get("chat", {}).get("id", ""))
        if CHANNEL_ID and chat_id != CHANNEL_ID:
            continue

        caption = post.get("caption") or post.get("text") or ""
        if not caption:
            continue

        parts = [p.strip() for p in caption.split("|")]
        model_name = parts
