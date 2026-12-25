import json, os, sys, time, datetime, urllib.request, urllib.parse
from uploader import service, retry
name = sys.argv[1]; d = f"finout/{name}"; os.makedirs(d, exist_ok=True)
out = {"suggest": {}, "videos": [], "errors": []}
seeds = ["apk", "apk file", "apk scam", "apk fraud", "apk file se", "mobile hack", "whatsapp scam", "whatsapp apk", "new year scam",
         "happy new year", "happy new year link", "new year 2027", "online fraud", "cyber fraud", "cyber crime", "bank fraud", "otp fraud",
         "साइबर फ्रॉड", "मोबाइल हैक", "ऑनलाइन ठगी", "नया साल 2027", "1930", "rbi new rule", "scam alert"]
for s in seeds:
    for hl in ("hi", "en"):
        try:
            u = "https://suggestqueries.google.com/complete/search?" + urllib.parse.urlencode({"client": "firefox", "ds": "yt", "hl": hl, "gl": "IN", "q": s})
            raw = urllib.request.urlopen(u, timeout=15).read()
            out["suggest"][f"{s}|{hl}"] = json.loads(raw.decode("utf-8", "ignore"))[1]
        except Exception as e:
            out["errors"].append(f"suggest {s}: {e}"[:160])
        time.sleep(0.2)
yt = service()
seen = {}
for q, days in [("apk file scam", 30), ("apk fraud whatsapp", 30), ("new year scam", 30), ("cyber fraud hindi", 30), ("mobile hack apk", 30),
                ("online fraud se kaise bache", 90), ("happy new year apk scam", 400), ("साइबर ठगी APK", 60)]:
    try:
        since = (datetime.datetime.utcnow() - datetime.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
        r = retry(lambda: yt.search().list(part="snippet", q=q, type="video", order="viewCount", publishedAfter=since,
                                           regionCode="IN", relevanceLanguage="hi", maxResults=25).execute())
        ids = [i["id"]["videoId"] for i in r.get("items", []) if i["id"]["videoId"] not in seen]
        if not ids: continue
        vs = retry(lambda: yt.videos().list(part="snippet,statistics,contentDetails", id=",".join(ids)).execute()).get("items", [])
        chs = retry(lambda: yt.channels().list(part="statistics", id=",".join({v["snippet"]["channelId"] for v in vs})).execute()).get("items", [])
        subs = {c["id"]: int(c["statistics"].get("subscriberCount", 0)) for c in chs}
        for v in vs:
            sn = v["snippet"]
            seen[v["id"]] = 1
            out["videos"].append({"q": q, "id": v["id"], "title": sn["title"], "channel": sn["channelTitle"], "subs": subs.get(sn["channelId"]),
                                  "published": sn["publishedAt"], "views": int(v["statistics"].get("viewCount", 0)), "dur": v["contentDetails"]["duration"],
                                  "tags": sn.get("tags", [])[:25], "desc": sn.get("description", "")[:500]})
    except Exception as e:
        out["errors"].append(f"search {q}: {e}"[:200])
out["videos"].sort(key=lambda x: -x["views"])
json.dump(out, open(d + "/research.json", "w"), ensure_ascii=False, indent=1)
print(len(out["suggest"]), len(out["videos"]), out["errors"])
