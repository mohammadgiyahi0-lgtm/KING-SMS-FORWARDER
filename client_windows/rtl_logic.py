# -*- coding: utf-8 -*-
"""چیدمان راست‌به‌چپ (منطق خالص، قابل‌تست بدون tkinter)."""

# فیلدهایی که محتوایشان همیشه چپ‌به‌راست است (آدرس، پورت، عدد)؛ حتی در رابط فارسی چپ‌چین می‌مانند.
LTR_FIELDS = frozenset({"server", "modem_port", "baud", "poll_sec", "retain_days", "queue_alert_threshold", "sender", "code"})


def entry_justify(key, rtl):
    """justify ورودی متنی: فیلدهای LTR همیشه 'left'؛ بقیه در حالت RTL 'right'."""
    return "left" if (not rtl or key in LTR_FIELDS) else "right"


def tab_order(names, rtl):
    """در RTL تب اول باید در سمت راست باشد؛ Notebook فقط چپ‌به‌راست می‌چیند، پس ترتیب وارونه و تب اول انتخاب می‌شود."""
    names = list(names)
    return names[::-1] if rtl else names


def text_tag_justify(rtl):
    """justify متن چندخطی پیامک دستی: متن پیامک بانکی فارسی است، پس در RTL راست‌چین."""
    return "right" if rtl else "left"
