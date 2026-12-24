"""Read-only backup of two videos, their comments and playlists."""
import json, os, sys
from uploader import service, retry
d = f"finout/{sys.argv[1]}"; os.makedirs(d, exist_ok=True)
yt = service(); out = {}
for vid in ("znXdiiJh94s", "dBos1g3R_sU"):
    out[vid] = retry(lambda: yt.videos().list(part="snippet,status,recordingDetails,statistics", id=vid).execute())["items"][0]
    try:
        out[vid]["comments"] = [{"author": c["snippet"]["topLevelComment"]["snippet"]["authorDisplayName"], "text": c["snippet"]["topLevelComment"]["snippet"]["textOriginal"]}
            for c in retry(lambda: yt.commentThreads().list(part="snippet", videoId=vid, maxResults=20).execute())["items"]]
    except Exception as e: out[vid]["comments"] = str(e)[:200]
out["playlists"] = [p["snippet"]["title"] for p in retry(lambda: yt.playlists().list(part="snippet", mine=True, maxResults=50).execute())["items"]]
json.dump(out, open(d + "/state.json", "w"), ensure_ascii=False, indent=1)
