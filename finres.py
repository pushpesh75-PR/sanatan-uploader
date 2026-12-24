"""Metadata research (read-only public data): YouTube autocomplete + last-30-days top videos."""
import json, os, sys, datetime, urllib.request, urllib.parse
from uploader import service, retry
name = sys.argv[1]; d = f"finout/{name}"; os.makedirs(d, exist_ok=True)
out = {"auto": {}, "videos": [], "errors": []}
S = ["रुपया","रुपया क्यों","rupee","rupee vs","rupee fall","dollar vs rupee","डॉलर","रुपया गिर","महंगाई","emi","home loan emi","home loan interest","repo rate","rupee vs dollar hindi"]
for s in S:
    for hl in ("hi", "en"):
        try:
            u = "https://suggestqueries.google.com/complete/search?client=firefox&ds=yt&gl=IN&hl=%s&q=%s" % (hl, urllib.parse.quote(s))
            r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=20)
            out["auto"][f"{s}|{hl}"] = json.loads(r.read().decode(r.headers.get_content_charset() or "utf-8"))[1]
        except Exception as e: out["errors"].append(f"{s}: {e}"[:150])
yt = service(); ids = {}
since = (datetime.datetime.utcnow() - datetime.timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ")
for q in ["रुपया क्यों गिर रहा है","rupee vs dollar","rupee fall explained hindi","home loan emi repo rate hindi","महंगाई डॉलर रुपया","dollar rupee shorts hindi"]:
    try:
        r = retry(lambda: yt.search().list(part="snippet", q=q, regionCode="IN", type="video", order="viewCount", publishedAfter=since, maxResults=25).execute())
        for i in r.get("items", []): ids.setdefault(i["id"]["videoId"], q)
    except Exception as e: out["errors"].append(f"{q}: {e}"[:150])
L = list(ids)
for k in range(0, len(L), 50):
    r = retry(lambda: yt.videos().list(part="snippet,statistics,contentDetails", id=",".join(L[k:k+50])).execute())
    for a in r.get("items", []):
        s = a["snippet"]
        out["videos"].append({"id": a["id"], "q": ids[a["id"]], "title": s["title"], "channel": s["channelTitle"], "date": s["publishedAt"][:10], "views": int(a["statistics"].get("viewCount", 0)), "dur": a["contentDetails"]["duration"], "tags": s.get("tags", [])[:25], "desc": s.get("description", "")[:900]})
out["videos"].sort(key=lambda v: -v["views"])
json.dump(out, open(d + "/research.json", "w"), ensure_ascii=False, indent=1)
print(len(out["videos"]), out["errors"])
