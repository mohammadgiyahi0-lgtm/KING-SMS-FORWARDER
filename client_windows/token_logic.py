# -*- coding: utf-8 -*-
"""تصمیم‌گیری درباره‌ی پاسخ احراز هویت سرور (منطق خالص؛ بدون شبکه). هم‌ارز TokenLogic.kt در اندروید.
سرور (device_token_max_age_days) توکن را در ۸۰٪ عمر با token_rotate_due اعلام می‌کند و بعد از انقضا تا ۷ روز فقط /rotate را می‌پذیرد."""


def decide(status, body):
    """'rotate' = همین حالا /rotate بزن · 'revoked' = دسترسی لغو/نامعتبر (جفت‌سازی دوباره) · 'ok' = ادامه.
    status = -1 یعنی خطای شبکه (هیچ‌چیز تغییر نمی‌کند)."""
    body = body if isinstance(body, dict) else {}
    if status == 401:
        return "rotate" if body.get("error") == "token_expired" else "revoked"
    if status == 200 and body.get("token_rotate_due") is True:
        return "rotate"
    return "ok"


def rotate_result(status, body):
    """نتیجه‌ی /rotate: توکن جدید (str) یا None. 'revoked' اگر سرور 401 داد (مهلت تمام شده یا لغو)."""
    body = body if isinstance(body, dict) else {}
    if status == 200 and isinstance(body.get("token"), str) and len(body["token"]) >= 16:
        return body["token"]
    return "revoked" if status == 401 else None
