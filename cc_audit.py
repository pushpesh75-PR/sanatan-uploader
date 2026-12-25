import json, uploader as u
yt = u.service(); u.check_channel(yt)
m = json.load(open("newmeta.json"))
ids = {"1":"8MRQ-v-bJts","2":"nPNWWWfNl5o","3":"Q8KJbaKR0QU","4":"mwPba9XDE6k","5":"NEvhSgWOGeQ","6":"hEYMrtTrx3A"}
out = {}
for k, i in ids.items():
    v = m[k]; r = {}
    try:
        yt.videos().update(part="snippet", body={"id": i, "snippet": {"title": v["title"], "description": v["description"],
            "tags": v["tags"], "categoryId": "27", "defaultLanguage": "hi", "defaultAudioLanguage": "hi"}}).execute()
    except Exception as e: r["err"] = str(e)[:300]
    x = yt.videos().list(part="snippet,status", id=i).execute()["items"][0]
    s = x["snippet"]
    r.update(title_ok=s["title"] == v["title"], desc_ok=s["description"].strip() == v["description"].strip(),
             tags_ok=sorted(t.lower() for t in s.get("tags", [])) == sorted(t.lower() for t in v["tags"]),
             privacy=x["status"]["privacyStatus"], publishAt=x["status"].get("publishAt"))
    out[k] = r
json.dump(out, open("audit.json", "w"), indent=1)
