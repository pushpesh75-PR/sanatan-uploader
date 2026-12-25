import json, uploader as u
yt = u.service(); u.check_channel(yt)
ids = ["NEvhSgWOGeQ","Q8KJbaKR0QU","hEYMrtTrx3A","mwPba9XDE6k","8MRQ-v-bJts","nPNWWWfNl5o"]
out = {}
for i in ids:
    r = {}
    try:
        cur = yt.videos().list(part="status", id=i).execute()["items"][0]["status"]
        if cur["privacyStatus"] != "private":
            r["skip"] = "not private: " + cur["privacyStatus"]
        else:
            r["update"] = yt.videos().update(part="status", body={"id": i, "status": {"privacyStatus": "private",
                "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True, "embeddable": True, "license": "youtube"}}).execute()["status"]
    except Exception as e: r["err"] = str(e)[:300]
    try: r["after"] = yt.videos().list(part="status", id=i).execute()["items"][0]["status"]
    except Exception as e: r["after"] = str(e)[:300]
    out[i] = r
json.dump(out, open("audit.json", "w"), indent=1)
