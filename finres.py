"""Metadata research round 2 (read-only): missing queries, sibling video, competitor titles and views."""
import json, os, sys, urllib.request, urllib.parse
from uploader import service, retry
d = f"finout/{sys.argv[1]}"; os.makedirs(d, exist_ok=True)
out = {"auto": {}, "sibling": None, "competitors": {}, "errors": []}
for hl in ("hi", "en"):
    for s in ["new year 2027 bhajan", "naya saal 2027 bhajan", "नए साल का भजन 2027", "नया साल भजन", "new year bhajan 20", "ganga bhajan", "saraswati bhajan"]:
        try:
            u = f"https://suggestqueries.google.com/complete/search?client=firefox&ds=yt&gl=IN&hl={hl}&q=" + urllib.parse.quote(s)
            r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=20)
            out["auto"][f"{hl}:{s}"] = json.loads(r.read().decode(r.headers.get_content_charset() or "utf-8"))[1]
        except Exception as e: out["errors"].append(f"{s}: {e}"[:150])
try:
    yt = service()
    v = retry(lambda: yt.videos().list(part="snippet,statistics", id="dBos1g3R_sU").execute())["items"][0]
    out["sibling"] = {"title": v["snippet"]["title"], "tags": v["snippet"].get("tags", []), "desc": v["snippet"]["description"], "stats": v["statistics"]}
    for q in ["new year bhajan 2027", "नए साल का भजन 2027"]:
        ids = [i["id"]["videoId"] for i in retry(lambda: yt.search().list(part="id", q=q, type="video", regionCode="IN", relevanceLanguage="hi", maxResults=15).execute())["items"]]
        out["competitors"][q] = [{"id": a["id"], "title": a["snippet"]["title"], "channel": a["snippet"]["channelTitle"], "date": a["snippet"]["publishedAt"][:10], "views": int(a["statistics"].get("viewCount", 0))}
            for a in retry(lambda: yt.videos().list(part="snippet,statistics", id=",".join(ids)).execute())["items"]]
except Exception as e: out["errors"].append(f"api: {e}"[:200])
json.dump(out, open(d + "/research2.json", "w"), ensure_ascii=False, indent=1)
print(out["errors"])
