import json, re, time, os, urllib.request, urllib.parse
UA={"User-Agent":"ChillarChachaExplainer/1.0 (chillarchacha@gmail.com)"}
def get(u,h=UA):
    for a in range(3):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers=h),timeout=60).read()
        except Exception as e:
            err=e; time.sleep(10*(a+1))
    print("fail",u,err); return None
os.makedirs("photos",exist_ok=True); reg=[]
Q={"n100":"100 rupees India banknote","n10":"10 rupees India note","n20":"20 rupee note India","hand":"rupee notes hand India","money":"Indian currency money","shop":"shopkeeper India shop","veg":"vegetable vendor India","grocery":"grocery store India","counter":"cash counter India","uv":"ultraviolet banknote","print":"banknote printing security fibres","crowd":"market India customers paying"}
seen=set()
for k,q in Q.items():
    n=0
    u="https://api.openverse.org/v1/images/?"+urllib.parse.urlencode({"q":q,"license":"cc0,pdm,by,by-sa","page_size":12})
    b=get(u)
    if b:
        for r in json.loads(b).get("results",[]):
            if (r.get("width") or 0)<800 or r["url"] in seen: continue
            d=get(r["url"]); time.sleep(1)
            if not d or d[:2]!=b"\xff\xd8": continue
            seen.add(r["url"]); n+=1; f=f"ov_{k}_{n}.jpg"; open("photos/"+f,"wb").write(d)
            reg.append({"file":f,"title":r.get("title"),"source":r.get("foreign_landing_url"),"licence":"CC "+r.get("license","").upper()+" "+(r.get("license_version") or ""),"licence_url":r.get("license_url"),"author":r.get("creator")})
            if n==5: break
    print(k,n); time.sleep(3)
B={"User-Agent":"Mozilla/5.0"}
out=[]
for u in ["https://paisaboltahai.rbi.org.in/","https://paisaboltahai.rbi.org.in/ten-rupees.aspx","https://paisaboltahai.rbi.org.in/twenty-rupees.aspx","https://paisaboltahai.rbi.org.in/hundred-rupees.aspx","https://www.rbi.org.in/Scripts/ic_banknotes.aspx","https://rbi.org.in/scripts/Disclaimer.aspx","https://www.rbi.org.in/Scripts/BS_PressReleaseDisplay.aspx","https://rbi.org.in/press-releases/rbi-issue-rs10-and-rs20-denomination-banknotes-enhanced-security-features-645744","https://rbi.org.in/press-releases/rbi-issue-rs-100-denomination-banknote-over-print-varnish-645743"]:
    b=get(u,B)
    if not b: out.append("FAIL "+u); continue
    t=b.decode("utf-8","ignore"); out.append("=== "+u+" "+str(len(t)))
    out+=["IMG "+urllib.parse.urljoin(u,x) for x in re.findall(r'<img[^>]+src="([^"]+)"',t)][:80]
    txt=re.sub(r"(?s)<(script|style).*?</\1>|<[^>]+>"," ",t); out.append(re.sub(r"\s+"," ",txt)[:5000])
open("photos/rbi_pages.txt","w").write("\n".join(out))
json.dump(reg,open("photos/register2.json","w"),ensure_ascii=False,indent=1)
