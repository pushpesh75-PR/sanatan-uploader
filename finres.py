"""Finance topic research (read-only, public data): autocomplete + Trends + top YouTube videos/thumbnails.
usage: python finres.py <name>   -> finout/<name>/{research.json, thumbs/*.jpg}"""
import json, os, sys, time, datetime, urllib.request, urllib.parse
from uploader import service, retry
name = sys.argv[1]
out = {"generated": datetime.datetime.utcnow().isoformat(), "suggest": {}, "trends": {}, "videos": [], "errors": []}
SEEDS = ["गोल्ड लोन", "गोल्ड लोन नीलामी", "सोना गिरा", "gold loan", "gold loan auction", "gold loan margin call",
         "gold loan kya hai", "सोने का भाव", "gold price kyu gir raha hai", "gold loan notice", "gold loan nilami",
         "home loan emi", "repo rate", "fd rates", "itr 31 december"]
for s in SEEDS:
    for lang in ("hi", "en"):
        try:
            u = "https://suggestqueries.google.com/complete/search?" + urllib.parse.urlencode(
                {"client": "firefox", "ds": "yt", "hl": lang, "gl": "IN", "q": s})
            out["suggest"][f"{lang}|{s}"] = json.loads(urllib.request.urlopen(u, timeout=15).read().decode("utf-8", "ignore"))[1]
        except Exception as e:
            out["errors"].append(f"suggest {s}: {e}"[:160])
        time.sleep(0.3)
try:
    from pytrends.request import TrendReq
    pt = TrendReq(hl="hi-IN", tz=330)
    for g in (["gold loan", "gold loan auction", "gold price", "home loan emi", "fd rates"],
              ["गोल्ड लोन", "सोने का भाव", "gold loan notice", "repo rate", "gold rate today"]):
        for gprop in ("youtube", ""):
            try:
                pt.build_payload(g, timeframe="today 3-m", geo="IN", gprop=gprop)
                df = pt.interest_over_time()
                out["trends"][f"{gprop or 'web'}|{','.join(g)}"] = {"dates": [str(d.date()) for d in df.index],
                                                                   **{k: [int(x) for x in df[k]] for k in g}}
            except Exception as e:
                out["errors"].append(f"trends {g} {gprop}: {e}"[:160])
            time.sleep(8)
except Exception as e:
    out["errors"].append(f"pytrends: {e}"[:160])
yt = service()
since = (datetime.datetime.utcnow() - datetime.timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ")
seen = set()
for q in ["गोल्ड लोन नीलामी", "gold loan auction", "सोना गिरा गोल्ड लोन", "gold loan margin call notice", "gold price crash india"]:
    try:
        r = retry(lambda: yt.search().list(part="snippet", q=q, type="video", order="viewCount", publishedAfter=since,
                                           regionCode="IN", maxResults=10).execute())
        ids = [i["id"]["videoId"] for i in r.get("items", []) if i["id"]["videoId"] not in seen]
        seen.update(ids)
        if not ids: continue
        for v in retry(lambda: yt.videos().list(part="snippet,statistics,contentDetails", id=",".join(ids)).execute()).get("items", []):
            out["videos"].append({"q": q, "id": v["id"], "title": v["snippet"]["title"], "channel": v["snippet"]["channelTitle"],
                                  "published": v["snippet"]["publishedAt"], "views": int(v["statistics"].get("viewCount", 0)),
                                  "dur": v["contentDetails"]["duration"], "tags": v["snippet"].get("tags", [])[:15]})
    except Exception as e:
        out["errors"].append(f"search {q}: {e}"[:160])
out["videos"].sort(key=lambda x: -x["views"])
d = f"finout/{name}"; os.makedirs(d + "/thumbs", exist_ok=True)
for v in out["videos"][:15]:
    for qn in ("maxresdefault", "hqdefault"):
        try:
            open(f"{d}/thumbs/{v['id']}.jpg", "wb").write(urllib.request.urlopen(f"https://i.ytimg.com/vi/{v['id']}/{qn}.jpg", timeout=20).read()); break
        except Exception: pass
json.dump(out, open(d + "/research.json", "w"), ensure_ascii=False, indent=1)
print(len(out["suggest"]), "suggest", len(out["trends"]), "trends", len(out["videos"]), "videos", out["errors"])
