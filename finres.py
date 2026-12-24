"""Metadata research (read-only): autocomplete, own video snippet, recent competitors."""
import json, os, sys, urllib.request, urllib.parse
from uploader import service, retry
name = sys.argv[1]; d = f"finout/{name}"; os.makedirs(d, exist_ok=True)
out = {"auto": {}, "video": None, "uploads": [], "errors": []}
seeds = ["new year bhajan","new year bhajan 2027","new year special bhajan","naya saal bhajan","naye saal ke bhajan","nav varsh bhajan",
 "नए साल का भजन","नया साल 2027","नववर्ष भजन","1 january bhajan","31 december bhajan","bhakti mashup","devotional mashup",
 "the devotional mashup","morning bhajan","सुबह के भजन","nonstop bhajan","new bhajan 2027","ganesh hanuman bhajan","bhakti jukebox"]
for hl in ("hi","en"):
    for s in seeds:
        try:
            u = f"https://suggestqueries.google.com/complete/search?client=firefox&ds=yt&gl=IN&hl={hl}&q=" + urllib.parse.quote(s)
            r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=20)
            out["auto"][f"{hl}:{s}"] = json.loads(r.read().decode(r.headers.get_content_charset() or "utf-8"))[1]
        except Exception as e: out["errors"].append(f"{s}: {e}"[:150])
try:
    yt = service()
    v = retry(lambda: yt.videos().list(part="snippet,statistics,status", id="znXdiiJh94s").execute())["items"][0]
    out["video"] = {"title": v["snippet"]["title"], "tags": v["snippet"].get("tags", []), "desc": v["snippet"]["description"],
        "category": v["snippet"].get("categoryId"), "lang": v["snippet"].get("defaultLanguage"), "audio": v["snippet"].get("defaultAudioLanguage"),
        "stats": v["statistics"]}
    up = retry(lambda: yt.channels().list(part="contentDetails", mine=True).execute())["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    ids = [i["contentDetails"]["videoId"] for i in retry(lambda: yt.playlistItems().list(part="contentDetails", playlistId=up, maxResults=50).execute())["items"]]
    for a in retry(lambda: yt.videos().list(part="snippet,statistics,contentDetails,status", id=",".join(ids)).execute())["items"]:
        if a["status"]["privacyStatus"] != "public": continue
        out["uploads"].append({"id": a["id"], "title": a["snippet"]["title"], "date": a["snippet"]["publishedAt"][:10],
            "views": int(a["statistics"].get("viewCount", 0)), "dur": a["contentDetails"]["duration"]})
except Exception as e: out["errors"].append(f"api: {e}"[:200])
for vid in ["znXdiiJh94s","Xh6GJXYuz6w","RMHOaOsuS9E","n6JRwKGhukE","IWAn46sCGBI","r9OiqL93CII","Sleyz4bKm8Q","2ps6htLErPE"]:
    try:
        urllib.request.urlretrieve(f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg", f"{d}/{vid}.jpg")
    except Exception as e: out["errors"].append(f"{vid}: {e}"[:150])
json.dump(out, open(d + "/research.json", "w"), ensure_ascii=False, indent=1)
print(len(out["auto"]), out["errors"])
