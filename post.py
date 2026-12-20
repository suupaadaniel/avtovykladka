#!/usr/bin/env python3
"""Публикует один следующий рилс из schedule.csv, если его время уже наступило."""
import csv, datetime as dt, json, os, sys, time, urllib.parse, urllib.request

TOKEN = os.environ["IG_TOKEN"].strip()
IG_USER_ID = "17841480000477514"  # dani_elespe
# Ключ Instagram Login (IGAA...) -> graph.instagram.com, ключ Meta (EAA...) -> graph.facebook.com
API = "https://graph.instagram.com/v23.0" if TOKEN.startswith("IG") else "https://graph.facebook.com/v23.0"
PAGES = os.environ["PAGES_URL"].rstrip("/")
DRY = os.environ.get("DRY_RUN") == "1"  # тест: проверить ключ и видео, не публикуя

def call(method, path, **params):
    params["access_token"] = TOKEN
    data = urllib.parse.urlencode(params).encode()
    url = f"{API}{path}"
    if method == "GET":
        req = urllib.request.Request(url + "?" + data.decode())
    else:
        req = urllib.request.Request(url, data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"Ошибка API {e.code}: {e.read().decode()[:500]}")

posted = set(open("posted.txt").read().split())
now = dt.datetime.now(dt.timezone.utc)
due = [r for r in csv.DictReader(open("schedule.csv"))
       if r["file"] not in posted and (DRY or dt.datetime.fromisoformat(r["time"]) <= now)]
if not due:
    print("Нечего публиковать сейчас"); sys.exit(0)
item = due[0]
caption = open("caption.txt", encoding="utf-8").read().strip()
video_url = f"{PAGES}/videos/{item['file']}"
uid = IG_USER_ID
print(f"Ролик: {item['file']} -> {video_url}")
c = call("POST", f"/{uid}/media", media_type="REELS", video_url=video_url,
         caption=caption, share_to_feed="true")
cid = c["id"]
for _ in range(60):
    st = call("GET", f"/{cid}", fields="status_code,status").get("status_code")
    print("Статус обработки:", st)
    if st == "FINISHED": break
    if st in ("ERROR", "EXPIRED"): sys.exit(f"Instagram не принял видео: {st}")
    time.sleep(10)
else:
    sys.exit("Instagram слишком долго обрабатывает видео")
if DRY:
    print("ТЕСТ ПРОЙДЕН: ключ работает, Instagram принял видео. Публикация не выполнялась."); sys.exit(0)
res = call("POST", f"/{uid}/media_publish", creation_id=cid)
print("Опубликовано, id:", res.get("id"))
with open("posted.txt", "a") as f: f.write(item["file"] + "\n")
