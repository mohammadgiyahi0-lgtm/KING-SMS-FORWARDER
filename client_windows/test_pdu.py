# -*- coding: utf-8 -*-
# اجرا:  python test_pdu.py
import math
from datetime import datetime, timedelta, timezone
from pdu import GSM7, assemble, gsm7_unpack, parse_pdu

# ---- انکودر ساده برای ساخت PDU تست (مستقل از دیکودر؛ فقط برای round-trip) ----
def pack7(text):
    v = 0
    for i, ch in enumerate(text): v |= GSM7.index(ch) << (7 * i)
    return v
def enc_alpha(name): return (math.ceil(len(name) * 7 / 4), 0xD0, pack7(name).to_bytes(math.ceil(len(name) * 7 / 8), "little"))
def enc_num(num):
    intl = num.startswith("+"); d = num.lstrip("+"); p = d + ("f" if len(d) % 2 else "")
    return (len(d), 0x91 if intl else 0x81, bytes(int(p[i + 1] + p[i], 16) for i in range(0, len(p), 2)))
def enc_ts(y=26, mo=11, d=19, h=22, mi=55, s=1, tzq=14):
    sw = lambda n: ((n % 10) << 4) | (n // 10)
    t = sw(tzq); return bytes([sw(y), sw(mo), sw(d), sw(h), sw(mi), sw(s), t])
def build(sender, body, ucs2=True, udh=None, addr=None):
    alen, toa, ab = addr or enc_alpha(sender)
    first = 0x04 | (0x40 if udh else 0)
    if ucs2:
        data = (udh or b"") + body.encode("utf-16-be"); udl = len(data); dcs = 8
    else:
        hs = math.ceil(len(udh) * 8 / 7) if udh else 0
        v = (int.from_bytes(udh, "little") if udh else 0) | (pack7(body) << (hs * 7))
        udl = hs + len(body); data = v.to_bytes(math.ceil(udl * 7 / 8), "little"); dcs = 0
    return ("00" + f"{first:02X}{alen:02X}{toa:02X}" + ab.hex() + "00" + f"{dcs:02X}" + enc_ts().hex() + f"{udl:02X}" + data.hex()).upper()
def udh(ref, total, seq): return bytes([5, 0, 3, ref, total, seq])

def eq(a, b, m=""):
    assert a == b, f"{m} got {a!r} want {b!r}"

# ۱) بردار شناخته‌شده‌ی GSM7: «hellohello»
eq(gsm7_unpack(bytes.fromhex("E8329BFD4697D9EC37"), 10), "hellohello", "GSM7 known vector")
# ۲) فرستنده الفبایی + بدنه فارسی UCS2 + منطقه زمانی +3:30
p = parse_pdu(build("BANKNAME", "واریز 1,500,000 ریال کارت ****1234 مانده 9,500,000"))
eq((p["sender"], p["body"]), ("BANKNAME", "واریز 1,500,000 ریال کارت ****1234 مانده 9,500,000"))
eq(p["ts"], "2026-11-19T19:25:01+00:00", "tz")
# ۳) بدنه GSM7 انگلیسی
eq(parse_pdu(build("MYBANK", "Deposit 500,000 IRR", ucs2=False))["body"], "Deposit 500,000 IRR")
# ۴) فرستنده عددی (بین‌المللی و محلی)
eq(parse_pdu(build("", "x", addr=enc_num("+989121234567")))["sender"], "+989121234567")
eq(parse_pdu(build("", "x", addr=enc_num("30001234")))["sender"], "30001234")
# ۵) پیامک چندبخشی UCS2 (به ترتیب معکوس) + GSM7 با UDH
A, B = "واریز 1,500,000 ریال ", "کارت ****1234 مانده 9,500,000"
parts = []
for idx, (seq, txt) in zip((4, 2), ((2, B), (1, A))):
    q = parse_pdu(build("BANKNAME", txt, udh=udh(7, 2, seq))); eq((q["ref"], q["total"], q["seq"]), (7, 2, seq)); q["idx"] = idx; parts.append(q)
res = assemble(parts); eq(len(res), 1); eq(res[0][3], A + B, "multipart join"); eq(sorted(res[0][0]), [2, 4])
g = parse_pdu(build("MYBANK", "Hello world part", ucs2=False, udh=udh(9, 1, 1)))
eq(g["body"], "Hello world part", "GSM7 با UDH")
# ۶) ناقص: منتظر می‌ماند؛ پس از timeout ناقص تحویل می‌شود
first = parse_pdu(build("BANKNAME", A, udh=udh(7, 2, 1))); first["idx"] = 1
soon = datetime.fromisoformat(first["ts"]) + timedelta(minutes=5)
eq(assemble([first], now=soon), [], "ناقص و تازه → صبر")
late = datetime.fromisoformat(first["ts"]) + timedelta(minutes=45)
eq(assemble([first], now=late)[0][3], A, "ناقص و قدیمی → تحویل")
# ۷) پیام تک‌بخشی و فرستنده‌ی حروف کوچک → بزرگ
s = parse_pdu(build("bankname", "سلام")); s["idx"] = 3
eq(assemble([s])[0][:2], ([3], "BANKNAME"))
# ۸) انواع غیر DELIVER (SUBMIT) نادیده گرفته می‌شود
eq(parse_pdu("0011000B911234567890F00008000A00"), None)
print("test_pdu: ALL PASSED")
