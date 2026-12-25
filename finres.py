import os, sys, urllib.request
d = f"finout/{sys.argv[1]}"; os.makedirs(d, exist_ok=True)
urllib.request.urlretrieve("https://i.ytimg.com/vi/dBos1g3R_sU/maxresdefault.jpg", d + "/sib.jpg")
