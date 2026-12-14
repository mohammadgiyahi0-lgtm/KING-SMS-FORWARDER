# -*- coding: utf-8 -*-
"""اجرا: python test_support_links.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import support_links as sl, i18n


def test_links_and_urls():
    assert [h for _, h in sl.LINKS] == ["Kingadminvpnn", "Kingvppnbot", "kingvppnn", "EagleEmpireChat", "KINGRobattbot"]
    assert sl.url("Kingadminvpnn") == "https://t.me/Kingadminvpnn" and sl.url("@kingvppnn") == "https://t.me/kingvppnn"
    for bad in ("", "a b", "x/../y", "javascript:alert(1)", "a", "x" * 40, "ab-cd-ef"):
        try: sl.url(bad); raise AssertionError("باید رد می‌شد: " + bad)
        except ValueError: pass


def test_texts_exist_in_both_languages():
    for lang in ("fa", "en"):
        i18n.set_lang(lang)
        for k, _ in sl.LINKS: assert i18n.t(k) != k, (lang, k)
        assert i18n.t("support_trial") != "support_trial" and i18n.t("tab_support") != "tab_support"
    i18n.set_lang("fa")


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try: fn(); print("PASS", name)
            except AssertionError as e: fails += 1; print("FAIL", name, "—", e)
    print("\nهمه موفق" if not fails else f"\n{fails} ناموفق"); sys.exit(1 if fails else 0)
