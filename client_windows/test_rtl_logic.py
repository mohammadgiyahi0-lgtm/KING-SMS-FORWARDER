# -*- coding: utf-8 -*-
"""اجرا: python test_rtl_logic.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rtl_logic as r


def test_entry_justify():
    assert r.entry_justify("device_name", True) == "right" and r.entry_justify("operator", True) == "right"
    for k in ("server", "modem_port", "baud", "poll_sec", "retain_days", "queue_alert_threshold"):
        assert r.entry_justify(k, True) == "left", k  # آدرس/عدد همیشه LTR
    assert r.entry_justify("device_name", False) == "left" and r.entry_justify("server", False) == "left"


def test_tab_order():
    names = ("dash", "inbox", "report")
    assert r.tab_order(names, False) == ["dash", "inbox", "report"]
    assert r.tab_order(names, True) == ["report", "inbox", "dash"]
    assert names == ("dash", "inbox", "report")  # ورودی تغییر نمی‌کند


def test_text_justify():
    assert r.text_tag_justify(True) == "right" and r.text_tag_justify(False) == "left"


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try: fn(); print("PASS", name)
            except AssertionError as e: fails += 1; print("FAIL", name, "—", e)
    print("\nهمه موفق" if not fails else f"\n{fails} ناموفق"); sys.exit(1 if fails else 0)
