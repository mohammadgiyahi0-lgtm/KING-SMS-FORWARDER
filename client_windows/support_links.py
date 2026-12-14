# -*- coding: utf-8 -*-
"""پیوندهای پشتیبانی و ارتباط با مدیریت (تنها منبع؛ داشبورد/اندروید همین فهرست را تکرار می‌کنند و تست سرور آن‌ها را با این فایل مقایسه می‌کند)."""
import re

# (کلید متن در i18n، شناسه‌ی تلگرام)
LINKS = (
    ("support_admin", "Kingadminvpnn"),
    ("support_shop", "Kingvppnbot"),
    ("support_channel", "kingvppnn"),
    ("support_group", "EagleEmpireChat"),
    ("support_bot2", "KINGRobattbot"),
)
_OK = re.compile(r"^[A-Za-z0-9_]{5,32}$")


def url(handle):
    """آدرس t.me فقط برای شناسه‌ی معتبر؛ وگرنه ValueError (هرگز رشته‌ی دلخواه باز نمی‌شود)."""
    h = handle[1:] if handle.startswith("@") else handle
    if not _OK.match(h): raise ValueError("bad handle")
    return "https://t.me/" + h
