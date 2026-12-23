"""Channel research (read-only, public data). usage: python finres.py <name> -> finout/<name>/research.json"""
import json, os, sys, time, datetime, urllib.request, urllib.parse
from uploader import service, retry
name = sys.argv[1]
out = {"generated": datetime.datetime.utcnow().isoformat(), "suggest": {}, "namecheck": {}, "handles": {}, "channels": [], "videos": [], "errors": []}
SEEDS = ["news explained in hindi", "business news explained", "finance news explained", "current affairs economy hindi", "news aasan bhasha mein", "पूरी खबर आसान भाषा में", "अर्थव्यवस्था समाचार", "business kahani", "case study hindi", "paisa news", "money news hindi", "बैंक का नया नियम आज से"]
for s in SEEDS:
    try:
        u = "https://suggestqueries.google.com/complete/search?" + urllib.parse.urlencode({"client": "firefox", "ds": "yt", "hl": "hi", "gl": "IN", "q": s})
        out["suggest"][s] = json.loads(urllib.request.urlopen(u, timeout=15).read().decode("utf-8", "ignore"))[1]
    except Exception as e:
        out["errors"].append(f"suggest {s}: {e}"[:160])
    time.sleep(0.3)
yt = service()
def chans(ids):
    if not ids: return []
    r = retry(lambda: yt.channels().list(part="snippet,statistics,brandingSettings", id=",".join(ids)).execute())
    return [{"id": c["id"], "title": c["snippet"]["title"], "handle": c["snippet"].get("customUrl"), "desc": c["snippet"].get("description", ""),
             "keywords": c.get("brandingSettings", {}).get("channel", {}).get("keywords", ""), "country": c["snippet"].get("country"),
             "created": c["snippet"]["publishedAt"], "subs": int(c["statistics"].get("subscriberCount", 0)),
             "views": int(c["statistics"].get("viewCount", 0)), "videos": int(c["statistics"].get("videoCount", 0))} for c in r.get("items", [])]
def search(q, **kw):
    return retry(lambda: yt.search().list(part="snippet", q=q, regionCode="IN", maxResults=kw.pop("n", 10), **kw).execute()).get("items", [])
ids = []; hits = {}; out["search"] = {}
since30 = (datetime.datetime.utcnow() - datetime.timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ")
for q in ["finance news hindi", "business news explained hindi", "economy news hindi", "पैसे की खबर आसान भाषा में", "news explained in hindi money", "बैंक की खबर", "आर्थिक खबर कहानी", "finance news explained animation hindi"]:
    try:
        r = search(q, type="video", publishedAfter=since30, relevanceLanguage="hi", n=25)
        v = [i["id"]["videoId"] for i in r]
        x = retry(lambda: yt.videos().list(part="snippet,statistics,contentDetails", id=",".join(v)).execute()).get("items", [])
        out["search"][q] = [{"title": a["snippet"]["title"], "ch": a["snippet"]["channelId"], "channel": a["snippet"]["channelTitle"], "views": int(a["statistics"].get("viewCount", 0)), "desc": a["snippet"].get("description", "")[:700], "tags": a["snippet"].get("tags", [])[:25]} for a in x]
        for a in x: hits[a["snippet"]["channelId"]] = hits.get(a["snippet"]["channelId"], 0) + 1
    except Exception as e:
        out["errors"].append(f"s {q}: {e}"[:160])
ids = sorted(hits, key=lambda k: -hits[k])[:100]
for k in range(0, len(ids), 50):
    out["channels"] += chans(ids[k:k+50])
for c in out["channels"]: c["hits"] = hits.get(c["id"], 0)
out["channels"].sort(key=lambda c: (-c["hits"], -c["subs"]))
d = f"finout/{name}"; os.makedirs(d, exist_ok=True)
json.dump(out, open(d + "/research.json", "w"), ensure_ascii=False, indent=1)
print(len(out["suggest"]), "suggest", len(out["channels"]), "channels", len(out["videos"]), "videos", out["errors"])
