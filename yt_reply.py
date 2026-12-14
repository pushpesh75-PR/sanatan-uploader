"""YouTube comment auto-reply for Sanatan Beats (draft, DRY by default).

Env: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN, GEMINI_API_KEY_2,
     REPLY_LIVE=1 to really post (otherwise only prints what it WOULD post),
     MIN_AGE/MAX_AGE minutes (default 5/10), GEMINI_MODEL (default gemini-2.5-flash).
Stateless: a thread is skipped if our channel already replied in it.
"""
import os, re, json, random, hashlib, datetime, urllib.request
from uploader import service, retry

LIVE = os.environ.get("REPLY_LIVE") == "1"
MIN_AGE = int(os.environ.get("MIN_AGE", "5"))
MAX_AGE = int(os.environ.get("MAX_AGE", "10"))
MAX_DAYS = 3                 # never reply to comments older than this
MAX_PER_RUN = 8
MODEL = os.environ.get("GEMINI_MODEL", "gemini-flash-latest")
KEY = os.environ.get("GEMINI_API_KEY_2", "")
_LISTED = False

SKIP_WORDS = re.compile(r"(http|www\.|\.com|telegram|whatsapp|subscribe karo|sub4sub|click here|loan|casino|bet\b)", re.I)
SENSITIVE = re.compile(r"(gaali|chutiya|madarchod|bhosd|\bgand|randi|fake|jhooth|jhuth|scam|copyright|strike|"
                       r"नकली|झूठ|घटिया|बकवास|गाली|हटाओ|delete kar|report|apmaan|अपमान|मुसलमान|muslim|christian|"
                       r"modi|bjp|congress|चुनाव|जाति|dalit|brahmin|ब्राह्मण|पैसे|paise|sahayata|madad|सहायता|मदद|bimar|बीमार|marna|मरना|suicide)", re.I)

PERSONA = """तुम 'Sanatan Beats' चैनल चलाने वाले एक विनम्र भक्त हो जो अपने दर्शकों की comment का जवाब ख़ुद देता है।
नियम:
- जवाब सिर्फ़ 1 से 2 छोटी पंक्तियाँ, ज़्यादा से ज़्यादा 140 अक्षर।
- उसी भाषा और लिपि में जिसमें comment है (देवनागरी हिंदी / Hinglish / English)।
- comment की असल बात का सीधा जवाब दो। नाम दिया हो तो एक बार नाम लो ('राहुल जी')।
- कभी मत कहो कि तुम AI या bot हो। 'As an AI', 'धन्यवाद आपके कमेंट के लिए' जैसी रटी हुई बातें नहीं।
- हर बार अलग शब्द; 🙏 🚩 ❤️ में से ज़्यादा से ज़्यादा एक emoji।
- श्लोक का अर्थ या धर्म-तथ्य तभी बताओ जब पक्का हो; पक्का न हो तो सिर्फ़ आभार लिखो, अनुमान मत लगाओ।
- सवाल का जवाब पता न हो तो कहो 'अगले वीडियो में इस पर ज़रूर बताऊँगा'।
- कोई वादा, पैसा, लिंक, राजनीति, दूसरे धर्म पर टिप्पणी नहीं।
सिर्फ़ जवाब का पाठ लिखो, और कुछ नहीं।"""

FALLBACK = ["जय श्री कृष्ण 🙏", "आपका स्नेह मिला, हृदय से आभार 🙏", "राधे राधे 🚩", "जय सनातन 🚩 साथ बने रहिए",
            "आपके शब्द पढ़कर अच्छा लगा 🙏"]


def gemini(text, author):
    if not KEY:
        return None
    body = {"system_instruction": {"parts": [{"text": PERSONA}]},
            "contents": [{"parts": [{"text": f"दर्शक का नाम: {author}\nउसकी comment: {text}"}]}],
            "generationConfig": {"temperature": 0.9, "maxOutputTokens": 600}}
    req = urllib.request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent?key={KEY}",
        data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    try:
        r = json.load(urllib.request.urlopen(req, timeout=30))
        t = r["candidates"][0]["content"]["parts"][0]["text"].strip()
        return t[:300] if t else None
    except Exception as e:
        print("::warning::gemini failed:", str(e)[:150])
        global _LISTED
        if not _LISTED:
            _LISTED = True
            try:
                m = json.load(urllib.request.urlopen(f"https://generativelanguage.googleapis.com/v1beta/models?pageSize=100&key={KEY}", timeout=30))
                print("MODELS:", [x["name"] for x in m.get("models", []) if "generateContent" in x.get("supportedGenerationMethods", [])])
            except Exception as e2:
                print("::warning::list models failed:", str(e2)[:100])
        return None


def due(cid, age_min):
    """Per-comment delay MIN_AGE..MAX_AGE minutes, fixed by the comment id (so it varies but is stable)."""
    h = int(hashlib.md5(cid.encode()).hexdigest()[:6], 16)
    return age_min >= MIN_AGE + (h % (MAX_AGE - MIN_AGE + 1))


def main():
    yt = service()
    me = retry(lambda: yt.channels().list(part="id", mine=True).execute())["items"][0]["id"]
    now = datetime.datetime.now(datetime.timezone.utc)
    res = retry(lambda: yt.commentThreads().list(part="snippet,replies", allThreadsRelatedToChannelId=me,
                                                  order="time", maxResults=50, textFormat="plainText").execute())
    done = flagged = 0
    for th in res.get("items", []):
        top = th["snippet"]["topLevelComment"]
        s = top["snippet"]
        cid = top["id"]
        if s.get("authorChannelId", {}).get("value") == me:
            continue
        if any(r["snippet"].get("authorChannelId", {}).get("value") == me for r in th.get("replies", {}).get("comments", [])):
            continue
        t = datetime.datetime.fromisoformat(s["publishedAt"].replace("Z", "+00:00"))
        age = (now - t).total_seconds() / 60
        if age > MAX_DAYS * 1440 or not due(cid, age):
            continue
        text = s["textDisplay"].strip()
        if not text or SKIP_WORDS.search(text):
            continue
        if SENSITIVE.search(text) or len(text) > 400:
            flagged += 1
            print(f"::notice::FLAG for owner: {cid} | {s['authorDisplayName']}: {text[:120]}")
            continue
        if done >= MAX_PER_RUN:
            break
        author = re.sub(r"^@", "", s["authorDisplayName"]).split()[0][:20]
        reply = gemini(text, author) or random.choice(FALLBACK)
        print(f"{'POST' if LIVE else 'DRY '} {cid} | {text[:80]!r} -> {reply!r}")
        if LIVE:
            try:
                retry(lambda: yt.comments().insert(part="snippet", body={"snippet": {"parentId": cid, "textOriginal": reply}}).execute())
            except Exception as e:
                print(f"::error::reply {cid} failed: {str(e)[:200]}")
                continue
        done += 1
    print(f"summary: replied={done} flagged={flagged} live={LIVE}")


if __name__ == "__main__":
    main()
