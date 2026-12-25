import json, uploader as u
yt = u.service(); u.check_channel(yt)
ids = ["NEvhSgWOGeQ","Q8KJbaKR0QU","hEYMrtTrx3A","mwPba9XDE6k","8MRQ-v-bJts","nPNWWWfNl5o"]
out = {}
read = lambda i: yt.videos().list(part="status", id=i).execute()["items"][0]["status"]
def upd(i, extra):
    st = {"privacyStatus": "private", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True,
          "embeddable": True, "license": "youtube"}
    st.update(extra)
    return yt.videos().update(part="status", body={"id": i, "status": st}).execute()["status"]
for i in ids:
    r = {}
    try:
        if read(i)["privacyStatus"] != "private": r["skip"] = "not private"
        else:
            try: upd(i, {"publishAt": None})
            except Exception as e: r["null_err"] = str(e)[:150]
            if read(i).get("publishAt"):
                r["update"] = upd(i, {"publishAt": "2027-12-31T12:30:00Z"})
    except Exception as e: r["err"] = str(e)[:300]
    r["after"] = read(i)
    out[i] = r
json.dump(out, open("audit.json", "w"), indent=1)
