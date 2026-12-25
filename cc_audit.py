import json, uploader as u
yt = u.service(); u.check_channel(yt)
V = "V6N9UUjfsnY"; out = {}
def get():
    return yt.videos().list(part="status,recordingDetails", id=V).execute()["items"][0]
out["before"] = get()
s = out["before"]["status"]
for name, part, body in [
    ("loc", "recordingDetails", {"recordingDetails": u.rec_details({"lat": 20.5937, "lng": 78.9629, "desc": "India"})}),
    ("ai", "status", {"status": {"privacyStatus": "private", "publishAt": s["publishAt"], "license": s["license"],
        "embeddable": s["embeddable"], "publicStatsViewable": s["publicStatsViewable"],
        "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True}})]:
    try: out[name] = yt.videos().update(part=part, body=dict(id=V, **body)).execute()
    except Exception as e: out[name] = "ERR " + str(e)[:400]
out["after"] = get()
json.dump(out, open("audit.json", "w"), ensure_ascii=False, indent=1)
