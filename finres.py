"""Topic research (read-only, public data): top rupee-fall videos + thumbnails."""
import json, os, sys, datetime, urllib.request
from uploader import service, retry
name = sys.argv[1]; d = f"finout/{name}"; os.makedirs(d + "/th", exist_ok=True)
yt = service(); out = {"videos": [], "errors": []}; ids = {}
Q = ["रुपया क्यों गिर रहा है", "rupee vs dollar animation hindi", "महंगाई क्यों बढ़ रही है cartoon", "economy explained hindi animation", "rupee fall explained hindi", "dollar vs rupee hindi", "rupee record low", "डॉलर रुपया"]
since = (datetime.datetime.utcnow() - datetime.timedelta(days=270)).strftime("%Y-%m-%dT%H:%M:%SZ")
for q in Q:
    try:
        r = retry(lambda: yt.search().list(part="snippet", q=q, regionCode="IN", type="video", order="viewCount", publishedAfter=since, videoDuration="medium", maxResults=25).execute())
        for i in r.get("items", []): ids.setdefault(i["id"]["videoId"], q)
    except Exception as e: out["errors"].append(f"{q}: {e}"[:200])
L = list(ids)
for k in range(0, len(L), 50):
    r = retry(lambda: yt.videos().list(part="snippet,statistics,contentDetails", id=",".join(L[k:k+50])).execute())
    for a in r.get("items", []):
        s = a["snippet"]
        out["videos"].append({"id": a["id"], "q": ids[a["id"]], "title": s["title"], "channel": s["channelTitle"], "cid": s["channelId"], "date": s["publishedAt"][:10],
            "views": int(a["statistics"].get("viewCount", 0)), "dur": a["contentDetails"]["duration"], "tags": s.get("tags", [])[:20], "desc": s.get("description", "")[:600],
            "thumb": (s["thumbnails"].get("maxres") or s["thumbnails"].get("high") or s["thumbnails"]["default"])["url"]})
out["videos"].sort(key=lambda v: -v["views"])
C = list({v["cid"] for v in out["videos"][:40]})
r = retry(lambda: yt.channels().list(part="statistics", id=",".join(C[:50])).execute())
subs = {c["id"]: int(c["statistics"].get("subscriberCount", 0)) for c in r.get("items", [])}
for n, v in enumerate(out["videos"]):
    v["subs"] = subs.get(v["cid"])
    if n < 48:
        try: open(f"{d}/th/{n:02d}.jpg", "wb").write(urllib.request.urlopen(v["thumb"], timeout=20).read())
        except Exception as e: out["errors"].append(str(e)[:100])
json.dump(out, open(d + "/research.json", "w"), ensure_ascii=False, indent=1)
print(len(out["videos"]), out["errors"])
