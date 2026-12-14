# -*- coding: utf-8 -*-
"""اجرا: python test_token_logic.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import token_logic as t


def test_decide():
    assert t.decide(200, {"token_rotate_due": True}) == "rotate"
    assert t.decide(200, {"token_rotate_due": False}) == "ok" and t.decide(200, {}) == "ok"
    assert t.decide(200, {"token_rotate_due": "yes"}) == "ok"  # فقط true واقعی
    assert t.decide(401, {"error": "token_expired"}) == "rotate"
    assert t.decide(401, {"error": "unauthorized"}) == "revoked" and t.decide(401, {}) == "revoked" and t.decide(401, None) == "revoked"
    assert t.decide(-1, None) == "ok" and t.decide(500, {}) == "ok" and t.decide(403, {"error": "x"}) == "ok"


def test_rotate_result():
    good = "x" * 40
    assert t.rotate_result(200, {"token": good}) == good
    assert t.rotate_result(200, {"token": "short"}) is None and t.rotate_result(200, {}) is None and t.rotate_result(200, None) is None
    assert t.rotate_result(401, {"error": "token_expired"}) == "revoked"
    assert t.rotate_result(500, {}) is None and t.rotate_result(-1, None) is None


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try: fn(); print("PASS", name)
            except AssertionError as e: fails += 1; print("FAIL", name, "—", e)
    print("\nهمه موفق" if not fails else f"\n{fails} ناموفق"); sys.exit(1 if fails else 0)
