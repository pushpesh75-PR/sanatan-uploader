"""Publish-time study of Indian Hindi finance videos (read-only public data)."""
import json, os, re, sys, datetime as dt, statistics as st
from uploader import service, retry
name = sys.argv[1]; yt = service(); errors = []
Q = ["paisa kaise bachaye", "loan kaise le", "share market hindi", "personal finance hindi", "fraud se kaise bache", "cyber fraud hindi",
     "बैंक का नया नियम", "महंगाई क्यों बढ़ रही है", "सोना चांदी भाव क्यों", "finance explained hindi animation", "money story hindi cartoon",
     "EMI credit card hindi", "post office scheme hindi", "UPI new rules hindi", "online fraud alert hindi", "mutual fund SIP hindi"]
ch = set()
for q in Q:
    for order in ("relevance", "viewCount"):
        try:
            r = retry(lambda: yt.search().list(part="snippet", q=q, type="video", order=order, regionCode="IN", relevanceLanguage="hi",
                                               publishedAfter="2026-01-01T00:00:00Z", maxResults=50).execute())
            ch.update(i["snippet"]["channelId"] for i in r["items"])
        except Exception as e: errors.append(f"search {q}: {e}"[:200])
ch = sorted(ch); info = {}
for i in range(0, len(ch), 50):
    for c in retry(lambda: yt.channels().list(part="snippet,statistics,contentDetails", id=",".join(ch[i:i+50])).execute()).get("items", []):
        info[c["id"]] = {"title": c["snippet"]["title"], "subs": int(c["statistics"].get("subscriberCount", 0)),
                         "up": c["contentDetails"]["relatedPlaylists"]["uploads"], "country": c["snippet"].get("country", "")}
keep = {k: v for k, v in info.items() if v["subs"] >= 1000 and v["country"] in ("", "IN")}
rows = []
for cid, c in keep.items():
    ids, tok = [], None
    try:
        for _ in range(4):
            r = retry(lambda: yt.playlistItems().list(part="contentDetails", playlistId=c["up"], maxResults=50, pageToken=tok).execute())
            ids += [x["contentDetails"]["videoId"] for x in r["items"]]; tok = r.get("nextPageToken")
            if not tok: break
        for i in range(0, len(ids), 50):
            for v in retry(lambda: yt.videos().list(part="snippet,statistics,contentDetails", id=",".join(ids[i:i+50])).execute()).get("items", []):
                m = re.match(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", v["contentDetails"].get("duration", "PT0S"))
                d, h, mi, s = (int(x or 0) for x in m.groups())
                rows.append({"c": cid, "id": v["id"], "p": v["snippet"]["publishedAt"], "v": int(v["statistics"].get("viewCount", 0)),
                             "s": d*86400+h*3600+mi*60+s, "t": v["snippet"]["title"][:90], "subs": c["subs"]})
    except Exception as e: errors.append(f"ch {cid}: {e}"[:200])
os.makedirs(f"finout/{name}", exist_ok=True)
json.dump({"channels": keep, "rows": rows, "errors": errors[:40], "generated": dt.datetime.utcnow().isoformat()},
          open(f"finout/{name}/research.json", "w"), ensure_ascii=False)
print(len(keep), "channels", len(rows), "videos", len(errors), "errors")
