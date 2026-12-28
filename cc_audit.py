import json, uploader as u
yt = u.service(); u.check_channel(yt)
ch = yt.channels().list(part="contentDetails", mine=True).execute()["items"][0]
pl = ch["contentDetails"]["relatedPlaylists"]["uploads"]
ids = [i["contentDetails"]["videoId"] for i in yt.playlistItems().list(part="contentDetails", playlistId=pl, maxResults=50).execute()["items"]]
items = yt.videos().list(part="status,snippet,contentDetails,statistics", id=",".join(ids)).execute()["items"]
out = [{"id": i["id"], "title": i["snippet"]["title"], "privacy": i["status"]["privacyStatus"], "publishAt": i["status"].get("publishAt"), "published": i["snippet"]["publishedAt"], "dur": i["contentDetails"]["duration"], "views": i.get("statistics", {}).get("viewCount")} for i in items]
json.dump(out, open("audit.json", "w"), ensure_ascii=False, indent=1)
