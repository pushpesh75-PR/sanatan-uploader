import json, uploader as u
yt = u.service(); u.check_channel(yt)
items = yt.videos().list(part="status,snippet", id="mwPba9XDE6k,8MRQ-v-bJts,nPNWWWfNl5o").execute()["items"]
json.dump({i["id"]: {"title": i["snippet"]["title"], "status": i["status"], "thumbs": list(i["snippet"]["thumbnails"])} for i in items}, open("audit.json", "w"), ensure_ascii=False, indent=1)
