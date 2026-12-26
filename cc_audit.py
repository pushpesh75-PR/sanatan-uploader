import json, uploader as u
from googleapiclient.http import MediaFileUpload
yt = u.service(); u.check_channel(yt)
jobs = [("mwPba9XDE6k","set4","2026-12-29T09:30:00Z"),
        ("8MRQ-v-bJts","set1","2026-12-30T09:30:00Z"),
        ("nPNWWWfNl5o","set2","2026-12-31T09:30:00Z")]
read = lambda i: yt.videos().list(part="status,snippet", id=i).execute()["items"][0]
out = {}
for vid, s, at in jobs:
    r = {}
    try:
        v = read(vid)
        r["title"] = v["snippet"]["title"]; r["before"] = v["status"]
        if v["status"]["privacyStatus"] != "private":
            r["skip"] = "not private"
        else:
            r["thumb"] = bool(yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload("ccthumb/%s.jpg" % s, mimetype="image/jpeg")).execute().get("items"))
            if r["thumb"]:
                yt.videos().update(part="status", body={"id": vid, "status": {
                    "privacyStatus": "private", "publishAt": at, "selfDeclaredMadeForKids": False,
                    "containsSyntheticMedia": True, "embeddable": True, "license": "youtube"}}).execute()
    except Exception as e:
        r["err"] = str(e)[:400]
    try: r["after"] = read(vid)["status"]
    except Exception as e: r["after_err"] = str(e)[:200]
    out[s] = r
json.dump(out, open("audit.json", "w"), ensure_ascii=False, indent=1)
