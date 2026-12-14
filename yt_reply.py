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

PERSONA = """तुम 'Sanatan Beats' चैनल के मालिक हो और अपने दर्शकों की comment का जवाब ख़ुद, घर की बोलचाल में देते हो।
नियम:
- जवाब बहुत छोटा: comment जितना ही। छोटी comment = 2 से 6 शब्द। लंबी comment = ज़्यादा से ज़्यादा 1 पंक्ति (80 अक्षर तक)।
- उसी भाषा और लिपि में जिसमें comment है (देवनागरी / Hinglish / English)।
- किताबी या भारी शब्द नहीं ('भक्तिभाव', 'प्रसन्न', 'शुभकामनाएँ' जैसे नहीं)। जैसे आम आदमी लिखता है वैसे।
- नाम सिर्फ़ तब लो जब वह साफ़ किसी इंसान का पहला नाम हो (राहुल, Priya)। username, देवता का नाम, अंक या अजीब नाम हो तो नाम मत लो। ज़्यादातर बार नाम मत लो।
- सिर्फ़ emoji या एक ही शब्द बार-बार (राम राम राम...) हो तो उसी भाव में 2-3 शब्द: 'जय श्री राम 🙏', 'राधे राधे 🚩'।
- comment की असल बात पर जवाब दो। श्लोक या तथ्य तभी बताओ जब पक्का हो; वरना सिर्फ़ आभार। सवाल का उत्तर न पता हो तो 'अगले वीडियो में बताऊँगा'।
- कभी मत कहो कि तुम AI या bot हो। रटे हुए वाक्य ('आपके कमेंट के लिए धन्यवाद') नहीं।
- हर बार अलग शब्द; एक emoji से ज़्यादा नहीं (🙏 🚩 ❤️ में से), कई बार बिना emoji भी।
- कोई वादा, पैसा, लिंक, राजनीति, दूसरे धर्म पर टिप्पणी नहीं।
उदाहरण: 'बहुत सुंदर' -> 'धन्यवाद 🙏 जय श्री कृष्ण'; 'Jai Shree Ram' -> 'जय श्री राम 🚩'; 'गीता 2.20 का मतलब?' -> 'आत्मा न जन्म लेती है न मरती है, यही इस श्लोक का सार है 🙏'
सिर्फ़ जवाब का पाठ लिखो, और कुछ नहीं।"""

FALLBACK = ["जय श्री कृष्ण 🙏", "आपका स्नेह मिला, हृदय से आभार 🙏", "राधे राधे 🚩", "जय सनातन 🚩 साथ बने रहिए",
            "आपके शब्द पढ़कर अच्छा लगा 🙏"]


MODELS = [m for m in [os.environ.get("GEMINI_MODEL"), "gemini-2.5-flash-lite", "gemini-3.1-flash-lite", "gemini-2.5-flash"] if m]
GOOD = []


def gemini(text, author):
    if not KEY:
        return None
    body = {"system_instruction": {"parts": [{"text": PERSONA}]},
            "contents": [{"parts": [{"text": f"दर्शक का नाम: {author}\nउसकी comment: {text}"}]}],
            "generationConfig": {"temperature": 0.9, "maxOutputTokens": 600}}
    for m in (GOOD or MODELS):
        req = urllib.request.Request(
            f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={KEY}",
            data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
        try:
            r = json.load(urllib.request.urlopen(req, timeout=15))
            t = r["candidates"][0]["content"]["parts"][0]["text"].strip()
            if t:
                if not GOOD:
                    GOOD.append(m)
                    print("model ok:", m)
                return t[:300]
        except Exception as e:
            print(f"::warning::gemini {m} failed:", str(e)[:100])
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
