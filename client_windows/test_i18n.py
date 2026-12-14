# -*- coding: utf-8 -*-
"""تست i18n: هم‌خوانی دو زبان، پوشش همه‌ی کلیدهای استفاده‌شده در کلاینت، و قفل نسخه‌ی رضایت‌نامه.
اجرا: python -I test_i18n.py   (نیازی به tkinter/شبکه ندارد)"""
import hashlib
import os
import re
import string
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import i18n
import report_logic
from version import CONSENT_VERSION

HERE = os.path.dirname(os.path.abspath(__file__))
# با تغییر هر متن consent_* این مقدار و CONSENT_VERSION (version.py) را با هم تغییر دهید.
CONSENT_PINS = {1: "7ecb94607caaf8f8"}


def placeholders(s):
    return {f for _, f, _, _ in string.Formatter().parse(s) if f}


def consent_hash():
    h = hashlib.sha256()
    for lang in i18n.LANGS:
        for k in sorted(k for k in i18n.STRINGS[lang] if k.startswith("consent_")):
            h.update(f"{lang}:{k}={i18n.STRINGS[lang][k]}\n".encode("utf-8"))
    return h.hexdigest()[:16]


def used_keys():
    """کلیدهای ثابت t("...") + همه‌ی کلیدهای پویا (پیشوند + مقدارهای شناخته‌شده)."""
    src = open(os.path.join(HERE, "king_sms_client.py"), encoding="utf-8").read()
    keys = set(re.findall(r'\bt\(\s*"([a-z0-9_]+)"', src))
    keys.discard("")
    dyn = {
        "tab_": ("dash", "inbox", "report", "modems", "manual", "set"),
        "d_": ("shop", "device", "srv", "modem", "queue", "sync", "err"),
        "col_": ("time", "sender", "source", "local", "server"),
        "rng_": report_logic.RANGES,
        "rep_": report_logic.TOTAL_KEYS + ("date", "received", "confirmed", "needs_review"),
        "rep_err_": ("offline", "unauthorized", "http_error", "bad_response"),
        "mcol_": ("port", "name", "model", "status", "signal", "last_rx", "default"),
        "ms_": ("ok", "no_sim", "error", "off"),
        "loc_": ("pending", "sent", "rejected"),
        "srv_": ("unknown", "ok", "down"),
        "srv_st_": ("received", "recorded", "needs_review", "confirmed", "rejected", "duplicate", "error"),
        "n_": ("sms_received", "net_lost", "net_restored", "queue_full", "loop_stopped", "modem_error"),
    }
    for p, vals in dyn.items():
        keys |= {p + v for v in vals}
    import support_links
    import activation_logic
    keys |= {k for k, _ in support_links.LINKS} | {"tab_support"} | set(activation_logic.ERROR_KEYS.values()) | {activation_logic.OTHER_KEY}
    keys |= {"consent_h_read", "consent_p_read", "consent_h_sent", "consent_p_sent", "consent_h_local", "consent_p_local"}
    # پیشوندهای ناقص (مثل "tab_" که به‌تنهایی کلید نیستند) از نتیجه‌ی regex حذف شوند
    return {k for k in keys if not k.endswith("_") and k not in ("d", "col", "rng", "tab")}


def test_same_keys():
    assert set(i18n.FA) == set(i18n.EN), sorted(set(i18n.FA) ^ set(i18n.EN))


def test_no_empty_text():
    for lang in i18n.LANGS:
        for k, v in i18n.STRINGS[lang].items():
            assert isinstance(v, str) and v.strip(), (lang, k)


def test_placeholders_match():
    for k in i18n.FA:
        assert placeholders(i18n.FA[k]) == placeholders(i18n.EN[k]), k


def test_every_used_key_exists():
    missing = sorted(k for k in used_keys() if k not in i18n.FA)
    assert not missing, missing


def test_no_dead_keys():
    dead = sorted(k for k in i18n.FA if k not in used_keys())
    assert not dead, dead


def test_t_and_fallbacks():
    i18n.set_lang("en")
    assert i18n.t("saved") == "Saved." and i18n.get_lang() == "en" and not i18n.is_rtl()
    assert i18n.t("no_such_key") == "no_such_key"
    assert i18n.t("queue_line", p=1, s=2, r=3) == "Pending: 1 · Sent: 2 · Rejected: 3"
    assert i18n.t("queue_line", p=1) == i18n.EN["queue_line"]  # پارامتر کم → بدون استثنا
    i18n.set_lang("xx")
    assert i18n.get_lang() == "fa" and i18n.is_rtl()
    i18n.set_lang(None)
    assert i18n.get_lang() == "fa"


def test_num():
    i18n.set_lang("en"); assert i18n.num(1234567) == "1,234,567" and i18n.num("x") == "—" and i18n.num(None) == "—"
    i18n.set_lang("fa"); assert i18n.num(1234) == "۱٬۲۳۴" and i18n.num(0) == "۰"


def test_consent_version_pinned():
    assert CONSENT_VERSION in CONSENT_PINS, "برای CONSENT_VERSION جدید مقدار هش را در CONSENT_PINS اضافه کنید"
    assert consent_hash() == CONSENT_PINS[CONSENT_VERSION], (
        f"متن رضایت‌نامه عوض شده ولی CONSENT_VERSION افزایش نیافته (هش فعلی: {consent_hash()})")


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn(); print("PASS", name)
            except AssertionError as e:
                fails += 1; print("FAIL", name, "—", e)
    print(f"\n{'همه موفق' if not fails else str(fails) + ' ناموفق'}")
    sys.exit(1 if fails else 0)
