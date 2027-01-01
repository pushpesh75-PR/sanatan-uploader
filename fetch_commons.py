import os, urllib.request
os.makedirs("photos",exist_ok=True)
for f,u in {"note100.jpg":"100.jpg","note20.jpg":"20-note-fronth.jpg","note10.jpg":"10Front.jpg"}.items():
    d=urllib.request.urlopen(urllib.request.Request("https://paisaboltahai.rbi.org.in/images/"+u,headers={"User-Agent":"Mozilla/5.0"}),timeout=60).read()
    open("photos/"+f,"wb").write(d); print(f,len(d))
