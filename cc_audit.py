import json, time, uploader as u
from googleapiclient.http import MediaFileUpload
yt = u.service(); u.check_channel(yt)
m = json.load(open("newmeta.json"))
plan = [("5","NEvhSgWOGeQ",26),("3","Q8KJbaKR0QU",27),("6","hEYMrtTrx3A",28),("4","mwPba9XDE6k",29),("1","8MRQ-v-bJts",30),("2","nPNWWWfNl5o",31)]
out = {}
for k, i, d in plan:
    r = {}; when = f"2026-12-{d}T12:30:00Z"
    try:
        yt.thumbnails().set(videoId=i, media_body=MediaFileUpload(f"th/set{k}.jpg")).execute(); r["thumb"] = True
        r["ai"] = yt.videos().update(part="status", body={"id": i, "status": {"privacyStatus": "private", "publishAt": when,
            "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True, "embeddable": True, "license": "youtube"}}).execute()["status"].get("containsSyntheticMedia")
    except Exception as e: r["err"] = str(e)[:300]
    out[k] = r
time.sleep(60)
for k, i, d in plan:
    x = yt.videos().list(part="snippet,status", id=i).execute()["items"][0]; s = x["snippet"]; v = m[k]
    out[k].update(privacy=x["status"]["privacyStatus"], publishAt=x["status"].get("publishAt"), title_ok=s["title"] == v["title"],
                  desc_ok=s["description"].strip() == v["description"].strip(), tags=len(s.get("tags", [])) == len(v["tags"]))
json.dump(out, open("audit.json", "w"), indent=1)
