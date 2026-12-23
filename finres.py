"""Channel research (read-only, public data). usage: python finres.py <name> -> finout/<name>/research.json"""
import json, os, sys, time, datetime, urllib.request, urllib.parse
from uploader import service, retry
name = sys.argv[1]
out = {"generated": datetime.datetime.utcnow().isoformat(), "suggest": {}, "namecheck": {}, "handles": {}, "channels": [], "videos": [], "errors": []}
SEEDS = ["paise kaise", "paise kaise bachaye", "paisa", "पैसे कैसे", "पैसे की बचत", "बचत कैसे करें", "लोन", "बैंक", "बैंक का नया नियम",
  "loan kaise", "emi", "cibil score", "fd", "sip kya hai", "credit card", "upi new rule", "sarkari yojana paisa", "post office scheme",
  "sukanya", "ppf", "atm new rule", "income tax", "finance in hindi", "finance kahani", "money cartoon hindi", "paise ki baat",
  "share market kya hai", "gold rate", "fraud se kaise bache", "pension yojana"]
for s in SEEDS:
    try:
        u = "https://suggestqueries.google.com/complete/search?" + urllib.parse.urlencode({"client": "firefox", "ds": "yt", "hl": "hi", "gl": "IN", "q": s})
        out["suggest"][s] = json.loads(urllib.request.urlopen(u, timeout=15).read().decode("utf-8", "ignore"))[1]
    except Exception as e:
        out["errors"].append(f"suggest {s}: {e}"[:160])
    time.sleep(0.3)
yt = service()
def chans(ids):
    if not ids: return []
    r = retry(lambda: yt.channels().list(part="snippet,statistics,brandingSettings", id=",".join(ids)).execute())
    return [{"id": c["id"], "title": c["snippet"]["title"], "handle": c["snippet"].get("customUrl"), "desc": c["snippet"].get("description", ""),
             "keywords": c.get("brandingSettings", {}).get("channel", {}).get("keywords", ""), "country": c["snippet"].get("country"),
             "created": c["snippet"]["publishedAt"], "subs": int(c["statistics"].get("subscriberCount", 0)),
             "views": int(c["statistics"].get("viewCount", 0)), "videos": int(c["statistics"].get("videoCount", 0))} for c in r.get("items", [])]
def search(q, **kw):
    return retry(lambda: yt.search().list(part="snippet", q=q, regionCode="IN", maxResults=kw.pop("n", 10), **kw).execute()).get("items", [])
for q in ["चिल्लर चाचा", "Chillar Chacha", "Chiller Chacha", "Chillar Uncle"]:
    try:
        out["namecheck"][q] = chans([i["id"]["channelId"] for i in search(q, type="channel", n=25)])
    except Exception as e:
        out["errors"].append(f"name {q}: {e}"[:160])
for h in ["@ChillarChacha", "@ChillerChacha", "@ChillarChachaOfficial", "@ChillarChachaHindi"]:
    try:
        out["handles"][h] = [c["id"] for c in yt.channels().list(part="id", forHandle=h).execute().get("items", [])]
    except Exception as e:
        out["errors"].append(f"handle {h}: {e}"[:160])
ids = []
for q in ["finance in hindi", "paise ki baat", "personal finance hindi", "finance cartoon hindi", "पैसे की जानकारी", "money explained hindi animation"]:
    try:
        ids += [i["id"]["channelId"] for i in search(q, type="channel", relevanceLanguage="hi") if i["id"]["channelId"] not in ids]
    except Exception as e:
        out["errors"].append(f"ch {q}: {e}"[:160])
for k in range(0, len(ids), 50):
    out["channels"] += chans(ids[k:k+50])
out["channels"].sort(key=lambda c: -c["subs"])
since = (datetime.datetime.utcnow() - datetime.timedelta(days=90)).strftime("%Y-%m-%dT%H:%M:%SZ")
seen = set()
for q in ["paise kaise bachaye", "बैंक का नया नियम", "loan emi hindi", "finance cartoon story hindi", "पैसे की कहानी", "post office scheme"]:
    try:
        v = [i["id"]["videoId"] for i in search(q, type="video", order="viewCount", publishedAfter=since, relevanceLanguage="hi") if i["id"]["videoId"] not in seen]
        seen.update(v)
        if v:
            for x in retry(lambda: yt.videos().list(part="snippet,statistics,contentDetails", id=",".join(v)).execute()).get("items", []):
                out["videos"].append({"q": q, "title": x["snippet"]["title"], "channel": x["snippet"]["channelTitle"], "views": int(x["statistics"].get("viewCount", 0)),
                    "dur": x["contentDetails"]["duration"], "tags": x["snippet"].get("tags", [])[:20], "desc": x["snippet"].get("description", "")[:600]})
    except Exception as e:
        out["errors"].append(f"v {q}: {e}"[:160])
out["videos"].sort(key=lambda x: -x["views"])
out["similar"] = chans(out["handles"].get("@ChillerChacha", [])) + [c for q,v in out["namecheck"].items() for c in v if "chillerchacha" in (str(c["handle"])+c["title"]).lower().replace(" ","") or "chillichacha" in c["title"].lower().replace(" ","").replace("-","")]
d = f"finout/{name}"; os.makedirs(d, exist_ok=True)
json.dump(out, open(d + "/research.json", "w"), ensure_ascii=False, indent=1)
print(len(out["suggest"]), "suggest", len(out["channels"]), "channels", len(out["videos"]), "videos", out["errors"])
