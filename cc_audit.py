import json, uploader as u
yt = u.service(); u.check_channel(yt)
m = json.load(open("newmeta.json"))
ids = {"1":"8MRQ-v-bJts","2":"nPNWWWfNl5o","3":"Q8KJbaKR0QU","4":"mwPba9XDE6k","5":"NEvhSgWOGeQ","6":"hEYMrtTrx3A"}
out = {}
for k, i in ids.items():
    v = m[k]; x = yt.videos().list(part="snippet", id=i).execute()["items"][0]["snippet"]
    out[k] = {"title": x["title"], "title_ok": x["title"] == v["title"], "desc_ok": x["description"].strip() == v["description"].strip(),
              "tags_live": len(x.get("tags", [])), "tags_new": len(v["tags"]),
              "missing": sorted(set(v["tags"]) - set(x.get("tags", [])))[:8]}
json.dump(out, open("audit.json", "w"), ensure_ascii=False, indent=1)
