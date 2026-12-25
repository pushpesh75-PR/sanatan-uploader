import json, uploader as u
yt = u.service(); u.check_channel(yt)
out = {}
c = yt.channels().list(part="snippet,status,brandingSettings,statistics,contentDetails", mine=True).execute()
out["channel"] = c.get("items")
up = c["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
for k, f in {
    "uploads": lambda: yt.playlistItems().list(part="snippet,status", playlistId=up, maxResults=10).execute(),
    "playlists": lambda: yt.playlists().list(part="snippet", mine=True, maxResults=20).execute(),
    "sections": lambda: yt.channelSections().list(part="snippet", mine=True).execute(),
}.items():
    try: out[k] = f().get("items")
    except Exception as e: out[k] = "ERR " + str(e)[:300]
json.dump(out, open("audit.json", "w"), ensure_ascii=False, indent=1)
