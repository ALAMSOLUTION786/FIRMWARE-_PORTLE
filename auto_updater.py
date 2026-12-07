import os
import json
import re
import requests
from datetime import datetime, timezone

BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
CHANNEL_ID = os.environ.get("TELEGRAM_CHANNEL_ID", "").strip()
SHORTENER_KEY = os.environ.get("SHORTENER_API_KEY", "").strip()
PUBLIC_USERNAME = "alamsolutions_firmware"
DB_FILE = "database.json"

BRAND_RULES = [
    ("Xiaomi / Redmi / Poco", ["redmi", "xiaomi", "poco", "mi "]),
    ("Samsung", ["samsung", "sm-", "galaxy"]),
    ("Vivo / iQOO", ["vivo", "iqoo"]),
    ("Oppo", ["oppo", "cph"]),
    ("Realme", ["realme", "rmx"]),
    ("Motorola", ["moto", "motorola", "xt"]),
    ("OnePlus", ["oneplus"]),
    ("Infinix / Tecno / Itel", ["infinix", "tecno", "itel"]),
    ("Universal eMMC / UFS / BGA", ["bga", "emmc", "ufs", "isp", "pinout", "ic "]),
]

CATEGORY_RULES = [
    ("ISP Pinout & Hardware", ["isp", "pinout", "bga", "ball", "voltage", "signal", "sub board", "modification", "jumper", "schematic", "track"]),
    ("Dead Boot / eMMC-UFS Dump", ["dump", "dead boot", "security", "nvram", "qcn", "eng firmware"]),
    ("Stock ROM / Flash File", ["flash file", "stock rom", "firmware", "pac", "scatter", "ofp", "ops"]),
    ("Tools & Drivers", ["tool", "driver", "exe", "bypass", "unlock"]),
]

def detect_brand(text):
    t = " " + text.lower() + " "
    for brand, keywords in BRAND_RULES:
        if any(k in t for k in keywords):
            return brand
    return "Other Models"

def detect_category(text):
    t = " " + text.lower() + " "
    for cat, keywords in CATEGORY_RULES:
        if any(k in t for k in keywords):
            return cat
    return "Firmware & Guides"

def shorten_url(long_url):
    if not SHORTENER_KEY or len(SHORTENER_KEY) < 5:
        return long_url
    try:
        r = requests.get(f"https://gplinks.in/api?api={SHORTENER_KEY}&url={long_url}", timeout=8)
        data = r.json()
        if data.get("status") == "success" and data.get("shortenedUrl"):
            return data["shortenedUrl"]
    except Exception:
        pass
    return long_url

def load_db():
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict) and "items" in data:
                    return data
        except Exception:
            pass
    return {"last_update_id": 0, "updated_at": "", "items": []}

def main():
    if not BOT_TOKEN:
        print("Missing TELEGRAM_BOT_TOKEN")
        return

    db = load_db()
    items_map = {str(item["message_id"]): item for item in db.get("items", [])}

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/getUpdates"
    params = {"allowed_updates": json.dumps(["channel_post", "edited_channel_post"])}
    resp = requests.get(url, params=params, timeout=15).json()

    if not resp.get("ok"):
        print("Telegram API Error:", resp)
        return

    max_uid = db.get("last_update_id", 0)
    for upd in resp.get("result", []):
        uid = upd.get("update_id", 0)
        if uid > max_uid:
            max_uid = uid

        post = upd.get("channel_post") or upd.get("edited_channel_post")
        if not post:
            continue

        chat_id = str(post.get("chat", {}).get("id", ""))
        if CHANNEL_ID and chat_id != CHANNEL_ID:
            continue

        msg_id = post.get("message_id")
        caption = (post.get("caption") or post.get("text") or "").strip()

        # Skip short test greetings like Hi/Hello without files
        if not caption or (len(caption) < 6 and "photo" not in post and "document" not in post):
            continue

        media_type = "Guide / Link"
        file_size = ""
        if "photo" in post:
            media_type = "ISP / Diagram Image"
            largest = post["photo"][-1]
            kb = round(largest.get("file_size", 0) / 1024, 1)
            file_size = f"{kb} KB" if kb else ""
        elif "document" in post:
            doc = post["document"]
            fname = doc.get("file_name", "File")
            ext = os.path.splitext(fname)[1].upper().replace(".", "") or "FILE"
            media_type = f"{ext} File"
            mb = round(doc.get("file_size", 0) / (1024 * 1024), 2)
            file_size = f"{mb} MB" if mb >= 1 else f"{round(doc.get('file_size', 0)/1024, 1)} KB"

        tg_link = f"https://t.me/{PUBLIC_USERNAME}/{msg_id}"
        existing = items_map.get(str(msg_id), {})
        final_link = existing.get("download_url") or shorten_url(tg_link)

        date_ts = post.get("edit_date") or post.get("date") or 0
        date_str = datetime.fromtimestamp(date_ts, tz=timezone.utc).strftime("%d %b %Y")

        items_map[str(msg_id)] = {
            "message_id": msg_id,
            "title": caption,
            "brand": detect_brand(caption),
            "category": detect_category(caption),
            "media_type": media_type,
            "file_size": file_size,
            "date": date_str,
            "telegram_url": tg_link,
            "download_url": final_link
        }

    sorted_items = sorted(items_map.values(), key=lambda x: int(x["message_id"]), reverse=True)
    db["last_update_id"] = max_uid
    db["updated_at"] = datetime.now(timezone.utc).strftime("%d %b %Y, %H:%M UTC")
    db["items"] = sorted_items

    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(db, f, indent=2, ensure_ascii=False)

    print(f"Synced {len(sorted_items)} items successfully.")

if __name__ == "__main__":
    main()
