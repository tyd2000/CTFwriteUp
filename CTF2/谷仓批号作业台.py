import re, json, urllib.request

TARGET = "http://ee37ad5f803e34a7276abcfd.http-ctf2.dasctf.com:80"

def fetch(path, data=None):
    req = urllib.request.Request(TARGET + path)
    body = None
    if data is not None:
        req.add_header("Content-Type", "application/json")
        body = json.dumps(data).encode()
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(req, body, timeout=30) as r:
        return r.read().decode("utf-8", "replace")

html = fetch("/")

def grab(name):
    m = re.search(name + r"\s*=\s*\[([^\]]*)\]", html)
    return [int(x) for x in m.group(1).split(",")]

a, b = grab("_0x51c"), grab("_0x2f8")

code = ""
for i in range(16):
    v = ((a[i] << 1) + a[i] + (b[i] << 2) + b[i]
         + ((i << 3) + (i << 1) + i)) & 255
    code += "%02x" % v

assert len(code) == 32 and re.fullmatch(r"[0-9a-f]{32}", code)
print("code =", code)  # 3b5c57f4695ee0f3d73e1ca31cf301ea
print(fetch("/api/verify", {"code": code}))
# {"ok": true, "flag": "CTF2{39f16e89-af3e-4a0c-ae47-44df00a6c21a}"}