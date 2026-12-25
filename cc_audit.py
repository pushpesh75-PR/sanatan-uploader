import json, uploader as u
yt = u.service(); u.check_channel(yt)
ids = ["NEvhSgWOGeQ","Q8KJbaKR0QU","hEYMrtTrx3A","mwPba9XDE6k","8MRQ-v-bJts","nPNWWWfNl5o"]
out = {"videos": {}, "playlist": []}
def read(i):
    return yt.videos().list(part="snippet,status,processingDetails,contentDetails", id=i).execute()["items"][0]
for i in ids:
    s = read(i)["status"]
    body = {"id": i, "status": {"privacyStatus": "private", "publishAt": s["publishAt"], "selfDeclaredMadeForKids": False,
            "containsSyntheticMedia": True, "embeddable": True, "license": "youtube"}}
    try: resp = yt.videos().update(part="status", body=body).execute()["status"]
    except Exception as e: resp = "ERR " + str(e)[:300]
    v = read(i)
    out["videos"][i] = {"before_publishAt": s.get("publishAt"), "update": resp, "status": v["status"],
        "processing": v.get("processingDetails", {}).get("processingStatus"), "duration": v["contentDetails"]["duration"],
        "title": v["snippet"]["title"], "tags": len(v["snippet"].get("tags", [])), "desc": len(v["snippet"]["description"]),
        "thumbs": list(v["snippet"]["thumbnails"])}
for p in yt.playlists().list(part="snippet", mine=True, maxResults=50).execute()["items"]:
    items = yt.playlistItems().list(part="contentDetails", playlistId=p["id"], maxResults=50).execute()["items"]
    out["playlist"].append([p["snippet"]["title"], [x["contentDetails"]["videoId"] for x in items]])
json.dump(out, open("audit.json", "w"), ensure_ascii=False, indent=1)
