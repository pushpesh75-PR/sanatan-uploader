"""Read-only performance check: stats, live thumbnail, analytics if the token allows it."""
import json, os, sys, urllib.request
from uploader import service, retry
d = f"finout/{sys.argv[1]}"; os.makedirs(d, exist_ok=True)
yt = service(); out = {"errors": []}
ch = retry(lambda: yt.channels().list(part="contentDetails,statistics", mine=True).execute())["items"][0]
ids = [i["contentDetails"]["videoId"] for i in retry(lambda: yt.playlistItems().list(part="contentDetails", playlistId=ch["contentDetails"]["relatedPlaylists"]["uploads"], maxResults=40).execute())["items"]]
out["videos"] = [{"id": v["id"], "title": v["snippet"]["title"], "published": v["snippet"]["publishedAt"], "dur": v["contentDetails"]["duration"], "privacy": v["status"]["privacyStatus"], **v["statistics"]}
    for v in retry(lambda: yt.videos().list(part="snippet,statistics,contentDetails,status", id=",".join(ids)).execute())["items"]]
try:
    urllib.request.urlretrieve("https://i.ytimg.com/vi/znXdiiJh94s/maxresdefault.jpg", d + "/live_thumb.jpg")
except Exception as e: out["errors"].append(f"thumb {e}"[:150])
try:
    from googleapiclient.discovery import build
    ya = build("youtubeAnalytics", "v2", credentials=yt._http.credentials)
    for name, kw in {"traffic": dict(dimensions="insightTrafficSourceType", metrics="views,estimatedMinutesWatched,averageViewDuration"),
                     "retention": dict(dimensions="elapsedVideoTimeRatio", metrics="audienceWatchRatio")}.items():
        out[name] = ya.reports().query(ids="channel==MINE", startDate="2026-12-24", endDate="2026-12-25", filters="video==znXdiiJh94s", **kw).execute().get("rows")
except Exception as e: out["errors"].append(f"analytics {e}"[:250])
json.dump(out, open(d + "/perf.json", "w"), ensure_ascii=False)
