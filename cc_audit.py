import json, uploader as u
yt = u.service(); u.check_channel(yt)
V = "V6N9UUjfsnY"
st = yt.videos().list(part="status", id=V).execute()["items"][0]["status"]
out = {"status": st}
text = 'घर के बुज़ुर्गों के phone में "Install unknown apps" बंद किया? Comment में "हाँ" लिखिए।'
if st["privacyStatus"] == "public":
    try:
        mine = [t for t in yt.commentThreads().list(part="snippet", videoId=V, maxResults=50).execute().get("items", [])
                if "Install unknown apps" in t["snippet"]["topLevelComment"]["snippet"]["textOriginal"]]
        if mine: out["comment"] = "already " + mine[0]["id"]
        else: out["comment"] = yt.commentThreads().insert(part="snippet", body={"snippet": {"videoId": V,
                "topLevelComment": {"snippet": {"textOriginal": text}}}}).execute()["id"]
    except Exception as e: out["comment"] = "ERR " + str(e)[:400]
json.dump(out, open("audit.json", "w"), ensure_ascii=False, indent=1)
