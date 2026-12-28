"""Topic research (read-only, public data): autocomplete + last-7-days videos for next-topic choice."""
import json, os, sys, time, datetime, urllib.request, urllib.parse
from uploader import service, retry
name = sys.argv[1]; d = f"finout/{name}"; os.makedirs(d, exist_ok=True)
out = {"suggest": {}, "videos": [], "errors": []}
for s in ["whatsapp band", "whatsapp sim binding", "sim binding", "1 january whatsapp", "whatsapp new rule", "व्हाट्सएप बंद", "सिम बाइंडिंग", "8th pay commission", "gold price 2027", "digital arrest", "udgam unclaimed money", "lpg 1 january"]:
    try:
        u = "https://suggestqueries.google.com/complete/search?" + urllib.parse.urlencode({"client": "firefox", "ds": "yt", "hl": "hi", "gl": "IN", "q": s})
        out["suggest"][s] = json.loads(urllib.request.urlopen(u, timeout=15).read().decode("utf-8", "ignore"))[1]
    except Exception as e:
        out["errors"].append(f"suggest {s}: {e}"[:160])
    time.sleep(0.3)
yt = service()
since = (datetime.datetime.utcnow() - datetime.timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ")
seen = set()
for topic, q in [("wa", "whatsapp band 1 january sim binding"), ("wa", "sim binding kya hai"), ("wa", "whatsapp new rule 2027"), ("pay", "8th pay commission latest news"), ("gold", "सोना 2027 भाव"), ("lost", "unclaimed money rbi udgam"), ("lpg", "1 january 2027 new rules")]:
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
