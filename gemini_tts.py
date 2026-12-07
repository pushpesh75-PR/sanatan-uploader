"""Gemini TTS: tts/<name>/*.txt -> ttsout/*.wav. First line '#gemini voice=<Name> model=<id>' optional.
Style prompt (storyteller) is prepended. Key from env GEMINI_API_KEY only."""
import os, sys, glob, json, base64, wave, time, urllib.request, re
KEY = os.environ["GEMINI_API_KEY"]
STYLE = os.environ.get("TTS_STYLE", "Speak in Hindi in a VERY DEEP, heavy, resonant, low-pitched adult male baritone voice, like a wise old guru giving a solemn upadesh (spiritual sermon). Calm, grave, authoritative and full of conviction. Measured, unhurried pace with meaningful pauses at commas and full stops, but not slow-motion. Recite the Sanskrit shloka slowly and clearly in a chanting, devotional tone with correct Sanskrit pronunciation. Never cheerful, never robotic, no sing-song. Read exactly the following text:")
def tts(text, voice, model):
    body = {"contents": [{"parts": [{"text": STYLE + "\n\n" + text}]}],
            "generationConfig": {"responseModalities": ["AUDIO"],
                                 "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    for a in range(6):
        try:
            req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json", "x-goog-api-key": KEY})
            r = json.loads(urllib.request.urlopen(req, timeout=300).read())
            return base64.b64decode(r["candidates"][0]["content"]["parts"][0]["inlineData"]["data"])
        except Exception as e:
            msg = getattr(e, "read", lambda: b"")().decode()[:300] if hasattr(e, "read") else str(e)
            print("retry", a, msg)
            if "quota" in msg.lower() and "exceeded" in msg.lower(): return None
            if "free tier is not available" in msg or '"code": 403' in msg: return None
            time.sleep(20 * (a + 1))
    print("::error::gemini quota/err, stopping; partial outputs kept"); return None
name = sys.argv[1]; os.makedirs("ttsout", exist_ok=True)
for f in sorted(glob.glob(f"tts/{name}/*.txt")):
    lines = open(f, encoding="utf-8").read().split("\n")
    voice, model = "Charon", "gemini-3.1-flash-tts-preview"
    if lines[0].startswith("#"):
        m = re.search(r"voice=(\S+)", lines[0]); voice = m.group(1) if m else voice
        m = re.search(r"model=(\S+)", lines[0]); model = m.group(1) if m else model
        lines = lines[1:]
    out = "ttsout/" + os.path.basename(f)[:-4] + ".wav"
    if os.path.exists(out): print("skip", out); continue
    pcm = tts("\n".join(lines).strip(), voice, model)
    if pcm is None: break
    with wave.open(out, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(pcm)
    print(out, len(pcm) / 48000, "s"); time.sleep(4)
