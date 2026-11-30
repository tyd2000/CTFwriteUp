import socket, ssl, re

HOST = "3c1cbb29855a44358e8b1f55.tcp-ctf2.dasctf.com"; PORT = 9999
ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE
raw = socket.create_connection((HOST, PORT), timeout=25)
s = ctx.wrap_socket(raw, server_hostname=HOST)   # 必须带 SNI
s.settimeout(10)

banner = b""
while not banner.endswith(b"\r\n"):
    banner += s.recv(1)
nonce = re.search(rb"\+COURIER/3 ([0-9a-f]{16})", banner).group(1).lower()

BODY_PREFIX = b"caf\xc3\xa9:ok,v1"          # 11 字节
body = BODY_PREFIX + nonce                   # 27 字节
assert len(body) == 27

checksum = "%04x" % (sum(body) & 0xFFFF)
headers = [
    "nonce:" + nonce.decode(),
    "content-length:%d" % len(body),
    "route:relay\\cecho\\c7",                # 线上保持转义形式
    "checksum:" + checksum,
]
hdr = b"\r\n".join(h.encode() for h in headers)
assert sum(len(h.encode()) for h in headers) == 72
payload = hdr + b"\r\n\r\n" + body
assert len(payload) == 109                   # 72 + 6 + 4 + 27

s.sendall(b"%d:" % len(payload) + payload + b",")   # ← 结尾逗号不能少

def recv_exact(sock, n):
    buf = b""
    while len(buf) < n:
        d = sock.recv(n - len(buf))
        if not d:
            raise EOFError
        buf += d
    return buf

head = b""
while not head.endswith(b"\r\n\r\n"):
    head += s.recv(1)
clen = int(re.search(rb"content-length:(\d+)", head).group(1))   # 20
push = recv_exact(s, clen)          # 按长度读满，不扫 NUL
assert recv_exact(s, 1) == b"\x00"  # 帧结束符
vault = push.split(b"\x00", 1)[1]   # b"vault-42"

arg = BODY_PREFIX + b":" + vault + b":" + nonce     # 37 字节
s.sendall(b"*2\r\n$4\r\nSEND\r\n$%d\r\n" % len(arg) + arg + b"\r\n")

resp = s.recv(4096)      # b'$42\r\nCTF2{...}\r\n'
flag = re.search(rb"\$(-?\d+)\r\n(.*?)\r\n", resp, re.S).group(2).decode()
print(flag)