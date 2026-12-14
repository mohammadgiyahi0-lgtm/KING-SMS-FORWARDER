# -*- coding: utf-8 -*-
"""اجرا: python test_a.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import activation_logic as a


def test_can_receive():
    assert not a.can_receive("", False) and not a.can_receive("tok", True) and not a.can_receive(None, True)
    assert a.can_receive("tok", False)


def test_error_keys():
    assert a.error_key("invalid_or_expired_code") == "pair_err_code" and a.error_key("shop_inactive") == "pair_err_shop"
    assert a.error_key("rate_limited") == "pair_err_rate"
    assert a.error_key("<b>x</b>") == "pair_err_other" and a.error_key(None) == "pair_err_other" and a.error_key(500) == "pair_err_other"


def test_tab_states():
    names = ("dash", "inbox", "report", "modems", "manual", "set", "support")
    locked = a.tab_states(names, False)
    assert [n for n, s in locked.items() if s == "normal"] == ["set", "support"]
    assert all(s == "normal" for s in a.tab_states(names, True).values())


def test_parse_bot():
    assert a.parse_bot({"bot": {"name": "King VPN", "username": "Kingvppnbot"}}) == "King VPN @Kingvppnbot"
    assert a.parse_bot({"bot": {"username": "Kingvppnbot"}}) == "@Kingvppnbot"
    assert a.parse_bot({"bot": {"name": "X", "username": "a b"}}) == "X"
    assert a.parse_bot({"bot": {"name": "n" * 500}}) == "n" * 60 and a.parse_bot({"bot": {"name": "A\nB"}}) == "AB"
    assert a.parse_bot(None) == "" and a.parse_bot({}) == "" and a.parse_bot({"bot": "x"}) == "" and a.parse_bot({"bot": {"name": None}}) == ""


def test_parse_pair_uri_ok():
    assert a.parse_pair_uri("kingsms://pair?server=https%3A%2F%2Fabc.supabase.co%2Ffunctions%2Fv1%2Fking-sms-server&code=KS-ABCD-EFGH-JKMN") == ("https://abc.supabase.co/functions/v1/king-sms-server", "KSABCDEFGHJKMN")
    assert a.parse_pair_uri("KINGSMS://pair?code=ks-abcd-efgh-jkmn") == ("", "KSABCDEFGHJKMN")
    assert a.host_of("https://abc.supabase.co/functions/v1/x") == "abc.supabase.co"


def test_parse_pair_uri_rejects_unsafe():
    from urllib.parse import quote
    for bad in ("http://x.com", "https://user@evil.com", "https://evil.com@good.com", "javascript:alert(1)", "https://a b.com", "ftp://x"):
        assert a.parse_pair_uri("kingsms://pair?server=" + quote(bad, safe="") + "&code=KSABCDEFGHJKMN") is None, bad
    for bad in ("kingsms://pair?server=https%3A%2F%2Fx.com", "kingsms://pair?code=<script>", "https://pair?code=KSABCDEFGHJKMN", "", None, 5):
        assert a.parse_pair_uri(bad) is None, bad


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try: fn(); print("PASS", name)
            except AssertionError as e: fails += 1; print("FAIL", name, "—", e)
    print("\nهمه موفق" if not fails else f"\n{fails} ناموفق"); sys.exit(1 if fails else 0)


def test_connect_code_roundtrip_and_rejects():
    srv = "https://abc.supabase.co/functions/v1/king-sms-server"
    cc = a.make_connect_code(srv, "KS-ABCD-EFGH-JKMN")
    assert cc.startswith("KSC1.") and "/" not in cc[5:] and "=" not in cc
    assert a.parse_connect_code(cc) == (srv, "KSABCDEFGHJKMN")
    assert a.parse_connect_code("  " + cc + " ") == (srv, "KSABCDEFGHJKMN")
    import base64
    def enc(raw): return "KSC1." + base64.urlsafe_b64encode(raw.encode()).decode().rstrip("=")
    for bad in (enc("http://x.com/f|KSABCDEFGHJKMN"), enc("https://u@evil.com/f|KSABCDEFGHJKMN"), enc("https://x.com/f|<script>"),
                enc("https://x.com/f"), enc("|KSABCDEFGHJKMN"), "KSC1.%%%", "KSC1.", "KS-ABCD-EFGH-JKMN", "kingsms://pair?code=KSABCDEFGHJKMN", "", None, 5):
        assert a.parse_connect_code(bad) is None, bad
