import json,os,urllib.request,time
items=json.load(open('s29_items.json')); res=json.load(open('s29_research.json'))
os.makedirs('ttsout',exist_ok=True)
vids=[{k:v[k] for k in ("topic","title","views","subs","tags")} for v in res["videos"][:90]]
prompt=f"""You write metadata for a Hindi+English finance cartoon channel (ChillarChacha, India). Use ONLY the research below (YouTube autocomplete in India today, and top videos of the last 30 days). For EVERY item return: key; title (<=90 chars, starts with words people actually type per the autocomplete, Hindi+Hinglish, no new claims or numbers beyond that item's own caption, no clickbait falsehood, no 'today/aaj'); hashtags (exactly 5, searched and relevant, no '#chillarchacha' needed for longs); for type long also tags (15-22 search phrases, total <=450 chars); evidence (the autocomplete phrase(s) used in the title, copied exactly).
Return JSON array only.
AUTOCOMPLETE={json.dumps(res["suggest"],ensure_ascii=False)}
TOP_VIDEOS={json.dumps(vids,ensure_ascii=False)}
ITEMS={json.dumps(items,ensure_ascii=False)}"""
key=os.environ["GEMINI_API_KEY"]; log=[]
for m in ["gemini-3.5-flash","gemini-3-flash-preview","gemini-2.5-flash"]:
    for attempt in range(2):
        try:
            body={"contents":[{"parts":[{"text":prompt}]}],"generationConfig":{"responseMimeType":"application/json","temperature":0.4}}
            req=urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent",json.dumps(body).encode(),{"Content-Type":"application/json","x-goog-api-key":key})
            r=json.loads(urllib.request.urlopen(req,timeout=300).read())
            out=json.loads(r["candidates"][0]["content"]["parts"][0]["text"])
            json.dump({"model":m,"items":out,"log":log},open('ttsout/meta.json','w'),ensure_ascii=False,indent=1)
            raise SystemExit(0)
        except SystemExit: raise
        except Exception as e:
            log.append(f"{m}: {e}"[:200]); time.sleep(20)
json.dump({"log":log},open('ttsout/meta.json','w'))
