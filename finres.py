"""Topic research (read-only public data): what finance topics get views in India right now."""
import json, os, sys, datetime, urllib.request, urllib.parse
from uploader import service, retry
name = sys.argv[1]; d = f"finout/{name}"; os.makedirs(d, exist_ok=True)
out = {"auto": {}, "videos": [], "errors": []}
for s in ["gold price","सोना","share market","बाजार क्यों गिर","rbi","emi","petrol","महंगाई","upi","income tax","gst","lpg","sip","bank","8th pay commission","epfo","silver","bitcoin","salary","loan"]:
    try:
        u = "https://suggestqueries.google.com/complete/search?client=firefox&ds=yt&gl=IN&hl=hi&q=" + urllib.parse.quote(s)
        r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=20)
        out["auto"][s] = json.loads(r.read().decode(r.headers.get_content_charset() or "utf-8"))[1]
    except Exception as e: out["errors"].append(f"{s}: {e}"[:150])
yt = service(); ids = {}
since = (datetime.datetime.utcnow() - datetime.timedelta(days=10)).strftime("%Y-%m-%dT%H:%M:%SZ")
for q in ["सोना चांदी भाव गिरावट","share market crash hindi","RBI repo rate EMI","महंगाई पेट्रोल गैस दाम","new rule 2027 bank UPI tax hindi","8th pay commission salary","finance explained hindi","economy explained hindi animation","पैसा बचत निवेश hindi"]:
    try:
        r = retry(lambda: yt.search().list(part="snippet", q=q, regionCode="IN", relevanceLanguage="hi", type="video", order="viewCount", publishedAfter=since, maxResults=25).execute())
        for i in r.get("items", []): ids.setdefault(i["id"]["videoId"], q)
    except Exception as e: out["errors"].append(f"{q}: {e}"[:150])
L = list(ids)
for k in range(0, len(L), 50):
    r = retry(lambda: yt.videos().list(part="snippet,statistics,contentDetails", id=",".join(L[k:k+50])).execute())
    for a in r.get("items", []):
        s = a["snippet"]
        out["videos"].append({"id": a["id"], "q": ids[a["id"]], "title": s["title"], "channel": s["channelTitle"], "cid": s["channelId"], "date": s["publishedAt"][:10], "views": int(a["statistics"].get("viewCount", 0)), "dur": a["contentDetails"]["duration"], "tags": s.get("tags", [])[:20], "desc": s.get("description", "")[:500], "thumb": (s["thumbnails"].get("maxres") or s["thumbnails"].get("high") or s["thumbnails"]["default"])["url"]})
out["videos"].sort(key=lambda v: -v["views"])
C = list({v["cid"] for v in out["videos"][:50]})
r = retry(lambda: yt.channels().list(part="statistics", id=",".join(C[:50])).execute())
subs = {c["id"]: int(c["statistics"].get("subscriberCount", 0)) for c in r.get("items", [])}
for v in out["videos"]: v["subs"] = subs.get(v["cid"])
json.dump(out, open(d + "/research.json", "w"), ensure_ascii=False, indent=1)
print(len(out["videos"]), out["errors"])
