# -*- coding: utf-8 -*-
"""رمزگشایی SMS-DELIVER در حالت PDU (GSM 03.40) + ادغام پیامک‌های چندبخشی (UDH/Concatenated).
ماژول خالص و بدون وابستگی؛ تست: python test_pdu.py"""
from datetime import datetime, timedelta, timezone

GSM7 = ("@£$¥èéùìòÇ\nØø\rÅåΔ_ΦΓΛΩΠΨΣΘΞ\x1bÆæßÉ !\"#¤%&'()*+,-./0123456789:;<=>?¡"
        "ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÑÜ§¿abcdefghijklmnopqrstuvwxyzäöñüà")
GSM7_EXT = {0x0A: "\f", 0x14: "^", 0x28: "{", 0x29: "}", 0x2F: "\\", 0x3C: "[", 0x3D: "~", 0x3E: "]", 0x40: "|", 0x65: "€"}


def gsm7_unpack(data: bytes, nsept: int) -> str:
    bits, out, esc = int.from_bytes(data, "little"), [], False
    for i in range(nsept):
        c = (bits >> (7 * i)) & 0x7F
        if esc: out.append(GSM7_EXT.get(c, " ")); esc = False
        elif c == 0x1B: esc = True
        else: out.append(GSM7[c])
    return "".join(out)


def _scts(b: bytes) -> str:
    d = [((x & 0x0F) * 10 + (x >> 4)) for x in b[:6]]  # نیبل‌ها جابجا هستند
    tz = b[6]; q = (tz & 0x07) * 10 + (tz >> 4); sign = -1 if tz & 0x08 else 1
    local = datetime(2000 + d[0], d[1], d[2], d[3], d[4], d[5])
    return (local - timedelta(minutes=sign * q * 15)).replace(tzinfo=timezone.utc).isoformat()


def parse_pdu(hexs: str):
    """SMS-DELIVER → dict(sender, ts, body, ref, total, seq) یا None (برای انواع دیگر)."""
    b = bytes.fromhex(hexs.strip()); i = 1 + b[0]  # طول SMSC
    first = b[i]; i += 1
    if first & 3 != 0: return None  # فقط SMS-DELIVER
    udhi = bool(first & 0x40)
    alen, toa = b[i], b[i + 1]; i += 2
    n = (alen + 1) // 2; addr = b[i:i + n]; i += n
    if (toa & 0x70) == 0x50: sender = gsm7_unpack(addr, alen * 4 // 7)  # فرستنده الفبایی (نام بانک)
    else:
        sender = "".join(f"{x & 0xF:x}{x >> 4:x}" for x in addr).rstrip("f")[:alen]
        if (toa & 0x70) == 0x10: sender = "+" + sender
    dcs = b[i + 1]; i += 2
    ts = _scts(b[i:i + 7]); i += 7
    udl = b[i]; i += 1; ud = b[i:]
    alpha = (dcs >> 2) & 3
    if (dcs & 0xF0) == 0xF0: alpha = 1 if dcs & 4 else 0
    ref = total = seq = None; hdr = 0
    if udhi:
        udhl = ud[0]; hdr = udhl + 1; j = 1
        while j + 1 < hdr:
            iei, ln = ud[j], ud[j + 1]; data = ud[j + 2:j + 2 + ln]
            if iei == 0 and ln == 3: ref, total, seq = data[0], data[1], data[2]
            elif iei == 8 and ln == 4: ref, total, seq = (data[0] << 8) | data[1], data[2], data[3]
            j += 2 + ln
    if alpha == 2: body = ud[hdr:udl].decode("utf-16-be", errors="replace")  # UCS2 (فارسی)
    elif alpha == 0:
        hs = -(-hdr * 8 // 7) if hdr else 0  # تعداد septet هدر
        body = gsm7_unpack(ud, udl)[hs:]
    else: body = ud[hdr:udl].decode("latin-1")
    return {"sender": sender, "ts": ts, "body": body, "ref": ref, "total": total, "seq": seq}


def assemble(parts, now=None, timeout=1800):
    """ادغام بخش‌ها. خروجی: [(indices, SENDER, ts, body)].
    پیام چندبخشی ناقص تا timeout (پیش‌فرض ۳۰ دقیقه از زمان ارسال) منتظر می‌ماند و از مودم پاک نمی‌شود؛
    پس از آن به‌صورت ناقص تحویل می‌شود تا در سرور «نیازمند بررسی» شود."""
    now = now or datetime.now(timezone.utc); out, groups = [], {}
    for p in parts:
        if p.get("total") and p["total"] > 1: groups.setdefault((p["sender"], p["ref"], p["total"]), []).append(p)
        else: out.append(([p["idx"]], p["sender"].upper(), p["ts"], p["body"]))
    for (snd, _ref, total), ps in groups.items():
        by = {p["seq"]: p for p in ps}
        oldest = min(datetime.fromisoformat(p["ts"]) for p in ps)
        if len(by) == total or (now - oldest).total_seconds() > timeout:
            ordered = [by[k] for k in sorted(by)]
            out.append(([p["idx"] for p in ps], snd.upper(), ordered[0]["ts"], "".join(p["body"] for p in ordered)))
    return out
