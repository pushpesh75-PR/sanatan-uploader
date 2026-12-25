import json, uploader as u
yt = u.service(); u.check_channel(yt)
r = yt.videos().list(part="snippet,status,recordingDetails,contentDetails", id="V6N9UUjfsnY").execute()["items"]
pl = {}
for p in yt.playlists().list(part="snippet", mine=True, maxResults=20).execute()["items"]:
    ids = [i["snippet"]["resourceId"]["videoId"] for i in yt.playlistItems().list(part="snippet", playlistId=p["id"], maxResults=10).execute()["items"]]
    pl[p["snippet"]["title"]] = ids
json.dump({"video": r, "playlists": pl}, open("audit.json", "w"), ensure_ascii=False, indent=1)
