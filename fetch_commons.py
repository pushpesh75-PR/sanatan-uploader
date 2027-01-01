import json, re, time, os, urllib.request, urllib.parse
UA = {"User-Agent": "ChillarChachaExplainer/1.0 (chillarchacha@gmail.com)"}
Q = {"n10":"Indian 10 rupee banknote","n10b":"₹10 note Mahatma Gandhi New Series","n20":"Indian 20 rupee banknote","n100":"Indian 100 rupee banknote","n100b":"₹100 note Rani ki vav","notes":"Indian rupee banknotes","rbi":"Reserve Bank of India building Mumbai","rbi2":"Reserve Bank of India New Delhi building","shop":"kirana shop India shopkeeper","market":"India vegetable market vendor money","cash":"Indian rupees in hand","count":"banknote counting machine","bank":"bank counter India","uv":"banknote ultraviolet light fluorescence","atm":"ATM India queue"}
OK = re.compile(r"^(cc0|cc[ -]by([ -]sa)?|public domain|pd|godl)", re.I)
def get(u):
    for a in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read()
        except Exception as e:
            err = e; time.sleep(8*(a+1))
    print("fail", u, err); return None
os.makedirs("photos", exist_ok=True); reg = []; seen = set()
for key, q in Q.items():
    p = {"action":"query","format":"json","generator":"search","gsrnamespace":6,"gsrsearch":q+" filetype:bitmap","gsrlimit":20,"prop":"imageinfo","iiprop":"url|extmetadata|size","iiurlwidth":1920}
    b = get("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(p))
    if not b: continue
    pages = sorted(json.loads(b).get("query",{}).get("pages",{}).values(), key=lambda x: x.get("index",99))
    n = 0
    for pg in pages:
        ii = pg["imageinfo"][0]; m = ii.get("extmetadata",{})
        lic = m.get("LicenseShortName",{}).get("value","")
        if not OK.match(lic) or ii.get("width",0) < 900 or pg["title"] in seen: continue
        d = get(ii.get("thumburl") or ii["url"]); time.sleep(2)
        if not d: continue
        seen.add(pg["title"]); n += 1; f = f"{key}_{n}.jpg"
        open("photos/"+f,"wb").write(d)
        reg.append({"file":f,"title":pg["title"],"source":ii.get("descriptionurl"),"licence":lic,"licence_url":m.get("LicenseUrl",{}).get("value",""),"author":re.sub("<[^>]+>","",m.get("Artist",{}).get("value","")).strip()[:120],"w":ii.get("width"),"h":ii.get("height")})
        if n == 5: break
    print(key, n)
json.dump(reg, open("photos/register.json","w"), ensure_ascii=False, indent=1)
