import json, uploader as u
yt = u.service(); u.check_channel(yt)
want = {"NEvhSgWOGeQ":"2026-12-26T09:30:00Z","Q8KJbaKR0QU":"2026-12-27T09:30:00Z","hEYMrtTrx3A":"2026-12-28T09:30:00Z"}
out = {}
for vid, at in want.items():
    try:
        st = yt.videos().list(part="status", id=vid).execute()["items"][0]["status"]
        if st.get("privacyStatus") != "private" or not st.get("publishAt"):
            out[vid] = {"skipped": st}; continue
        body = {k: st[k] for k in ("privacyStatus","license","embeddable","publicStatsViewable","selfDeclaredMadeForKids") if k in st}
        body.update(publishAt=at, containsSyntheticMedia=True)
        r = yt.videos().update(part="status", body={"id": vid, "status": body}).execute()["status"]
        out[vid] = {"before": st.get("publishAt"), "after": r.get("publishAt"), "ai": r.get("containsSyntheticMedia")}
    except Exception as e:
        out[vid] = {"error": str(e)[:300]}
json.dump(out, open("audit.json","w"), indent=1)
