# -*- coding: utf-8 -*-
"""منطق خالص تب گزارش: مسیر درخواست و تفسیر امن پاسخ GET /report."""
RANGES = ("today", "yesterday", "7d", "30d")
TOTAL_KEYS = ("received", "confirmed", "needs_review", "rejected", "duplicate", "error", "confirmed_amount")


def report_path(rng):
    if rng not in RANGES:
        raise ValueError("bad range")
    return "/report?range=" + rng


def _int(v):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return 0


def interpret(status, body, exc=None):
    """خروجی: (kind, data). kind یکی از offline | unauthorized | http_error | bad_response | ok."""
    if exc is not None:
        return "offline", None
    if status == 401:
        return "unauthorized", None
    if status != 200:
        return "http_error", {"status": status}
    if not isinstance(body, dict) or body.get("ok") is not True or not isinstance(body.get("totals"), dict):
        return "bad_response", None
    tot = {k: _int(body["totals"].get(k)) for k in TOTAL_KEYS}
    daily = []
    for d in body.get("daily") if isinstance(body.get("daily"), list) else []:
        if isinstance(d, dict):
            daily.append({"date": str(d.get("date", ""))[:10], "received": _int(d.get("received")),
                          "confirmed": _int(d.get("confirmed")), "needs_review": _int(d.get("needs_review"))})
    dev = body.get("device") if isinstance(body.get("device"), dict) else {}
    # from/to سرور ISO به UTC است (شروع روز تهران = ۲۰:۳۰ روز قبل)؛ برای نمایش، تاریخ‌های تهرانِ ردیف‌های روزانه معتبرترند.
    d_from = daily[0]["date"] if daily and daily[0]["date"] else str(body.get("from") or "")[:10]
    d_to = daily[-1]["date"] if daily and daily[-1]["date"] else str(body.get("to") or "")[:10]
    return "ok", {"shop_name": str(body.get("shop_name") or "")[:80], "range": str(body.get("range") or ""),
                  "from": d_from, "to": d_to,
                  "totals": tot, "daily": daily,
                  "queue_size": _int(dev.get("queue_size")), "last_seen_at": str(dev.get("last_seen_at") or "")}
