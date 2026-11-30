#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import re
BASE = r"E:\Repositories\CTFwriteUp\CTF2\VaultPin 证书轮换备份固定分析"

def load_data(path):
    mem = bytearray(4096); labels = {}; cur = 0
    for raw in open(path, encoding="utf-8"):
        line = raw.split("#")[0].strip()
        if not line: continue
        m = re.match(r"^(\w+):\s*(.*)$", line)
        if m:
            labels[m.group(1)] = cur; line = m.group(2).strip()
        for tok in re.finditer(r"\.(org|word|ascii)\s+(\S+)", line):
            kind, v = tok.group(1), tok.group(2)
            if kind == "org":   cur = int(v, 0)
            elif kind == "word":
                mem[cur:cur+4] = (int(v, 0) & 0xFFFFFFFF).to_bytes(4, "big"); cur += 4
            else:
                s = v.strip('"'); mem[cur:cur+len(s)] = s.encode(); cur += len(s)
    return mem, labels

def load_code(path):
    code = {}
    for raw in open(path, encoding="utf-8"):
        m = re.match(r"^0x([0-9A-Fa-f]+)\s{2,}(.+?)\s*$", raw.rstrip("\n"))
        if not m: continue
        op, _, args = m.group(2).strip().partition(" ")
        code[int(m.group(1), 16)] = (op.upper(), [a.strip() for a in args.split(",") if a.strip()])
    return code

def val(tok, r):
    tok = tok.strip()
    if re.fullmatch(r"r[0-7]", tok): return r[int(tok[1])]
    return int(tok, 0) & 0xFFFFFFFF

def run(mem, code, max_steps=100000):
    r = [0]*8; pc = 0; out = bytearray(); flags = 0
    for _ in range(max_steps):
        op, a = code[pc]; nxt = pc + 1
        if op == "LDI":   r[int(a[0][1])] = int(a[1], 0) & 0xFFFFFFFF
        elif op == "MOV": r[int(a[0][1])] = val(a[1], r)
        elif op in ("LDW", "LDB"):
            m = re.match(r"\[r(\d)\+(-?(?:0x)?[0-9A-Fa-f]+)\]", a[1])
            addr = (r[int(m.group(1))] + int(m.group(2), 0)) & 0xFFFFFFFF
            r[int(a[0][1])] = (int.from_bytes(mem[addr:addr+4], "big") if op == "LDW" else mem[addr])
        elif op == "ADD": r[int(a[0][1])] = (r[int(a[0][1])] + val(a[1], r)) & 0xFFFFFFFF
        elif op == "SUB": r[int(a[0][1])] = (r[int(a[0][1])] - val(a[1], r)) & 0xFFFFFFFF
        elif op == "AND": r[int(a[0][1])] &= val(a[1], r)
        elif op == "XOR": r[int(a[0][1])] ^= val(a[1], r)
        elif op == "SHL": r[int(a[0][1])] = (r[int(a[0][1])] << int(a[1], 0)) & 0xFFFFFFFF
        elif op == "SHR": r[int(a[0][1])] >>= int(a[1], 0)
        elif op == "CMP":
            x, y = r[int(a[0][1])], val(a[1], r)
            sx = x - (1 << 32) if x & 0x80000000 else x
            sy = y - (1 << 32) if y & 0x80000000 else y
            flags = (sx > sy) - (sx < sy)
        elif op in ("JMP", "JZ", "JNZ", "JLT", "JGT"):
            take = {"JMP": True, "JZ": flags == 0, "JNZ": flags != 0,
                    "JLT": flags < 0, "JGT": flags > 0}[op]
            if take: nxt = int(a[0], 0)
        elif op == "OUTB": out.append(r[int(a[0][1])] & 0xFF)
        elif op == "HALT": break
        pc = nxt
    return bytes(out)

mem, labels = load_data(BASE + r"\pinset.data")
code = load_code(BASE + r"\vaultpin.dis")
tok = run(mem, code).decode()
assert len(tok) == 32 and re.fullmatch(r"[0-9a-f]{32}", tok)
assert mem[0x94+20:0x94+36] == bytes.fromhex(tok)
print("flag{%s}" % tok)
# flag{9f3a7c21d4e8b6501a2c3d4e5f607182}