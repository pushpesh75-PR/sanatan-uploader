import json, os, sys
from uploader import service, retry
d = f"finout/{sys.argv[1]}"; os.makedirs(d, exist_ok=True)
yt = service()
out = {i["id"]: i for i in retry(lambda: yt.videos().list(part="snippet,status,recordingDetails", id="znXdiiJh94s,dBos1g3R_sU").execute())["items"]}
json.dump(out, open(d + "/v.json", "w"), ensure_ascii=False)
