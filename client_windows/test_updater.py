# -*- coding: utf-8 -*-
"""تست منطق به‌روزرسانی (بدون شبکه). اجرا: python test_updater.py"""
import hashlib
import io
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import updater as u

GOOD = hashlib.sha256(b"installer-bytes").hexdigest()


class FakeResp(io.BytesIO):
    def __init__(self, data, cl=None):
        super().__init__(data); self.headers = {"Content-Length": str(cl)} if cl is not None else {}


def hb(**kw):
    d = {"update_available": True, "latest_version": "1.5.0", "update_url": "https://example.com/KingSMS-Setup-1.5.0.exe", "update_sha256": GOOD}
    d.update(kw); return d


def test_parse_update():
    assert u.parse_update(hb(), "1.4.0") == u.UpdateInfo("1.5.0", "https://example.com/KingSMS-Setup-1.5.0.exe", GOOD)
    assert u.parse_update(hb(update_available=False), "1.4.0") is None
    assert u.parse_update(hb(), "1.5.0") is None and u.parse_update(hb(), "2.0.0") is None
    assert u.parse_update(hb(update_url="http://example.com/a.exe"), "1.4.0") is None  # http رد می‌شود
    assert u.parse_update(hb(update_url="https://user:pw@example.com/a.exe"), "1.4.0") is None
    assert u.parse_update(hb(update_sha256="zz"), "1.4.0") is None  # هش بدشکل مشکوک است
    assert u.parse_update(hb(latest_version="1.5.0; rm"), "1.4.0") is None
    assert u.parse_update(hb(update_sha256=""), "1.4.0").sha256 == ""
    assert u.parse_update(None, "1.4.0") is None and u.parse_update("x", "1.4.0") is None


def test_decide_and_may_run():
    with_hash = u.UpdateInfo("1.5.0", "https://e.com/a.exe", GOOD); no_hash = u.UpdateInfo("1.5.0", "https://e.com/a.exe", "")
    assert u.decide(None, "silent") == "none"
    assert u.decide(with_hash, "silent") == "silent" and u.decide(with_hash, "prompt") == "prompt"
    assert u.decide(no_hash, "silent") == "prompt"  # بدون هش هرگز بی‌صدا نصب نمی‌شود
    assert u.may_run(GOOD, True, False) and not u.may_run(GOOD, False, True)
    assert u.may_run("", False, True) and not u.may_run("", False, False)


def test_download_ok_and_filename():
    d = tempfile.mkdtemp()
    p = u.download_and_verify(u.UpdateInfo("1.5.0", "https://e.com/x", GOOD), open_url=lambda _: FakeResp(b"installer-bytes"), dest_dir=d)
    assert os.path.basename(p) == "KingSMS-Setup-1.5.0.exe" and open(p, "rb").read() == b"installer-bytes"


def test_download_rejections_leave_no_file():
    for info, body, kw in (
        (u.UpdateInfo("1.5.0", "https://e.com/x", GOOD), b"tampered", {}),                   # هش نمی‌خواند
        (u.UpdateInfo("1.5.0", "https://e.com/x", ""), b"data", {}),                        # بدون هش و بدون تأیید
        (u.UpdateInfo("1.5.0", "http://e.com/x", GOOD), b"installer-bytes", {}),            # http
        (u.UpdateInfo("1.5.0", "https://e.com/x", GOOD), b"", {}),                          # خالی
    ):
        d = tempfile.mkdtemp()
        try:
            u.download_and_verify(info, open_url=lambda _: FakeResp(body), dest_dir=d, **kw)
            raise AssertionError("باید رد می‌شد")
        except u.UpdateError:
            pass
        assert os.listdir(d) == [], os.listdir(d)


def test_download_size_cap_and_user_confirm():
    d = tempfile.mkdtemp()
    for resp in (FakeResp(b"x" * 10, cl=10_000), FakeResp(b"x" * 10_000)):  # هم با Content-Length هم بدون آن
        try:
            u.download_and_verify(u.UpdateInfo("1.5.0", "https://e.com/x", GOOD), max_bytes=100, open_url=lambda _, r=resp: r, dest_dir=d)
            raise AssertionError("باید رد می‌شد")
        except u.UpdateError:
            pass
    assert os.listdir(d) == []
    p = u.download_and_verify(u.UpdateInfo("1.5.0", "https://e.com/x", ""), user_confirmed=True, open_url=lambda _: FakeResp(b"abc"), dest_dir=d)
    assert os.path.exists(p)


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn(); print("PASS", name)
            except AssertionError as e:
                fails += 1; print("FAIL", name, "—", e)
    print("\nهمه موفق" if not fails else f"\n{fails} ناموفق")
    sys.exit(1 if fails else 0)
