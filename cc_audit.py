import json, os, urllib.request, uploader as u
yt = u.service(); u.check_channel(yt)
c = yt.channels().list(part="statistics,contentDetails", mine=True).execute()["items"][0]
up = c["contentDetails"]["relatedPlaylists"]["uploads"]
ids, tok = [], None
while True:
    r = yt.playlistItems().list(part="contentDetails", playlistId=up, maxResults=50, pageToken=tok).execute()
    ids += [i["contentDetails"]["videoId"] for i in r["items"]]
    tok = r.get("nextPageToken")
    if not tok: break
vids = []
for i in range(0, len(ids), 50):
    vids += yt.videos().list(part="snippet,status,statistics,contentDetails,recordingDetails", id=",".join(ids[i:i+50])).execute()["items"]
os.makedirs("ccthumbs", exist_ok=True)
for v in vids:
    t = v["snippet"]["thumbnails"]
    url = (t.get("medium") or t["default"])["url"]
    try: urllib.request.urlretrieve(url, "ccthumbs/%s.jpg" % v["id"])
    except Exception as e: print("thumb", v["id"], e)
json.dump({"stats": c["statistics"], "videos": vids}, open("audit.json", "w"), ensure_ascii=False, indent=1)
