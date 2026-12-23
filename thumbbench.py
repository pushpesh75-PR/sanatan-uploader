"""Benchmark: top YouTube thumbnails for gold-loan / finance queries -> thumbout/<name>/"""
import json, os, sys, urllib.request
from uploader import service, retry
name = sys.argv[1]; d = f"thumbout/{name}"; os.makedirs(d, exist_ok=True)
yt = service(); out = []; seen = set()
for q in ["गोल्ड लोन नीलामी", "gold loan auction hindi", "गोल्ड लोन सोना गिरा", "gold price fall gold loan", "गोल्ड लोन", "finance explained hindi story"]:
    try:
        r = retry(lambda: yt.search().list(part="snippet", q=q, type="video", order="relevance", regionCode="IN", relevanceLanguage="hi", videoDuration="medium", maxResults=25).execute())
        ids = [i["id"]["videoId"] for i in r["items"]]
        v = retry(lambda: yt.videos().list(part="snippet,statistics", id=",".join(ids)).execute())["items"]
        v.sort(key=lambda x: -int(x["statistics"].get("viewCount", 0)))
        n = 0
        for x in v:
            if x["id"] in seen or n >= 8: continue
            seen.add(x["id"]); n += 1
            t = x["snippet"]["thumbnails"]
            u = (t.get("maxres") or t.get("high"))["url"]
            urllib.request.urlretrieve(u, f"{d}/{x['id']}.jpg")
            out.append({"id": x["id"], "q": q, "views": int(x["statistics"].get("viewCount", 0)), "date": x["snippet"]["publishedAt"][:10], "ch": x["snippet"]["channelTitle"], "t": x["snippet"]["title"]})
    except Exception as e:
        print("ERR", q, str(e)[:200])
json.dump(out, open(f"{d}/list.json", "w"), ensure_ascii=False, indent=1); print(len(out))
