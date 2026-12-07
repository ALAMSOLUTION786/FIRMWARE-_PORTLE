import os
import json
import re
import html
import requests
from datetime import datetime, timezone

BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
CHANNEL_ID = os.environ.get("TELEGRAM_CHANNEL_ID", "").strip()
SHORTENER_KEY = os.environ.get("SHORTENER_API_KEY", "").strip()
PUBLIC_USERNAME = "alamsolutions_firmware"
SITE_URL = "https://firmware--portle.mdishteyaquealam8.workers.dev"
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
    ("Qualcomm / MediaTek / SPD", ["qualcomm", "quallcom", "qdloader", "9008", "mtk", "mediatek", "spd", "unisoc"]),
    ("Universal eMMC / UFS / BGA", ["bga", "emmc", "ufs", "isp", "pinout", "ic "]),
]

CATEGORY_RULES = [
    ("Tools & Drivers", ["tool", "driver", "exe", "bypass", "unlock", "qdloader", "9008", "setup"]),
    ("ISP Pinout & Hardware", ["isp", "pinout", "bga", "ball", "voltage", "signal", "sub board", "modification", "jumper", "schematic", "track"]),
    ("Dead Boot / eMMC-UFS Dump", ["dump", "dead boot", "security", "nvram", "qcn", "eng firmware"]),
    ("Stock ROM / Flash File", ["flash file", "stock rom", "firmware", "pac", "scatter", "ofp", "ops"]),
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

def generate_ai_guide(title, brand, category):
    t = " " + title.lower() + " "
    if category == "ISP Pinout & Hardware":
        steps = [
            "Motherboard se battery flex aur charging strip pehle disconnect karein.",
            "0.01mm–0.02mm insulated jumper wire se CLK, CMD, DATA0 (ya UFS TX/RX) points ko carefully solder karein.",
            "VCC (2.8V/3.3V) aur VCCQ (1.8V) ke liye ya toh box internal power use karein ya USB cable connect karein.",
            "UFI Box, EasyJTAG Plus, ya Medusa Pro mein 'Identify eMMC/UFS' par click karke health aur partitions read karein."
        ]
        risks = [
            "High Heat Risk: CLK ya CMD track par zyada der iron rakhne se pad ukhadd sakta hai (temp 300°C–320°C rakhein).",
            "Data Loss Risk: Koi bhi write/erase operation karne se pehle Security partitions (EFS, NVRAM, NVDATA, Persist) ka backup zaroor lein."
        ]
    elif "driver" in t or "qdloader" in t or "9008" in t:
        steps = [
            "Downloaded ZIP file ko extract karein aur Antivirus ko temporarily pause karein.",
            "Windows mein 'Setup.exe' ko Right-Click karke 'Run as Administrator' se install karein.",
            "Installation poora hone ke baad PC ko ek baar Restart karein.",
            "Phone ko EDL / Boot mode mein connect karke Device Manager mein 'Ports (COM & LPT)' check karein."
        ]
        risks = [
            "Driver Signature Issue: Windows 10/11 mein agar yellow exclamation mark aaye toh 'Disable Driver Signature Enforcement' mode mein boot karein.",
            "Fake Source Warning: Sirf verified setup run karein; unknown executable files system ko nuksan pahuncha sakti hain."
        ]
    elif "samsung" in brand.lower() or "odin" in t:
        steps = [
            "Latest Odin Flash Tool aur Samsung USB Drivers PC mein install karein.",
            "Extracted firmware se BL, AP, CP, aur CSC files ko unke matching slots mein load karein.",
            "Phone ko Download Mode (Volume Up + Volume Down + USB Cable) mein connect karein.",
            "Odin mein 'ID:COM' blue hone par 'Start' dabayein aur 'PASS!' likhne tak cable na nikalein."
        ]
        risks = [
            "Binary / SW Rev Check Fail: Phone ke current Binary (U1, U2, U3...) se lower binary firmware flash karne par error aayega.",
            "FRP / KG Lock Risk: Flashing se pehle Google Account aur OEM/KG status check kar lein, warna phone FRP par atak sakta hai."
        ]
    elif "qualcomm" in t or "9008" in t or "qfil" in t or "ofp" in t:
        steps = [
            "Qualcomm HS-USB QDLoader 9008 driver install karke QFIL ya unlocked flash tool kholein.",
            "Flat Build select karke 'prog_firehose_ddr.elf/.mbn' programmer file choose karein.",
            "'Load XML' par click karke 'rawprogram0.xml' aur 'patch0.xml' select karein.",
            "Phone ko Test Point (EDL 9008) se connect karke 'Download' par click karein."
        ]
        risks = [
            "Wrong Firehose Risk: Galat CPU/variant ka loader file use karne se 'Sahara Fail' ya dead boot ho sakta hai.",
            "IMEI / Baseband Risk: 'Format All + Download' kabhi na karein; pehle QCN aur modemst1/modemst2 ka backup lein."
        ]
    elif "mtk" in t or "mediatek" in t or "scatter" in t or "xiaomi" in brand.lower() or "vivo" in brand.lower() or "oppo" in brand.lower() or "realme" in brand.lower():
        steps = [
            "MTK USB VCOM Drivers install karein aur SP Flash Tool / Authorized Tool open karein.",
            "Scatter file (MTxxxx_Android_scatter.txt) ya firmware package load karein.",
            "Mode ko hamesha 'Download Only' par rakhein ('Format All + Download' bilkul select na karein).",
            "Download click karke phone ko Switch Off haalat mein Volume Up + Down daba kar USB connect karein."
        ]
        risks = [
            "NVRAM / IMEI Erase Risk: 'Format All + Download' karne se IMEI aur Baseband udd jayega.",
            "Preloader Dead Risk: Agar phone pehle se on hai toh flashing ke waqt 'Preloader' ko untick rakhna zyada safe hota hai."
        ]
    else:
        steps = [
            "File download karne ke baad archive ko WinRAR ya 7-Zip se extract karein.",
            "Phone ka exact model number, build version, aur battery charge (kam se kam 50%) check karein.",
            "Appropriate flashing box/tool mein file load karke flashing/repair process start karein."
        ]
        risks = [
            "Compatibility Risk: Galat model ya region ki file flash karne se phone dead boot ya hang on logo ho sakta hai.",
            "Backup Mandatory: Kisi bhi software ya hardware kaam se pehle customer ke important data aur security partitions ka backup zaroor lein."
        ]
    return {"steps": steps, "risks": risks}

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

def build_seo_pages(items):
    os.makedirs("files", exist_ok=True)
    sitemap_entries = [
        f"  <url><loc>{SITE_URL}/</loc><changefreq>hourly</changefreq><priority>1.0</priority></url>"
    ]

    for item in items:
        page_path = f"files/post-{item['message_id']}.html"
        page_url = f"{SITE_URL}/{page_path}"
        sitemap_entries.append(
            f"  <url><loc>{page_url}</loc><changefreq>weekly</changefreq><priority>0.85</priority></url>"
        )

        safe_title = html.escape(item["title"])
        safe_brand = html.escape(item["brand"])
        safe_cat = html.escape(item["category"])
        safe_dl = html.escape(item["download_url"])
        steps_html = "".join(f"<li>{html.escape(s)}</li>" for s in item["guide"]["steps"])
        risks_html = "".join(f"<li>{html.escape(r)}</li>" for r in item["guide"]["risks"])

        page_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{safe_title} - Download & Flashing Guide | BR Alam Solutions</title>
  <meta name="description" content="Download {safe_title} ({safe_brand} - {safe_cat}). Step-by-step flashing instructions and safety precautions by BR Alam Solutions." />
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #f1f5f9; color: #0f172a; margin: 0; padding: 0; }}
    header {{ background: #0f172a; color: #fff; padding: 18px 16px; text-align: center; border-bottom: 3px solid #0284c7; }}
    header a {{ color: #38bdf8; text-decoration: none; font-weight: 800; font-size: 20px; }}
    .wrap {{ max-width: 820px; margin: 22px auto; padding: 0 14px; }}
    .box {{ background: #fff; border: 1px solid #cbd5e1; border-radius: 12px; padding: 20px; margin-bottom: 18px; }}
    .badge {{ display: inline-block; background: #e0f2fe; color: #0369a1; font-size: 12px; font-weight: 700; padding: 4px 10px; border-radius: 6px; margin-right: 6px; }}
    h1 {{ font-size: 22px; margin: 12px 0; line-height: 1.4; }}
    .meta {{ color: #64748b; font-size: 13px; margin-bottom: 18px; }}
    .btn {{ display: inline-block; background: #0284c7; color: #fff; text-decoration: none; font-weight: 700; padding: 12px 22px; border-radius: 8px; }}
    h2 {{ font-size: 17px; margin-bottom: 10px; color: #0f172a; }}
    ol, ul {{ padding-left: 20px; line-height: 1.65; font-size: 14px; }}
    .risk-box {{ background: #fef2f2; border: 1px solid #fecaca; border-radius: 12px; padding: 18px; color: #991b1b; }}
    .risk-box h2 {{ color: #b91c1c; }}
  </style>
</head>
<body>
  <header><a href="../index.html">← BR ALAM SOLUTIONS PORTAL</a></header>
  <div class="wrap">
    <div class="box">
      <span class="badge">{safe_brand}</span>
      <span class="badge">{safe_cat}</span>
      <h1>{safe_title}</h1>
      <div class="meta">Updated: {html.escape(item['date'])} • Type: {html.escape(item['media_type'])} {('• Size: ' + html.escape(item['file_size'])) if item['file_size'] else ''}</div>
      <a class="btn" href="{safe_dl}" target="_blank" rel="noopener">Download File / View Post →</a>
    </div>
    <div class="box">
      <h2>How to Use / Flashing Guide</h2>
      <ol>{steps_html}</ol>
    </div>
    <div class="risk-box">
      <h2>⚠️ Important Risk & Safety Precautions</h2>
      <ul>{risks_html}</ul>
    </div>
  </div>
</body>
</html>"""
        with open(page_path, "w", encoding="utf-8") as pf:
            pf.write(page_html)

    with open("robots.txt", "w", encoding="utf-8") as rf:
        rf.write(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n")

    sitemap_xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(sitemap_entries) + "\n</urlset>\n"
    with open("sitemap.xml", "w", encoding="utf-8") as sf:
        sf.write(sitemap_xml)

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
        raw_text = (post.get("caption") or post.get("text") or "").strip()

        if not raw_text or (len(raw_text) < 6 and "photo" not in post and "document" not in post):
            continue

        url_match = re.search(r'(https?://[^\s]+)', raw_text)
        ext_link = url_match.group(1) if url_match else ""
        clean_title = re.sub(r'https?://[^\s]+', '', raw_text).strip() or raw_text

        media_type = "Direct Link" if ext_link else "Guide / Post"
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
        target_link = ext_link if ext_link else tg_link
        existing = items_map.get(str(msg_id), {})
        final_link = existing.get("download_url") if existing.get("raw_target") == target_link else shorten_url(target_link)

        date_ts = post.get("edit_date") or post.get("date") or 0
        date_str = datetime.fromtimestamp(date_ts, tz=timezone.utc).strftime("%d %b %Y")
        brand = detect_brand(clean_title)
        category = detect_category(clean_title)

        items_map[str(msg_id)] = {
            "message_id": msg_id,
            "title": clean_title,
            "brand": brand,
            "category": category,
            "media_type": media_type,
            "file_size": file_size,
            "date": date_str,
            "telegram_url": tg_link,
            "raw_target": target_link,
            "download_url": final_link,
            "seo_page": f"files/post-{msg_id}.html",
            "guide": generate_ai_guide(clean_title, brand, category)
        }

    # Backfill guide/seo_page for older items already in database.json
    for item in items_map.values():
        if "guide" not in item:
            item["guide"] = generate_ai_guide(item["title"], item["brand"], item["category"])
        if "seo_page" not in item:
            item["seo_page"] = f"files/post-{item['message_id']}.html"

    sorted_items = sorted(items_map.values(), key=lambda x: int(x["message_id"]), reverse=True)
    db["last_update_id"] = max_uid
    db["updated_at"] = datetime.now(timezone.utc).strftime("%d %b %Y, %H:%M UTC")
    db["items"] = sorted_items

    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(db, f, indent=2, ensure_ascii=False)

    build_seo_pages(sorted_items)
    print(f"Synced {len(sorted_items)} items + SEO pages successfully.")

if __name__ == "__main__":
    main()
    
