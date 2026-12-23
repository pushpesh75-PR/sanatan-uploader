"""Channel research (read-only, public data). usage: python finres.py <name> -> finout/<name>/research.json"""
import json, os, sys, time, datetime, urllib.request, urllib.parse
from uploader import service, retry
name = sys.argv[1]
out = {"generated": datetime.datetime.utcnow().isoformat(), "suggest": {}, "namecheck": {}, "handles": {}, "channels": [], "videos": [], "errors": []}
KW = ["finance news","finance news hindi","finance news today","business news","business news hindi","business news today","economy news","economy news hindi","money news","bank news","bank news today","rbi news","finance explained","finance explained in hindi","news explained","पैसे की खबर","बैंक की खबर","बिजनेस न्यूज़","financial news india","personal finance hindi"]
for s in KW:
    for hl in ("en","hi"):
        try:
            u = "https://suggestqueries.google.com/complete/search?" + urllib.parse.urlencode({"client": "firefox", "ds": "yt", "hl": hl, "gl": "IN", "q": s})
            out["suggest"][hl+":"+s] = json.loads(urllib.request.urlopen(u, timeout=15).read().decode("utf-8", "ignore"))[1]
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
since30 = (datetime.datetime.utcnow() - datetime.timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ")
out["reach"] = {}
for q in KW:
    try:
        r = search(q, type="video", publishedAfter=since30, n=50)
        x = retry(lambda: yt.videos().list(part="snippet,statistics", id=",".join(i["id"]["videoId"] for i in r)).execute()).get("items", [])
        v = sorted(int(a["statistics"].get("viewCount", 0)) for a in x)
        out["reach"][q] = {"n": len(v), "total": sum(v), "median": v[len(v)//2] if v else 0,
            "videos": [{"title": a["snippet"]["title"], "channel": a["snippet"]["channelTitle"], "views": int(a["statistics"].get("viewCount", 0)), "tags": a["snippet"].get("tags", [])[:15]} for a in x]}
    except Exception as e:
        out["errors"].append(f"r {q}: {e}"[:160])
d = f"finout/{name}"; os.makedirs(d, exist_ok=True)
json.dump(out, open(d + "/research.json", "w"), ensure_ascii=False, indent=1)
print(len(out["suggest"]), "suggest", len(out["reach"]), "reach", out["errors"])
