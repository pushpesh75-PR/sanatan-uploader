"""Topic research (read-only, public data): autocomplete + last-7-days videos for next-topic choice."""
import json, os, sys, time, datetime, urllib.request, urllib.parse
from uploader import service, retry
name = sys.argv[1]; d = f"finout/{name}"; os.makedirs(d, exist_ok=True)
out = {"suggest": {}, "videos": [], "errors": []}
for s in ["1 january 2027", "january 2027 se mehanga", "kya kya mehnga", "mehangai kyu badh rahi", "mehngai", "inflation kya hota hai", "8th pay commission", "repo rate", "gold rate kyu", "new rules 2027", "tv ac price hike", "car price hike 2027"]:
    try:
        u = "https://suggestqueries.google.com/complete/search?" + urllib.parse.urlencode({"client": "firefox", "ds": "yt", "hl": "hi", "gl": "IN", "q": s})
        out["suggest"][s] = json.loads(urllib.request.urlopen(u, timeout=15).read().decode("utf-8", "ignore"))[1]
    except Exception as e:
        out["errors"].append(f"suggest {s}: {e}"[:160])
    time.sleep(0.3)
yt = service()
since = (datetime.datetime.utcnow() - datetime.timedelta(days=45)).strftime("%Y-%m-%dT%H:%M:%SZ")
seen = set()
for topic, q in [("price", "1 january 2027 se kya kya mehnga"), ("price", "महंगाई 2027 क्या महंगा होगा"), ("infl", "mehangai kyu badhti hai explained hindi"), ("infl", "inflation explained cartoon hindi"), ("pay", "8th pay commission salary latest"), ("repo", "repo rate EMI badhegi 2026"), ("gold", "gold rate crash December 2026"), ("rules", "new rules from 1 january 2027")]:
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
