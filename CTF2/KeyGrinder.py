"""钥匙粉碎机 Key Grinder —— RSA 私钥重建
协议: HELO <name> / LEAK / PUZ / SUB <m> / QUIT
思路: LEAK 给出 p+q, 由 phi(n)=n-(p+q)+1 得 phi, d=e^-1 mod phi, m=c^d mod n。
"""
import socket, ssl, time, re
from math import gcd, isqrt

HOST = "e8094e96a4e45940824e7349.tcp-ctf2.dasctf.com"
PORT = 9999

def connect():
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    s = socket.create_connection((HOST, PORT), timeout=20)
    ss = ctx.wrap_socket(s, server_hostname=HOST)   # 必须带 SNI
    ss.settimeout(3)
    return ss

def rx(ss, t=2.5):
    buf = b""; end = time.time() + t
    while time.time() < end:
        try:
            d = ss.recv(65536)
            if not d: break
            buf += d
        except socket.timeout:
            break
    return buf.decode("utf-8", "replace")

def tx(ss, cmd, t=2.5):
    ss.sendall((cmd + "\n").encode())
    return rx(ss, t)

def num(pattern, text):
    m = re.search(pattern, text)
    if not m:
        raise SystemExit(f"解析失败: {pattern}\n{text}")
    return int(m.group(1))

def solve_rsa(n, e, c, pq):
    """已知 p+q 时重建私钥"""
    phi = n - pq + 1
    assert phi > 0, "phi 非法, 说明 n 与 p+q 不匹配"
    assert gcd(e, phi) == 1, "e 与 phi 不互素"
    d = pow(e, -1, phi)
    assert (e * d) % phi == 1                      # 自检 1: 模逆关系

    disc = pq * pq - 4 * n                         # 自检 2: 判别式
    assert disc >= 0, "判别式 < 0, n 与 p+q 不自洽"
    r = isqrt(disc)
    if r * r == disc:
        p, q = (pq + r) // 2, (pq - r) // 2
        assert p * q == n                          # 自检 3: 重构一致
        assert (p - 1) * (q - 1) == phi

    m = pow(c, d, n)
    return m, d, phi

def main():
    ss = connect()
    print(rx(ss, 3.5))
    print(tx(ss, "HELO solver"))
    leak = tx(ss, "LEAK"); print(leak)
    puz  = tx(ss, "PUZ");  print(puz)

    n  = num(r"PUZ n = (\d+)", puz)
    e  = num(r"PUZ e = (\d+)", puz)
    c  = num(r"PUZ c = (\d+)", puz)
    pq = num(r"p\+q = (\d+)", leak)

    m, d, phi = solve_rsa(n, e, c, pq)
    print(f"[*] phi = {phi}\n[*] d = {d}\n[*] m = {m}")
    print(tx(ss, f"SUB {m}", 4))
    ss.close()

if __name__ == "__main__":
    main()