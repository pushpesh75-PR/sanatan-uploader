import sys,json
from faster_whisper import WhisperModel
import soundfile as sf
inp,out=sys.argv[1:3]
y,sr=sf.read(inp,dtype='float32')
m=WhisperModel('large-v3',device='cpu',compute_type='int8',cpu_threads=4)
P="जय हनुमान ज्ञान गुन सागर, जय कपीस तिहुँ लोक उजागर। जय बजरंगी जय बजरंगी, सिर पर बजरंगी का हाथ, हर मुश्किल में वो है साथ, बोल बजरंगबली की जय। एक छलाँग में सागर पार, लंका में मचा हाहाकार, संजीवनी का पर्वत लाया, लक्ष्मण को फिर प्राण दिलाया। हाथ उठाओ बोलो जय। राम दूत अतुलित बल धामा, अंजनि पुत्र पवनसुत नामा।"
seg,_=m.transcribe(y,language='hi',word_timestamps=True,vad_filter=False,beam_size=5,condition_on_previous_text=False,initial_prompt=P)
res=[]
for s in seg:
    res.append({'s':round(s.start,2),'e':round(s.end,2),'t':s.text.strip(),'w':[[round(w.start,2),round(w.end,2),w.word] for w in (s.words or [])]})
json.dump(res,open(out,'w'),ensure_ascii=False)
print(len(res),'segments')
