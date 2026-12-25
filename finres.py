import json, os, sys, time, datetime, urllib.request, urllib.parse
from uploader import service, retry
name = sys.argv[1]; d = f"finout/{name}"; os.makedirs(d, exist_ok=True)
out = {"suggest": {}, "videos": [], "errors": []}
seeds = ['rupe vs dollar', 'rupees vs doller', 'rupya kyu gir rha he', 'dollar vs rupay', 'silver prise', 'sliver price', 'chandi kyu gir rhi hai', 'chandi ka bhaw', 'shere market', 'share markit kyu gir raha', 'share bajar kyu gir raha hai', 'sensex kyu gira', 'bank new rool', 'bank ke naye niyam', 'bank ka naya niyam', 'rbi new rule hindi', 'sona sasta kyu hua', 'gold prise', 'sona ka bhaw', 'gold rate down kyu']
for s in seeds:
    for hl in ("hi", "en"):
        try:
            u = "https://suggestqueries.google.com/complete/search?" + urllib.parse.urlencode({"client": "firefox", "ds": "yt", "hl": hl, "gl": "IN", "q": s})
            raw = urllib.request.urlopen(u, timeout=15).read()
            out["suggest"][f"{s}|{hl}"] = json.loads(raw.decode("utf-8", "ignore"))[1]
        except Exception as e:
            out["errors"].append(f"suggest {s}: {e}"[:160])
        time.sleep(0.2)
out["videos"].sort(key=lambda x: -x["views"])
json.dump(out, open(d + "/research.json", "w"), ensure_ascii=False, indent=1)
print(len(out["suggest"]), len(out["videos"]), out["errors"])
