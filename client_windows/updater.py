# -*- coding: utf-8 -*-
"""به‌روزرسانی خودکار: اعتبارسنجی پاسخ heartbeat، تصمیم‌گیری، دانلود امن (فقط https، سقف حجم، SHA-256) و اجرای نصب‌کننده.
منطق تصمیم/راستی‌آزمایی خالص و بدون tkinter است (test_updater.py)."""
import hashlib, os, re, subprocess, sys, tempfile, urllib.request
from typing import NamedTuple, Optional
from urllib.parse import urlparse

MAX_BYTES = 200 * 1024 * 1024
ALLOWED_SCHEMES = ("https",)
_VER = re.compile(r"^\d{1,4}(\.\d{1,4}){0,3}$")
_SHA = re.compile(r"^[0-9a-fA-F]{64}$")


class UpdateError(Exception):
    pass


class UpdateInfo(NamedTuple):
    version: str
    url: str
    sha256: str  # حروف کوچک یا رشته‌ی خالی (یعنی سرور هش نداده)


def ver_tuple(v):
    return tuple(int(x) for x in str(v).split("."))


def is_newer(latest, current):
    try:
        return ver_tuple(latest) > ver_tuple(current)
    except (ValueError, TypeError):
        return False


def valid_url(url):
    try:
        u = urlparse(str(url))
    except ValueError:
        return False
    return u.scheme in ALLOWED_SCHEMES and bool(u.hostname) and not u.username and not u.password and len(str(url)) <= 2048


def parse_update(hb, current):
    """از پاسخ heartbeat. None اگر به‌روزرسانی نیست یا داده نامعتبر/ناامن است (مثلاً http یا هش بدشکل)."""
    if not isinstance(hb, dict) or hb.get("update_available") is not True:
        return None
    ver, url, sha = str(hb.get("latest_version") or ""), str(hb.get("update_url") or ""), str(hb.get("update_sha256") or "").strip()
    if not _VER.match(ver) or not is_newer(ver, current) or not valid_url(url):
        return None
    if sha and not _SHA.match(sha):
        return None  # هش اعلام‌شده ولی بدشکل: مشکوک است، رد می‌شود
    return UpdateInfo(ver, url, sha.lower())


def decide(info, mode):
    """'none' | 'prompt' | 'silent'. حالت silent فقط وقتی هش موجود است؛ بدون هش همیشه پرسش صریح از کاربر."""
    if info is None:
        return "none"
    return "silent" if mode == "silent" and info.sha256 else "prompt"


def may_run(expected_sha, verified, user_confirmed):
    """اجرای نصب‌کننده فقط با هش تأییدشده؛ بدون هش فقط با تأیید صریح کاربر."""
    return bool(verified) if expected_sha else bool(user_confirmed)


class _HttpsOnly(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not valid_url(newurl):
            raise UpdateError("redirect to non-https url refused")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _open_https(url, timeout=30):
    if not valid_url(url):
        raise UpdateError("non-https url refused")
    op = urllib.request.build_opener(_HttpsOnly())
    return op.open(urllib.request.Request(url, headers={"User-Agent": "KingSMS-Updater"}), timeout=timeout)


def download_and_verify(info, user_confirmed=False, max_bytes=MAX_BYTES, open_url=_open_https, dest_dir=None):
    """دانلود به پوشه‌ی موقت، کنترل سقف حجم و SHA-256. مسیر فایل را برمی‌گرداند یا UpdateError می‌دهد.
    نام فایل را سرور تعیین نمی‌کند."""
    if not valid_url(info.url):
        raise UpdateError("non-https url refused")
    if not info.sha256 and not user_confirmed:
        raise UpdateError("no hash and no explicit confirmation")
    d = dest_dir or tempfile.mkdtemp(prefix="kingsms_upd_")
    path = os.path.join(d, f"KingSMS-Setup-{info.version}.exe")
    h, n = hashlib.sha256(), 0
    r = open_url(info.url)
    try:
        cl = r.headers.get("Content-Length") if getattr(r, "headers", None) else None
        if cl and cl.isdigit() and int(cl) > max_bytes:
            raise UpdateError("file too large")
        with open(path, "wb") as f:
            while True:
                chunk = r.read(65536)
                if not chunk:
                    break
                n += len(chunk)
                if n > max_bytes:
                    raise UpdateError("file too large")
                h.update(chunk); f.write(chunk)
    except BaseException:
        _rm(path)
        raise
    finally:
        try: r.close()
        except Exception: pass
    if n == 0:
        _rm(path); raise UpdateError("empty download")
    verified = bool(info.sha256) and h.hexdigest() == info.sha256
    if info.sha256 and not verified:
        _rm(path); raise UpdateError("sha256 mismatch")
    if not may_run(info.sha256, verified, user_confirmed):
        _rm(path); raise UpdateError("not allowed to run")
    return path


def _rm(p):
    try: os.remove(p)
    except OSError: pass


def run_installer(path):
    """اجرای بی‌صدای نصب‌کننده (Inno Setup) و بازگشت؛ فراخواننده باید بلافاصله برنامه را ببندد."""
    if os.name != "nt":
        raise UpdateError("installer can only run on Windows")
    flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    subprocess.Popen([path, "/SILENT", "/CLOSEAPPLICATIONS"], close_fds=True, creationflags=flags)
