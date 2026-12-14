# -*- coding: utf-8 -*-
"""منطق خالص قفل و فعال‌سازی (هم‌ارز ActivationLogic.kt اندروید): تا کد فعال‌سازیِ ساخته‌ی ربات وارد نشده، برنامه فقط صفحه‌ی تنظیمات و پشتیبانی را باز می‌کند."""
import re

ERROR_KEYS = {
    "invalid_or_expired_code": "pair_err_code", "bad_request": "pair_err_code",
    "shop_inactive": "pair_err_shop", "rate_limited": "pair_err_rate",
}
OTHER_KEY = "pair_err_other"
ALWAYS_OPEN = ("set", "support")
_USER = re.compile(r"^[A-Za-z0-9_]{5,32}$")


def can_receive(has_token, revoked):
    """فقط دستگاه فعال‌شده و لغو‌نشده اجازه‌ی خواندن مودم/ارسال دارد."""
    return bool(has_token) and not revoked


def error_key(err):
    """خطای سرور → کلید متن (متن خام سرور هرگز نمایش داده نمی‌شود)."""
    return ERROR_KEYS.get(err, OTHER_KEY) if isinstance(err, str) else OTHER_KEY


def tab_states(names, paired):
    """حالت هر تب: بدون فعال‌سازی فقط تنظیمات و پشتیبانی باز است."""
    return {n: ("normal" if paired or n in ALWAYS_OPEN else "disabled") for n in names}


def parse_bot(body):
    """پاسخ /pair: bot={name,username} → متن 'نام @کاربری' یا ''. طول‌ها محدود و نویسه‌های کنترلی/نام‌کاربری بد حذف می‌شوند."""
    b = body.get("bot") if isinstance(body, dict) else None
    if not isinstance(b, dict): return ""
    name = "".join(ch for ch in (b.get("name") if isinstance(b.get("name"), str) else "") if ch >= " ")[:60]
    user = b.get("username") if isinstance(b.get("username"), str) and _USER.match(b["username"]) else ""
    return " ".join(x for x in (name, "@" + user if user else "") if x)


_SERVER = re.compile(r"^https://[A-Za-z0-9.-]+(:[0-9]{1,5})?(/[A-Za-z0-9._~/-]*)?$")
_CODE = re.compile(r"^[A-Z0-9]{6,20}$")


def parse_pair_uri(text):
    """kingsms://pair?server=https://…&code=KS-… → (server, code) یا None. فقط https بدون @؛ کد فقط حروف/ارقام. server خالی = سرور تنظیم‌شده."""
    from urllib.parse import parse_qs, urlparse
    t = (text or "").strip() if isinstance(text, str) else ""
    if not t.lower().startswith("kingsms://pair?"): return None
    q = parse_qs(urlparse(t).query)
    code = (q.get("code") or [""])[0].replace("-", "").replace(" ", "").upper()
    if not _CODE.match(code): return None
    server = (q.get("server") or [""])[0].strip().rstrip("/")
    if server and not _SERVER.match(server): return None
    return server, code


_CONNECT_PFX = "KSC1."


def make_connect_code(server, code):
    """«کد اتصال» تک‌رشته‌ای (مثل توکن ربات): KSC1. + base64url(آدرس سرور|کد). ربات آن را می‌سازد؛ لینک نیست."""
    import base64
    raw = f"{server.rstrip('/')}|{code}".encode("utf-8")
    return _CONNECT_PFX + base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def parse_connect_code(text):
    """KSC1.… → (server, code) یا None. آدرس سرور داخل خود کد است؛ فقط https بدون @ و کد فقط حروف/ارقام. هر چیز دیگر None."""
    import base64
    t = (text or "").strip() if isinstance(text, str) else ""
    if not t.startswith(_CONNECT_PFX): return None
    b = t[len(_CONNECT_PFX):]
    try: raw = base64.urlsafe_b64decode(b + "=" * (-len(b) % 4)).decode("utf-8")
    except Exception: return None
    server, sep, code = raw.partition("|")
    server = server.strip().rstrip("/"); code = code.replace("-", "").replace(" ", "").upper()
    if not sep or not _SERVER.match(server) or not _CODE.match(code): return None
    return server, code


def host_of(server):
    return server.replace("https://", "", 1).split("/")[0] if server else ""
