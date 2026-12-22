"""Probe+collect: news RSS, YouTube mostPopular, Reddit, comments, Analytics CTR metrics, Gemini models -> finout/<name>/probe.json"""
import json, os, sys, time, re, datetime, urllib.request, urllib.parse
import xml.etree.ElementTree as ET
name = sys.argv[1]
P = {"news": {}, "popular": [], "reddit": {}, "comments": {}, "ctr": {}, "gemini_models": [], "errors": []}
def get(u, h=None, t=20):
    rq = urllib.request.Request(u, headers=h or {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36"})
    return urllib.request.urlopen(rq, timeout=t).read()
# A. Google News RSS (Hindi, India)
FEEDS = {"BUSINESS": "https://news.google.com/rss/headlines/section/topic/BUSINESS?hl=hi&gl=IN&ceid=IN:hi"}
for q in ["RBI", "बैंक", "सोना चांदी भाव", "EMI होम लोन", "इनकम टैक्स ITR", "UPI", "FD ब्याज दर", "पेट्रोल डीजल LPG कीमत", "नया नियम 1 जनवरी", "महंगाई"]:
    FEEDS[q] = "https://news.google.com/rss/search?" + urllib.parse.urlencode({"q": q + " when:3d", "hl": "hi", "gl": "IN", "ceid": "IN:hi"})
for k, u in FEEDS.items():
    try:
        root = ET.fromstring(get(u))
        P["news"][k] = [{"t": i.findtext("title"), "d": i.findtext("pubDate"), "s": (i.findtext("source") or "")} for i in root.iter("item")][:12]
    except Exception as e:
        P["errors"].append(f"news {k}: {e}"[:140])
# B. Reddit
for sub in ["IndiaInvestments", "personalfinanceindia", "indianstreetbets"]:
    for base in ("https://www.reddit.com", "https://old.reddit.com"):
        try:
            j = json.loads(get(f"{base}/r/{sub}/top.json?t=week&limit=15"))
            P["reddit"][sub] = [{"t": c["data"]["title"], "score": c["data"]["score"], "n": c["data"]["num_comments"]} for c in j["data"]["children"]]
            break
        except Exception as e:
            P["errors"].append(f"reddit {sub} {base}: {e}"[:120])
# C. YouTube
from uploader import service, retry
yt = service()
try:
    r = retry(lambda: yt.videos().list(part="snippet,statistics", chart="mostPopular", regionCode="IN", maxResults=50).execute())
    P["popular"] = [{"id": v["id"], "t": v["snippet"]["title"], "ch": v["snippet"]["channelTitle"], "cat": v["snippet"].get("categoryId"), "views": int(v["statistics"].get("viewCount", 0))} for v in r["items"]]
except Exception as e:
    P["errors"].append(f"popular: {e}"[:140])
since = (datetime.datetime.utcnow() - datetime.timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ")
top = []
for q in ["गोल्ड लोन", "बैंक नया नियम", "RBI रेपो रेट EMI", "इनकम टैक्स नया नियम"]:
    try:
        r = retry(lambda: yt.search().list(part="snippet", q=q, type="video", order="viewCount", publishedAfter=since, regionCode="IN", relevanceLanguage="hi", maxResults=5).execute())
        top += [(i["id"]["videoId"], q) for i in r["items"]]
    except Exception as e:
        P["errors"].append(f"search {q}: {e}"[:120])
for vid, q in top[:12]:
    try:
        r = retry(lambda: yt.commentThreads().list(part="snippet", videoId=vid, order="relevance", maxResults=20, textFormat="plainText").execute())
        P["comments"][vid] = {"q": q, "c": [c["snippet"]["topLevelComment"]["snippet"]["textDisplay"][:200] for c in r["items"]]}
    except Exception as e:
        P["errors"].append(f"comments {vid}: {e}"[:100])
# D. Analytics CTR probe
try:
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    cr = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"], client_id=os.environ["YT_CLIENT_ID"], client_secret=os.environ["YT_CLIENT_SECRET"], token_uri="https://oauth2.googleapis.com/token")
    ya = build("youtubeAnalytics", "v2", credentials=cr, cache_discovery=False)
    end = datetime.date.today(); st = end - datetime.timedelta(days=28)
    for m in ["impressions", "impressionsClickThroughRate", "videoThumbnailImpressions", "videoThumbnailImpressionsClickRate"]:
        try:
            r = ya.reports().query(ids="channel==MINE", startDate=st.isoformat(), endDate=end.isoformat(), metrics=m).execute()
            P["ctr"][m] = {"ok": True, "rows": r.get("rows")}
        except Exception as e:
            P["ctr"][m] = {"ok": False, "err": str(e)[:200]}
except Exception as e:
    P["errors"].append(f"analytics: {e}"[:140])
# E. Gemini models (image-capable?)
for kn in ("GEMINI_API_KEY", "GEMINI_API_KEY_2"):
    k = os.environ.get(kn)
    if not k: continue
    try:
        j = json.loads(get("https://generativelanguage.googleapis.com/v1beta/models?pageSize=200", {"x-goog-api-key": k}))
        P["gemini_models"] = [m["name"] for m in j.get("models", []) if re.search(r"image|imagen|veo|flash|pro", m["name"])]
        P["gemini_key_used"] = kn; break
    except Exception as e:
        P["errors"].append(f"models {kn}: {e}"[:140])
os.makedirs(f"finout/{name}", exist_ok=True)
json.dump(P, open(f"finout/{name}/probe.json", "w"), ensure_ascii=False, indent=1)
print({k: (len(v) if hasattr(v, "__len__") else v) for k, v in P.items()}, P["errors"])
