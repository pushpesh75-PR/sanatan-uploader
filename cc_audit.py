import json,re,uploader as u
yt=u.service(); u.check_channel(yt); up=json.load(open("upd.json")); out={}
for vid,n in up.items():
    it=yt.videos().list(part="snippet,status",id=vid).execute()["items"][0]; sn,st=it["snippet"],it["status"]
    if st["privacyStatus"]!="private": out[vid]={"skipped":st["privacyStatus"]}; continue
    tags=[]; size=0
    for t in n["tags"]+sn.get("tags",[]):
        c=len(t)+(2 if " " in t else 0)+1
        if t.lower() not in [x.lower() for x in tags] and size+c<=480: tags.append(t); size+=c
    lines=sn["description"].split("\n"); done=False; new=[]
    keep=" ".join(n["hashtags"]+["#ChillarChacha"])
    for l in lines:
        if re.match(r"^\s*#\S",l):
            if not done: new.append(keep); done=True
        else: new.append(l)
    if not done: new+=["",keep]
    body={"id":vid,"snippet":{"title":n["title"],"description":"\n".join(new),"tags":tags,"categoryId":sn["categoryId"],"defaultLanguage":sn.get("defaultLanguage","hi"),"defaultAudioLanguage":sn.get("defaultAudioLanguage","hi")},
          "status":{"privacyStatus":"private","publishAt":n["at"],"selfDeclaredMadeForKids":False,"containsSyntheticMedia":True,"embeddable":True,"license":"youtube"}}
    try:
        r=yt.videos().update(part="snippet,status",body=body).execute()
        out[vid]={"title":r["snippet"]["title"],"publishAt":r["status"].get("publishAt"),"ai":r["status"].get("containsSyntheticMedia"),"tags":len(r["snippet"].get("tags",[]))}
    except Exception as e: out[vid]={"error":str(e)[:300]}
json.dump(out,open("audit.json","w"),ensure_ascii=False,indent=1); print(out)
