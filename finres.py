import json, os, sys, time, datetime, urllib.request, urllib.parse
from uploader import service, retry
name = sys.argv[1]; d = f"finout/{name}"; os.makedirs(d, exist_ok=True)
out = {"suggest": {}, "videos": [], "errors": []}
seeds = ['rupee vs dollar', 'रुपया क्यों गिर रहा है', 'dollar rate', 'silver price', 'चांदी क्यों गिर रही है', 'chandi ka bhav', 'share market fall', 'शेयर बाजार क्यों गिर रहा है', 'sip', 'stock market crash', 'mahangai', 'महंगाई', 'shrinkflation', 'price hike 1 january', 'bank new rules', '1 january new rules', 'rbi new rules', 'bank new rules 2027', 'gold price', 'सोना सस्ता', 'sona ka bhav', 'gold rate today']
for s in seeds:
    for hl in ("hi", "en"):
        try:
            u = "https://suggestqueries.google.com/complete/search?" + urllib.parse.urlencode({"client": "firefox", "ds": "yt", "hl": hl, "gl": "IN", "q": s})
            raw = urllib.request.urlopen(u, timeout=15).read()
            out["suggest"][f"{s}|{hl}"] = json.loads(raw.decode("utf-8", "ignore"))[1]
        except Exception as e:
            out["errors"].append(f"suggest {s}: {e}"[:160])
        time.sleep(0.2)
yt = service()
seen = {}
for q, days in [('rupee vs dollar hindi', 14), ('silver price fall hindi', 14), ('share market crash hindi', 10), ('महंगाई shrinkflation', 30), ('bank new rules 1 january 2027', 30), ('gold price fall hindi', 14), ('1 january se naye niyam', 20)]:
    try:
        since = (datetime.datetime.utcnow() - datetime.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
        r = retry(lambda: yt.search().list(part="snippet", q=q, type="video", order="viewCount", publishedAfter=since,
                                           regionCode="IN", relevanceLanguage="hi", maxResults=25).execute())
        ids = [i["id"]["videoId"] for i in r.get("items", []) if i["id"]["videoId"] not in seen]
        if not ids: continue
        vs = retry(lambda: yt.videos().list(part="snippet,statistics,contentDetails", id=",".join(ids)).execute()).get("items", [])
        chs = retry(lambda: yt.channels().list(part="statistics", id=",".join({v["snippet"]["channelId"] for v in vs})).execute()).get("items", [])
        subs = {c["id"]: int(c["statistics"].get("subscriberCount", 0)) for c in chs}
        for v in vs:
            sn = v["snippet"]
            seen[v["id"]] = 1
            out["videos"].append({"q": q, "id": v["id"], "title": sn["title"], "channel": sn["channelTitle"], "subs": subs.get(sn["channelId"]),
                                  "published": sn["publishedAt"], "views": int(v["statistics"].get("viewCount", 0)), "dur": v["contentDetails"]["duration"],
                                  "tags": sn.get("tags", [])[:25], "desc": sn.get("description", "")[:500]})
    except Exception as e:
        out["errors"].append(f"search {q}: {e}"[:200])
out["videos"].sort(key=lambda x: -x["views"])
json.dump(out, open(d + "/research.json", "w"), ensure_ascii=False, indent=1)
print(len(out["suggest"]), len(out["videos"]), out["errors"])
