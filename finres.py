import json, os, sys
from uploader import service, retry
d = f"finout/{sys.argv[1]}"; os.makedirs(d, exist_ok=True)
yt = service(); out = {}
for p in retry(lambda: yt.playlists().list(part="snippet", mine=True, maxResults=50).execute())["items"]:
    if p["snippet"]["title"].startswith("New Year Special"):
        out = {"id": p["id"], "title": p["snippet"]["title"], "videos": [i["snippet"]["resourceId"]["videoId"] for i in retry(lambda: yt.playlistItems().list(part="snippet", playlistId=p["id"], maxResults=50).execute())["items"]]}
json.dump(out, open(d + "/pl.json", "w"), ensure_ascii=False)
