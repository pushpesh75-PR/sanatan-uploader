"""Topic research (read-only, public data): autocomplete + last-7-days videos for next-topic choice."""
import json, os, sys, time, datetime, urllib.request, urllib.parse
from uploader import service, retry
name = sys.argv[1]; d = f"finout/{name}"; os.makedirs(d, exist_ok=True)
out = {"suggest": {}, "videos": [], "errors": []}
for s in ["share market kya hota hai", "sensex kya hota hai", "nifty kya", "fii kya hota hai", "bond yield", "sip kya hai", "share market girne", "market crash sip", "share market crash today reason", "share market kyu girta hai"]:
    try:
        u = "https://suggestqueries.google.com/complete/search?" + urllib.parse.urlencode({"client": "firefox", "ds": "yt", "hl": "hi", "gl": "IN", "q": s})
        out["suggest"][s] = json.loads(urllib.request.urlopen(u, timeout=15).read().decode("utf-8", "ignore"))[1]
    except Exception as e:
        out["errors"].append(f"suggest {s}: {e}"[:160])
    time.sleep(0.3)
yt = service()
since = (datetime.datetime.utcnow() - datetime.timedelta(days=400)).strftime("%Y-%m-%dT%H:%M:%SZ")
seen = set()
for topic, q in [("why", "share market kyu girta hai explained"), ("why", "शेयर बाजार क्यों गिरता है"), ("anim", "share market crash animation hindi"),
                 ("anim", "share market explained cartoon hindi"), ("sip", "market crash me sip kya kare"), ("basic", "share market kya hota hai")]:
    try:
        r = retry(lambda: yt.search().list(part="snippet", q=q, type="video", order="viewCount", publishedAfter=since,
                                           regionCode="IN", relevanceLanguage="hi", maxResults=25).execute())
        ids = [i["id"]["videoId"] for i in r.get("items", []) if i["id"]["videoId"] not in seen]
        seen.update(ids)
        if not ids: continue
        vs = retry(lambda: yt.videos().list(part="snippet,statistics,contentDetails", id=",".join(ids)).execute()).get("items", [])
        chs = retry(lambda: yt.channels().list(part="statistics", id=",".join({v["snippet"]["channelId"] for v in vs})).execute()).get("items", [])
        subs = {c["id"]: int(c["statistics"].get("subscriberCount", 0)) for c in chs}
        for v in vs:
            sn = v["snippet"]
            out["videos"].append({"topic": topic, "id": v["id"], "title": sn["title"], "channel": sn["channelTitle"], "subs": subs.get(sn["channelId"]),
                                  "published": sn["publishedAt"], "views": int(v["statistics"].get("viewCount", 0)), "dur": v["contentDetails"]["duration"],
                                  "tags": sn.get("tags", [])[:25], "desc": sn.get("description", "")[:600]})
    except Exception as e:
        out["errors"].append(f"search {q}: {e}"[:160])
out["videos"].sort(key=lambda x: -x["views"])
json.dump(out, open(d + "/research.json", "w"), ensure_ascii=False, indent=1)
print(len(out["suggest"]), len(out["videos"]), out["errors"])
