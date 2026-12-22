"""Gemini image generation: img/<name>.txt -> imgout/<name>.png. env GEMINI_API_KEY[_2]. Model via first line '#model=...' optional."""
import os, sys, json, base64, re, urllib.request
name = sys.argv[1]
txt = open(f"img/{name}.txt", encoding="utf-8").read().strip().split("\n")
model = "gemini-3.1-flash-image"
if txt[0].startswith("#model="): model = txt[0][7:].strip(); txt = txt[1:]
keys = [k for k in (os.environ.get("GEMINI_API_KEY_2"), os.environ.get("GEMINI_API_KEY")) if k]
key = keys[0]
body = {"contents": [{"parts": [{"text": "\n".join(txt)}]}],
        "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": "16:9"}}}
rq = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "x-goog-api-key": key})
os.makedirs("imgout", exist_ok=True)
try:
    j = json.loads(urllib.request.urlopen(rq, timeout=180).read())
    n = 0
    for c in j.get("candidates", []):
        for p in c.get("content", {}).get("parts", []):
            d = p.get("inlineData") or p.get("inline_data")
            if d:
                open(f"imgout/{name}_{n}.png", "wb").write(base64.b64decode(d["data"])); n += 1
    print("images", n, model)
    if n == 0: print(json.dumps(j)[:600])
except Exception as e:
    msg = getattr(e, "read", lambda: b"")().decode("utf-8", "ignore")[:500]
    open("imgout/error.txt", "w").write(f"{e} {msg}"); print("ERR", e, msg)
