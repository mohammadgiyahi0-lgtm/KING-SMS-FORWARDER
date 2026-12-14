# -*- coding: utf-8 -*-
"""
KING SMS CONNECT — کلاینت ویندوز (مودم 4G / ورود دستی)
- دریافت پیامک فقط از فرستنده‌های مجاز بانکی (لیست از سرور گرفته می‌شود)
- ذخیره محلی رمزگذاری‌شده (Windows DPAPI) + صف ارسال پایدار (SQLite) با تلاش مجدد
- اتصال مستقیم به سرور؛ هیچ ارتباطی با کلاینت اندروید ندارد
- ok از سرور یعنی «ثبت شد»؛ تأیید پرداخت فقط از وضعیت server_status سرور نمایش داده می‌شود
اجرا:  py king_sms_client.py
"""
import base64, ctypes, ctypes.wintypes as wt, hashlib, json, logging, logging.handlers, os, re, socket, sqlite3, sys, threading, time
from datetime import datetime, timedelta, timezone
import tkinter as tk
from tkinter import messagebox, ttk

import requests

import webbrowser
import activation_logic, branding, i18n, modem_logic, report_logic, rtl_logic, support_links, token_logic, updater
from i18n import t
from notify_logic import NotifyState
from pdu import assemble, parse_pdu
from version import CONSENT_VERSION, VERSION

APP = "KingSMS"
DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), APP)
os.makedirs(DIR, exist_ok=True)
CFG_PATH, DB_PATH = os.path.join(DIR, "config.json"), os.path.join(DIR, "queue.db")
SERVICE_RE = re.compile(r"^(?:[A-Za-z][A-Za-z0-9 ._-]{1,31}|\d{3,8})$")  # فقط فرستنده‌ی «سرویس»؛ شماره موبایل افراد هرگز
logging.basicConfig(handlers=[logging.handlers.RotatingFileHandler(os.path.join(DIR, "app.log"), maxBytes=500_000, backupCount=3, encoding="utf-8")],
                    level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("king")  # هرگز متن پیامک، توکن یا شماره کارت را لاگ نکنید

# ---------------------------------------------------------------- رمزنگاری محلی (DPAPI)
class _BLOB(ctypes.Structure):
    _fields_ = [("cbData", wt.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

def _dpapi(data: bytes, protect: bool) -> bytes:
    if os.name != "nt":  # فقط برای توسعه/تست روی سیستم‌های غیر ویندوز
        return data
    buf = ctypes.create_string_buffer(data, len(data))
    inb, out = _BLOB(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), _BLOB()
    fn = ctypes.windll.crypt32.CryptProtectData if protect else ctypes.windll.crypt32.CryptUnprotectData
    if not fn(ctypes.byref(inb), None, None, None, None, 0, ctypes.byref(out)):
        raise OSError("DPAPI failed")
    try:
        return ctypes.string_at(out.pbData, out.cbData)
    finally:
        ctypes.windll.kernel32.LocalFree(out.pbData)

enc = lambda s: base64.b64encode(_dpapi(s.encode(), True)).decode()
dec = lambda s: _dpapi(base64.b64decode(s), False).decode()

# ---------------------------------------------------------------- تنظیمات
DEFAULTS = {"server": "", "token_enc": "", "device_id": "", "bot": "", "device_name": "PC-1", "operator": "", "modem_enabled": False,
            "modem_port": "", "baud": 115200, "poll_sec": 20, "retain_days": 30, "allowed_senders": [], "revoked": False,
            "theme": "light", "autostart": False, "notify": True,
            "lang": "fa", "consent_version": 0, "consent_accepted_at": "", "shop_name": "", "default_modem": "",
            "queue_alert_threshold": 100, "update_mode": "prompt"}  # update_mode: prompt | silent

def load_cfg():
    try:
        with open(CFG_PATH, encoding="utf-8") as f:
            return {**DEFAULTS, **json.load(f)}
    except Exception:
        return dict(DEFAULTS)

def save_cfg(c):
    with open(CFG_PATH, "w", encoding="utf-8") as f:
        json.dump(c, f, ensure_ascii=False, indent=1)

# ---------------------------------------------------------------- صف محلی (SQLite)
class Queue:
    def __init__(self):
        self.lock = threading.Lock()
        self.db = sqlite3.connect(DB_PATH, check_same_thread=False)
        self.db.execute("""create table if not exists q(id integer primary key, client_id text unique, sender text,
            body_enc text, received_at text, source text, entered_by text, status text default 'pending',
            attempts int default 0, next_try real default 0, server_status text, last_error text, created real, modem_id text)""")
        try: self.db.execute("alter table q add column modem_id text")  # مهاجرت نسخه‌های قبلی
        except sqlite3.OperationalError: pass
        self.db.commit()

    def add(self, sender, body, received_at, source, entered_by="", modem_id=""):
        cid = hashlib.sha256(f"{sender}|{received_at}|{body}".encode()).hexdigest()
        with self.lock:
            try:
                self.db.execute("insert into q(client_id,sender,body_enc,received_at,source,entered_by,created,modem_id) values(?,?,?,?,?,?,?,?)",
                                (cid, sender, enc(body), received_at, source, entered_by, time.time(), modem_id))
                self.db.commit()
                return True
            except sqlite3.IntegrityError:
                return False  # تکراری محلی

    def due(self, n=20):
        with self.lock:
            return self.db.execute("select id,client_id,sender,body_enc,received_at,source,entered_by,attempts,modem_id from q "
                                   "where status='pending' and next_try<=? order by id limit ?", (time.time(), n)).fetchall()

    def mark(self, id_, status, server_status=None, err=None, attempts=None):
        with self.lock:
            nt = time.time() + min(5 * 2 ** (attempts or 0), 900)
            self.db.execute("update q set status=?,server_status=coalesce(?,server_status),last_error=?,attempts=coalesce(?,attempts),next_try=? where id=?",
                            (status, server_status, err, attempts, nt if status == "pending" else 0, id_))
            self.db.commit()

    def counts(self):
        with self.lock:
            return dict(self.db.execute("select status,count(*) from q group by status").fetchall())

    def recent(self, n=100):
        with self.lock:
            return self.db.execute("select received_at,sender,source,status,server_status,last_error from q order by id desc limit ?", (n,)).fetchall()

    def cleanup(self, days):
        with self.lock:
            self.db.execute("delete from q where status in ('sent','rejected') and created<?", (time.time() - days * 86400,))
            self.db.commit()

# ---------------------------------------------------------------- مودم (دستورات AT، حالت PDU)
class Modem:
    """خواندن در حالت PDU: فرستنده الفبایی، UCS2 فارسی و پیامک‌های چندبخشی درست ادغام می‌شوند (pdu.py)."""
    def __init__(self, port, baud):
        import serial
        self.s = serial.Serial(port, baud, timeout=1)
        for c in ("AT", "ATE0", "AT+CMGF=0"):  # 0 = PDU
            self.cmd(c)

    def cmd(self, c, wait=3.0):
        self.s.reset_input_buffer()
        self.s.write((c + "\r").encode())
        buf, end = b"", time.time() + wait
        while time.time() < end:
            buf += self.s.read(256)
            if buf.rstrip().endswith((b"OK", b"ERROR")) or b"+CMS ERROR" in buf:
                break
        out = buf.decode(errors="ignore")
        if re.search(r"^(ERROR|\+CM[SE] ERROR.*)\s*$", out, re.M):  # فقط خط خطا، نه کلمه ERROR داخل متن
            raise IOError(out.strip()[-80:])
        return out

    def read_all(self):
        """خروجی: [(شاخص‌ها، فرستنده، زمان UTC، متن)] — چندبخشی‌ها ادغام شده‌اند؛ ناقص‌ها روی مودم می‌مانند."""
        lines, parts = self.cmd("AT+CMGL=4", 10).splitlines(), []
        for i, ln in enumerate(lines):
            m = re.match(r"\+CMGL:\s*(\d+),(\d+),[^,]*,(\d+)", ln)
            if m and i + 1 < len(lines):
                try: p = parse_pdu(lines[i + 1].strip())
                except Exception: p = None
                if p: p["idx"] = int(m.group(1)); parts.append(p)
        return assemble(parts)

    def delete(self, idx):
        self.cmd(f"AT+CMGD={idx}")

    def info(self):
        sig = re.search(r"\+CSQ:\s*(\d+)", self.cmd("AT+CSQ"))
        v = int(sig.group(1)) if sig else 99
        return {"signal": None if v == 99 else -113 + 2 * v, "sim": "READY" in self.cmd("AT+CPIN?")}

    def identity(self):
        """سازنده/مدل مودم با AT+CGMI و AT+CGMM (خطا → رشته‌ی خالی)."""
        out = {}
        for k, c in (("manufacturer", "AT+CGMI"), ("model", "AT+CGMM")):
            try: out[k] = modem_logic.parse_identity(self.cmd(c), c)
            except Exception: out[k] = ""
        return out

    def close(self):
        try: self.s.close()
        except Exception: pass

# ---------------------------------------------------------------- سرویس پس‌زمینه
class Core:
    def __init__(self):
        self.cfg, self.q = load_cfg(), Queue()
        self.modems, self.mstat, self.msig = {}, {}, {}  # چند مودم، هرکدام با شناسه مستقل (نام پورت)
        self.modem_status, self.signal = "off", None
        self.server_ok, self.last_sync, self.last_error = None, None, ""
        self.stop, self.lock = threading.Event(), threading.Lock()
        self.alert = None  # پیام هشدار برای UI
        self.update_required = False  # سرور اعلام کرده نسخه این برنامه قدیمی است
        self.update_info = None  # updater.UpdateInfo معتبر از آخرین heartbeat
        self.mident, self.last_rx = {}, {}  # هویت مودم و زمان آخرین دریافت هر مودم (UTC ISO)
        self.rx_count = 0  # شمارنده‌ی پیامک‌های تازه‌ثبت‌شده (برای اعلان تجمیعی)
        self.mlock = threading.RLock()  # دسترسی سریالی به پورت‌های مودم (حلقه‌ی پس‌زمینه + UI)
        self.loop_beat, self.thread = time.time(), None

    def token(self):
        try: return dec(self.cfg["token_enc"]) if self.cfg["token_enc"] else ""
        except Exception: return ""

    def call(self, method, path, body=None, token=None):
        r = requests.request(method, self.cfg["server"].rstrip("/") + path, json=body, timeout=15,
                             headers={"authorization": "Bearer " + (token if token is not None else self.token())})
        try: j = r.json()
        except Exception: j = {}
        return r.status_code, j

    def pair(self, code, name):
        r = requests.post(self.cfg["server"].rstrip("/") + "/pair", timeout=15, json={
            "code": code, "name": name, "platform": "windows", "app_version": VERSION, "os_version": sys.platform})
        j = r.json()
        if r.status_code != 200: raise RuntimeError(j.get("error", r.status_code))
        self.cfg.update(token_enc=enc(j["token"]), device_id=j["device_id"], device_name=name, revoked=False,
                        allowed_senders=j.get("allowed_senders", []), shop_name="", bot=activation_logic.parse_bot(j))
        save_cfg(self.cfg); log.info("device paired")

    def unpair_local(self):
        """فقط جفت‌سازی محلی را پاک می‌کند (توکن/شناسه/نام فروشگاه). صف ارسال و سوابق دست‌نخورده می‌مانند."""
        self.cfg.update(token_enc="", device_id="", shop_name="", bot="", revoked=False, allowed_senders=[])
        save_cfg(self.cfg); self.update_info = None; log.info("device unpaired locally")

    def fetch_report(self, rng):
        """(kind, data) — kind: unpaired | offline | unauthorized | http_error | bad_response | ok. نام فروشگاه را در cfg کش می‌کند."""
        if not self.token() or not self.cfg["server"]: return "unpaired", None
        try: s, j = self.call("GET", report_logic.report_path(rng))
        except requests.RequestException as e: return report_logic.interpret(None, None, e)
        kind, data = report_logic.interpret(s, j)
        if kind == "ok" and data["shop_name"] and data["shop_name"] != self.cfg.get("shop_name"):
            self.cfg["shop_name"] = data["shop_name"]; save_cfg(self.cfg)
        return kind, data

    def default_modem(self): return modem_logic.default_port(self.ports(), self.cfg.get("default_modem", ""))

    def modems_payload(self):
        return modem_logic.build_modems(self.ports() if self.cfg["modem_enabled"] else [], self.mstat, self.msig, self.mident,
                                        self.last_rx, self.cfg.get("default_modem", ""))

    def rotate(self):
        """توکن را عوض می‌کند؛ True موفق. اگر سرور ۴۰۱ بدهد (مهلت تمام) دسترسی لغو‌شده علامت می‌خورد."""
        try: s, j = self.call("POST", "/rotate", {})
        except requests.RequestException: return False
        r = token_logic.rotate_result(s, j)
        if r == "revoked": self._revoked(); return False
        if r is None: return False
        self.cfg["token_enc"] = enc(r); save_cfg(self.cfg); log.info("token rotated"); return True

    def _auth_reply(self, s, j):
        """پاسخ احراز هویت: 'ok' ادامه · 'stop' این دور را رها کن (لغو شد یا توکن عوض شد)."""
        d = token_logic.decide(s, j)
        if d == "revoked": self._revoked(); return "stop"
        if d == "rotate": self.rotate(); return "ok" if s == 200 else "stop"  # با ۴۰۱، پس از چرخش دور بعد دوباره تلاش می‌شود
        return "ok"

    # --- مودم‌ها (یک یا چند مودم؛ پورت‌ها با کاما)
    def ports(self):
        return [p.strip() for p in str(self.cfg["modem_port"]).split(",") if p.strip()]

    def _ingest(self, port, m):
        """پیامک‌های مجاز را در صف محلی می‌گذارد و فقط همان‌ها را از مودم پاک می‌کند. (جدید، پاک‌شده، باقی‌مانده)"""
        allowed, new, deleted, kept = {s.upper() for s in self.cfg["allowed_senders"]}, 0, 0, 0
        if not activation_logic.can_receive(self.token(), self.cfg["revoked"]): return 0, 0, 0  # قفل: بدون فعال‌سازی ربات، مودم خوانده/پاک نمی‌شود
        for idxs, sender, ts, body in m.read_all():
            if sender in allowed:  # پیامک شخصی هرگز ذخیره نمی‌شود
                if self.q.add(sender, body, ts, "modem", modem_id=port):  # منبع با شناسه مودم ثبت می‌شود
                    new += 1; self.rx_count += 1; self.last_rx[port] = datetime.now(timezone.utc).isoformat()
                for i in idxs: m.delete(i); deleted += 1  # حذف (همه بخش‌ها) فقط بعد از ثبت امن محلی (add استثنا نداد)
            else: kept += len(idxs)
        return new, deleted, kept

    def modem_tick(self):
        with self.mlock:
            self._modem_tick()

    def _modem_tick(self):
        ports = self.ports() if self.cfg["modem_enabled"] else []
        for p in list(self.modems):  # بستن مودم‌هایی که از تنظیمات حذف شده‌اند
            if p not in ports:
                self.modems.pop(p).close(); self.mstat.pop(p, None); self.msig.pop(p, None)
        errs = []
        for port in ports:
            try:
                m = self.modems.get(port) or Modem(port, int(self.cfg["baud"]))
                self.modems[port] = m
                if port not in self.mident or not any(self.mident[port].values()): self.mident[port] = m.identity()
                info = m.info(); self.msig[port] = info["signal"]
                self.mstat[port] = "ok" if info["sim"] else "no_sim"
                self._ingest(port, m)
            except Exception as e:
                self.mstat[port] = "error"; errs.append(f"{port}: {e}"[:80])
                log.warning("modem %s error: %s", port, type(e).__name__)
                if port in self.modems: self.modems.pop(port).close()  # اتصال مجدد در دور بعد
        if errs: self.last_error = "modem: " + " | ".join(errs)
        st = [self.mstat.get(p) for p in ports]
        self.modem_status = "off" if not ports else "error" if "error" in st else "no_sim" if "no_sim" in st else "ok"
        sigs = [v for v in self.msig.values() if v is not None]
        self.signal = min(sigs) if sigs else None

    def clear_modem(self, port):
        """پاک‌سازی حافظه‌ی مودم: ابتدا پیامک‌های مجاز به صف محلی منتقل می‌شوند و فقط همان‌ها حذف می‌شوند.
        پیامک‌های غیرمجاز/ناقص که در صف نیستند هرگز پاک نمی‌شوند (به‌جای AT+CMGD=1,4 حذف تک‌به‌تک). (پاک‌شده، باقی‌مانده)"""
        with self.mlock:
            m = self.modems.get(port) or Modem(port, int(self.cfg["baud"])); self.modems[port] = m
            _, deleted, kept = self._ingest(port, m)
            return deleted, kept

    def modem_test(self):
        out = []
        with self.mlock:
            for port in self.ports():
                try:
                    m = self.modems.get(port) or Modem(port, int(self.cfg["baud"]))
                    self.modems[port] = m
                    r = " ".join(m.cmd("AT").split()); inf = m.info()
                    out.append(t("mt_line", port=port, r=r, sig=inf["signal"], sim="OK" if inf["sim"] else t("mt_nosim")))
                except Exception as e:
                    out.append(t("mt_err", port=port, e=e))
        return "\n".join(out) or t("mt_noports")

    def discover_senders(self):
        """فرستنده‌های سرویس (حروفی/کدکوتاه) را از پیام‌های روی مودم می‌شمارد و به سرور پیشنهاد می‌دهد تا مدیر
        در داشبورد یک‌جا انتخابشان کند. فقط نام و تعداد ارسال می‌شود؛ متن پیامک و شماره افراد نه."""
        counts = {}
        with self.mlock:
            for port in self.ports():
                m = self.modems.get(port) or Modem(port, int(self.cfg["baud"])); self.modems[port] = m
                for idxs, sender, ts, body in m.read_all():
                    if SERVICE_RE.match(sender): counts[sender.upper()] = counts.get(sender.upper(), 0) + len(idxs)
        if not counts: return 0
        s, _ = self.call("POST", "/senders/suggest", {"items": [{"sender": k, "count": v} for k, v in counts.items()]})
        return len(counts) if s == 200 else -s

    def modem_reconnect(self):
        with self.mlock:
            for m in self.modems.values(): m.close()
            self.modems.clear(); self.mstat.clear(); self.msig.clear()

    # --- همگام‌سازی
    def sync_tick(self, heartbeat):
        if not self.token() or self.cfg["revoked"] or not self.cfg["server"]: return
        try:
            if heartbeat:
                c = self.q.counts()
                s, j = self.call("POST", "/heartbeat", {"queue_size": c.get("pending", 0), "modem_status": self.modem_status,
                                 "signal": self.signal, "sms_source": "modem" if self.cfg["modem_enabled"] else "manual",
                                 "app_version": VERSION, "last_error": self.last_error,
                                 "modems": self.modems_payload()})
                if self._auth_reply(s, j) == "stop": return
                if s == 200:
                    self.cfg["allowed_senders"] = j.get("allowed_senders", []); save_cfg(self.cfg); self.last_error = ""
                    self.update_required = bool(j.get("update_required"))
                    self.update_info = updater.parse_update(j, VERSION)
            for id_, cid, sender, benc, rcv, src, by, att, mid in self.q.due():
                s, j = self.call("POST", "/sms", {"sender": sender, "body": dec(benc), "received_at": rcv, "source": src,
                                                   "entered_by": by, "client_id": cid, "modem_id": mid or None})
                if s == 200:
                    self.q.mark(id_, "sent", server_status=j.get("status")); self.last_sync = datetime.now()
                    if j.get("status") == "needs_review": self.alert = t("alert_review")
                elif s == 401:
                    self._auth_reply(s, j); return
                elif s in (400, 403): self.q.mark(id_, "rejected", err=j.get("error"))  # خطای دائمی: بدون تلاش بی‌نهایت
                else: self.q.mark(id_, "pending", err=f"http {s}", attempts=att + 1)
            self.server_ok = True
        except requests.RequestException:
            self.server_ok = False  # قطع اینترنت: صف حفظ می‌شود

    def _revoked(self):
        self.cfg["revoked"] = True; save_cfg(self.cfg); log.warning("token revoked by server")
        self.alert = t("alert_revoked")

    def loop(self):
        n, last_hb, last_poll, last_shop = 0, 0, 0, 0
        while not self.stop.is_set():
            self.loop_beat = time.time()
            try:
                if time.time() - last_poll >= int(self.cfg["poll_sec"]): last_poll = time.time(); self.modem_tick()
                hb = time.time() - last_hb >= 60
                if hb: last_hb = time.time()
                self.sync_tick(hb)
                if time.time() - last_shop >= (3600 if self.cfg.get("shop_name") else 120):  # نام فروشگاه برای نمایش
                    last_shop = time.time()
                    if self.token() and not self.cfg["revoked"]: self.fetch_report("today")
                if n % 720 == 0: self.q.cleanup(int(self.cfg["retain_days"]))
            except Exception as e:  # خطای غیرمنتظره نباید حلقه‌ی دریافت را بکشد
                log.error("loop error: %s", type(e).__name__); self.last_error = f"loop: {type(e).__name__}"
            n += 1; self.stop.wait(5)

    def loop_alive(self):
        return self.stop.is_set() or (self.thread is not None and self.thread.is_alive() and time.time() - self.loop_beat < 180)

# ---------------------------------------------------------------- رابط کاربری (فارسی/انگلیسی، RTL/LTR، روشن/تاریک)
THEMES = {"light": {"bg": "#eef2f8", "fg": "#1b2433", "card": "#ffffff", "hover": "#e3ebfb", "line": "#d5dded"},
          "dark": {"bg": "#0b1220", "fg": "#e8edf5", "card": "#151e30", "hover": "#22304a", "line": "#26324a"}}
SRV_KEYS = ("received", "recorded", "needs_review", "confirmed", "rejected", "duplicate", "error")
LOC_KEYS = ("pending", "sent", "rejected")
LANG_NAMES = {"fa": "فارسی", "en": "English"}

def local_time(iso):
    """رشته‌ی ISO (UTC) → زمان محلی خوانا؛ خطا → خود رشته."""
    try: return datetime.fromisoformat(str(iso).replace("Z", "+00:00")).astimezone().strftime("%Y-%m-%d %H:%M:%S")
    except Exception: return str(iso or "—")

class Consent(tk.Tk):
    """صفحه‌ی رضایت‌نامه‌ی اولین اجرا (و هر بار که نسخه‌ی متن عوض شود). انصراف = خروج."""
    def __init__(self, cfg):
        super().__init__(); self.cfg, self.accepted = cfg, False
        self.geometry("720x640"); self.minsize(600, 520); self.protocol("WM_DELETE_WINDOW", self.decline); branding.apply_icon(self)
        self.build()

    def build(self):
        for w in self.winfo_children(): w.destroy()
        rtl = i18n.is_rtl(); side, anc, just = ("right", "e", "right") if rtl else ("left", "w", "left")
        self.title(t("consent_title"))
        branding.header(self, side)
        top = ttk.Frame(self); top.pack(fill="x", padx=14, pady=(12, 0))
        for code, name in LANG_NAMES.items():
            ttk.Button(top, text=name, command=lambda c=code: self.set_lang(c)).pack(side=side, padx=4)
        ttk.Label(self, text=t("consent_title"), font=("Tahoma", 14, "bold"), anchor=anc, justify=just).pack(fill="x", padx=16, pady=(10, 4))
        box = tk.Text(self, wrap="word", font=("Tahoma", 10), relief="flat", padx=10, pady=8, height=18)
        box.tag_configure("h", font=("Tahoma", 11, "bold"), justify=just, spacing1=8); box.tag_configure("p", justify=just, spacing3=4)
        for hk, pk in (("consent_h_read", "consent_p_read"), ("consent_h_sent", "consent_p_sent"), ("consent_h_local", "consent_p_local")):
            box.insert("end", t(hk) + "\n", "h"); box.insert("end", t(pk) + "\n", "p")
        box.insert("end", "\n" + t("consent_footer"), "p"); box.configure(state="disabled"); box.pack(fill="both", expand=True, padx=16, pady=6)
        row = ttk.Frame(self); row.pack(pady=12)
        ttk.Button(row, text=t("consent_accept"), command=self.accept).pack(side=side, padx=8)
        ttk.Button(row, text=t("consent_decline"), command=self.decline).pack(side=side, padx=8)

    def set_lang(self, code):
        i18n.set_lang(code); self.cfg["lang"] = code; self.build()

    def accept(self):
        self.cfg.update(consent_version=CONSENT_VERSION, consent_accepted_at=datetime.now(timezone.utc).isoformat(), lang=i18n.get_lang())
        save_cfg(self.cfg); self.accepted = True; self.destroy()

    def decline(self):
        self.accepted = False; self.destroy()

class App(tk.Tk):
    def __init__(self, core):
        super().__init__(); self.core = core; self.title("KING SMS CONNECT"); self.geometry("960x780"); self.minsize(860, 640)
        self.rtl = i18n.is_rtl(); self.A, self.SIDE = ("e", "right") if self.rtl else ("w", "left")
        self.protocol("WM_DELETE_WINDOW", self.hide)
        branding.apply_icon(self); branding.header(self, self.SIDE)
        self.nstate, self.toast_win, self.upd_seen, self.upd_busy = NotifyState(), None, None, False
        self.nb = ttk.Notebook(self); self.nb.pack(fill="both", expand=True, padx=14, pady=14)
        names = ("dash", "inbox", "report", "modems", "manual", "set", "support")
        self.tabs = {n: ttk.Frame(self.nb) for n in names}
        for n in rtl_logic.tab_order(names, self.rtl): self.nb.add(self.tabs[n], text=t("tab_" + n))  # RTL: تب اول سمت راست
        self.nb.select(self.tabs["dash"])
        self.t_dash, self.t_inbox, self.t_manual, self.t_set = (self.tabs[n] for n in ("dash", "inbox", "manual", "set"))
        self.build_dash(); self.build_inbox(); self.build_report(); self.build_modems(); self.build_manual(); self.build_settings(); self.build_support(); branding.watermark(self.t_dash); self.theme(); self.refresh()

    def buttons(self, parent, items, per=3, primary=()):
        """دکمه‌ها را در ردیف‌های مرتب و با فاصله می‌چیند (دکمه‌های اصلی رنگی)."""
        for i in range(0, len(items), per):
            row = ttk.Frame(parent); row.pack(pady=6)
            for tx, f in items[i:i + per]:
                ttk.Button(row, text=tx, command=f, style="Accent.TButton" if tx in primary else "TButton").pack(side=self.SIDE, padx=9, pady=4)

    def lbl(self, p, text="", **k): return ttk.Label(p, text=text, anchor=self.A, justify=self.SIDE, **k)

    def build_dash(self):
        keys = ("shop", "device", "srv", "modem", "queue", "sync", "err")
        self.v = {k: tk.StringVar() for k in keys + ("warn",)}
        for k in keys:
            r = ttk.Frame(self.t_dash, style="Card.TFrame", padding=(14, 8)); r.pack(fill="x", padx=18, pady=4)
            self.lbl(r, t("d_" + k) + ":", width=22, style="Card.TLabel").pack(side=self.SIDE); self.lbl(r, textvariable=self.v[k], style="Card.TLabel").pack(side=self.SIDE, fill="x", expand=True)
        ttk.Label(self.t_dash, textvariable=self.v["warn"], foreground="#c0392b", wraplength=700, justify=self.SIDE).pack(pady=8)
        self.buttons(self.t_dash, [
            (t("b_sync"), lambda: threading.Thread(target=self.core.sync_tick, args=(True,), daemon=True).start()),
            (t("b_testconn"), self.test_conn), (t("b_readmodem"), lambda: threading.Thread(target=self.core.modem_tick, daemon=True).start()),
            (t("b_theme"), self.toggle_theme), (t("b_switch_shop"), self.switch_shop), (t("b_quit"), self.quit_app)], per=3, primary={t("b_sync")})

    def build_inbox(self):
        cols = ("time", "sender", "source", "local", "server")
        self.tree = ttk.Treeview(self.t_inbox, columns=cols, show="headings")
        for c, w in zip(cols, (190, 110, 80, 120, 170)):
            self.tree.heading(c, text=t("col_" + c)); self.tree.column(c, width=w, anchor=self.A)
        self.tree.pack(fill="both", expand=True, padx=6, pady=6)
        self.lbl(self.t_inbox, t("inbox_note")).pack(fill="x")

    # --- تب گزارش
    def build_report(self):
        p = self.tabs["report"]; self.rv = {k: tk.StringVar(value="—") for k in report_logic.TOTAL_KEYS + ("status", "shop", "device", "period")}
        bar = ttk.Frame(p); bar.pack(pady=(12, 4))
        for r in report_logic.RANGES: ttk.Button(bar, text=t("rng_" + r), command=lambda r=r: self.load_report(r)).pack(side=self.SIDE, padx=6)
        ttk.Label(p, textvariable=self.rv["status"], foreground="#c0392b", wraplength=760, justify=self.SIDE).pack(pady=2)
        self.lbl(p, textvariable=self.rv["period"]).pack(fill="x", padx=18)
        grid = ttk.Frame(p); grid.pack(fill="x", padx=14, pady=6)
        for i, k in enumerate(report_logic.TOTAL_KEYS):
            c = ttk.Frame(grid, style="Card.TFrame", padding=(10, 8)); c.grid(row=i // 4, column=i % 4, padx=5, pady=5, sticky="nsew"); grid.columnconfigure(i % 4, weight=1)
            ttk.Label(c, text=t("rep_" + k), style="Card.TLabel", wraplength=170).pack(); ttk.Label(c, textvariable=self.rv[k], style="Card.TLabel", font=("Tahoma", 14, "bold")).pack()
        cols = ("date", "received", "confirmed", "needs_review")
        self.rtree = ttk.Treeview(p, columns=cols, show="headings", height=8)
        for c in cols: self.rtree.heading(c, text=t("rep_" + c)); self.rtree.column(c, width=150, anchor=self.A)
        self.rtree.pack(fill="both", expand=True, padx=14, pady=6)
        self.lbl(p, textvariable=self.rv["device"]).pack(fill="x", padx=18, pady=(0, 8))

    def load_report(self, rng):
        self.rv["status"].set(t("rep_loading"))
        def run():
            kind, data = self.core.fetch_report(rng); self.after(0, lambda: self.show_report(kind, data))
        threading.Thread(target=run, daemon=True).start()

    def show_report(self, kind, d):
        if kind != "ok":
            self.rv["status"].set(t("rep_err_" + kind, s=(d or {}).get("status", ""))); return
        self.rv["status"].set("")
        for k in report_logic.TOTAL_KEYS: self.rv[k].set(i18n.num(d["totals"][k]))
        self.rv["period"].set(t("rep_period", shop=d["shop_name"] or "—", a=d["from"], b=d["to"]))
        self.rv["device"].set(t("rep_device", q=i18n.num(d["queue_size"]), seen=local_time(d["last_seen_at"]) if d["last_seen_at"] else "—"))
        self.rtree.delete(*self.rtree.get_children())
        for x in d["daily"]: self.rtree.insert("", "end", values=(x["date"], i18n.num(x["received"]), i18n.num(x["confirmed"]), i18n.num(x["needs_review"])))

    # --- تب مودم‌ها
    def build_modems(self):
        p = self.tabs["modems"]; cols = ("port", "name", "model", "status", "signal", "last_rx", "default")
        self.mtree = ttk.Treeview(p, columns=cols, show="headings", selectmode="browse")
        for c, w in zip(cols, (70, 150, 130, 90, 80, 150, 70)): self.mtree.heading(c, text=t("mcol_" + c)); self.mtree.column(c, width=w, anchor=self.A)
        self.mtree.pack(fill="both", expand=True, padx=6, pady=6)
        self.lbl(p, t("modems_note"), wraplength=780).pack(fill="x", padx=10)
        self.buttons(p, [(t("b_set_default"), self.set_default_modem), (t("b_clear_modem"), self.clear_modem_ui), (t("b_test_modem"), self.modem_test_ui)], per=3)

    def selected_port(self):
        s = self.mtree.selection()
        if not s: messagebox.showwarning(t("tab_modems"), t("pick_modem")); return None
        return s[0]

    def set_default_modem(self):
        port = self.selected_port()
        if port: self.core.cfg["default_modem"] = port; save_cfg(self.core.cfg); self.refresh_modems()

    def clear_modem_ui(self):
        port = self.selected_port()
        if not port or not messagebox.askyesno(t("b_clear_modem"), t("clr_confirm", port=port)): return
        def run():
            try:
                d, k = self.core.clear_modem(port); msg = t("clr_done", d=d, k=k)
            except Exception as e: msg = t("err_generic", e=e)
            self.after(0, lambda: messagebox.showinfo(t("b_clear_modem"), msg))
        threading.Thread(target=run, daemon=True).start()

    def refresh_modems(self):
        sel = self.mtree.selection(); self.mtree.delete(*self.mtree.get_children())
        for m in self.core.modems_payload():
            self.mtree.insert("", "end", iid=m["port"], values=(m["port"], m["name"], m["model"] or "—", t("ms_" + str(m["status"])) if m["status"] in ("ok", "no_sim", "error", "off") else m["status"],
                              f"{m['signal']} dBm" if m["signal"] is not None else "—", local_time(m["last_rx"]) if m["last_rx"] else "—", "★" if m["default"] else ""))
        if sel and self.mtree.exists(sel[0]): self.mtree.selection_set(sel[0])

    def build_support(self):
        p = self.tabs["support"]
        self.lbl(p, t("support_title"), font=("Segoe UI", 14, "bold")).pack(fill="x", padx=16, pady=(16, 8))
        for key, handle in support_links.LINKS:
            row = ttk.Frame(p); row.pack(fill="x", padx=16, pady=4)
            self.lbl(row, t(key)).pack(side=self.SIDE, padx=(0, 12) if not self.rtl else (12, 0))
            ttk.Button(row, text="@" + handle, command=lambda h=handle: webbrowser.open(support_links.url(h))).pack(side="left" if self.rtl else "right")
        self.lbl(p, t("support_trial"), font=("Segoe UI", 11, "bold")).pack(fill="x", padx=16, pady=(18, 4))

    def build_manual(self):
        self.lbl(self.t_manual, t("m_sender")).pack(fill="x", padx=12, pady=(12, 2))
        self.m_sender = ttk.Combobox(self.t_manual, state="readonly"); self.m_sender.pack(fill="x", padx=12)
        self.lbl(self.t_manual, t("m_body")).pack(fill="x", padx=12, pady=(10, 2))
        self.m_body = tk.Text(self.t_manual, height=8); self.m_body.pack(fill="x", padx=12)
        self.m_body.tag_configure("dir", justify=rtl_logic.text_tag_justify(self.rtl))  # متن پیامک بانکی فارسی است
        self.m_body.bind("<KeyRelease>", lambda e: self.m_body.tag_add("dir", "1.0", "end")); self.m_body.bind("<<Paste>>", lambda e: self.after(20, lambda: self.m_body.tag_add("dir", "1.0", "end")))
        self.lbl(self.t_manual, t("m_warn")).pack(fill="x", padx=12, pady=8)
        ttk.Button(self.t_manual, text=t("b_manual_send"), command=self.manual_send, style="Accent.TButton").pack(pady=12)

    def build_settings(self):
        self.s = {}
        def row(key, label, show=None):
            r = ttk.Frame(self.t_set); r.pack(fill="x", padx=16, pady=4)
            self.lbl(r, label, width=24).pack(side=self.SIDE); e = ttk.Entry(r, show=show, justify=rtl_logic.entry_justify(key, self.rtl)); e.pack(side=self.SIDE, fill="x", expand=True)
            e.insert(0, str(self.core.cfg.get(key, ""))); self.s[key] = e
        row("server", t("s_server")); row("device_name", t("s_device_name")); row("operator", t("s_operator"))
        row("modem_port", t("s_ports")); row("baud", "Baud"); row("poll_sec", t("s_poll")); row("retain_days", t("s_retain")); row("queue_alert_threshold", t("s_queue_thr"))
        def combo(label, values, current):
            r = ttk.Frame(self.t_set); r.pack(fill="x", padx=16, pady=4); self.lbl(r, label, width=24).pack(side=self.SIDE)
            c = ttk.Combobox(r, state="readonly", values=values); c.set(current); c.pack(side=self.SIDE, fill="x", expand=True); return c
        self.lang_cb = combo(t("s_lang"), list(LANG_NAMES.values()), LANG_NAMES.get(self.core.cfg["lang"], "فارسی"))
        self.upd_cb = combo(t("s_update_mode"), [t("um_prompt"), t("um_silent")], t("um_silent") if self.core.cfg["update_mode"] == "silent" else t("um_prompt"))
        self.modem_on, self.auto = tk.BooleanVar(value=self.core.cfg["modem_enabled"]), tk.BooleanVar(value=self.core.cfg["autostart"])
        ttk.Checkbutton(self.t_set, text=t("s_modem_on"), variable=self.modem_on).pack(anchor=self.A, padx=12)
        self.notify = tk.BooleanVar(value=self.core.cfg["notify"])
        ttk.Checkbutton(self.t_set, text=t("s_autostart"), variable=self.auto).pack(anchor=self.A, padx=12)
        ttk.Checkbutton(self.t_set, text=t("s_notify"), variable=self.notify).pack(anchor=self.A, padx=12)
        self.buttons(self.t_set, [
            (t("b_save"), self.save), (t("b_pair"), self.pair), (t("b_rotate"), self.rotate), (t("b_ports"), self.ports),
            (t("b_test_modem"), self.modem_test_ui), (t("b_reconnect"), self.core.modem_reconnect), (t("b_discover"), self.discover_ui)], per=4, primary={t("b_save"), t("b_pair")})
        self.lbl(self.t_set, t("s_version", v=VERSION)).pack(fill="x", padx=16)

    # --- عملیات
    def save(self):
        c = self.core.cfg
        for k, e in self.s.items(): c[k] = e.get().strip()
        for k in ("baud", "poll_sec", "retain_days", "queue_alert_threshold"):
            try: c[k] = int(c[k])
            except ValueError: c[k] = DEFAULTS[k]
        old_lang = c["lang"]; c["lang"] = next((k for k, v in LANG_NAMES.items() if v == self.lang_cb.get()), "fa")
        c["update_mode"] = "silent" if self.upd_cb.get() == t("um_silent") else "prompt"
        c["modem_enabled"], c["autostart"], c["notify"] = self.modem_on.get(), self.auto.get(), self.notify.get(); save_cfg(c); self.set_autostart(c["autostart"])
        messagebox.showinfo(t("b_save"), t("saved") + (("\n" + t("restart_for_lang")) if c["lang"] != old_lang else ""))

    def set_autostart(self, on):
        if os.name != "nt": return
        import winreg
        k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_SET_VALUE)
        cmd = f'"{sys.executable}"' if getattr(sys, "frozen", False) else f'"{sys.executable}" "{os.path.abspath(__file__)}"'
        if on: winreg.SetValueEx(k, APP, 0, winreg.REG_SZ, cmd)
        else:
            try: winreg.DeleteValue(k, APP)
            except FileNotFoundError: pass

    def pair(self):
        self.save()
        from tkinter import simpledialog
        code = simpledialog.askstring(t("pair_title"), t("pair_prompt"))
        if not code: return
        code = code.strip()
        if code.lower().startswith("kingsms://") or code.startswith("KSC1."):  # لینک فعال‌سازی (QR/ربات): آدرس سرور و کد با هم؛ بدون تأیید کاربر سرور عوض نمی‌شود
            link = activation_logic.parse_pair_uri(code) if code.lower().startswith("kingsms://") else activation_logic.parse_connect_code(code)
            if not link: messagebox.showerror(t("error"), t("pair_err_code")); return
            server, code = link
            if server and server.rstrip("/") != str(self.core.cfg.get("server", "")).rstrip("/"):
                if not messagebox.askyesno(t("pair_title"), t("pair_confirm", host=activation_logic.host_of(server)), icon="warning"): return
                self.core.cfg["server"] = server; save_cfg(self.core.cfg)
                self.s["server"].delete(0, "end"); self.s["server"].insert(0, server)
        try:
            self.core.pair(code.strip().upper(), self.core.cfg["device_name"]); bot = self.core.cfg.get("bot", "")
            messagebox.showinfo(t("pair_title"), t("pair_ok_bot", bot=bot) if bot else t("pair_ok"))
            threading.Thread(target=self.core.fetch_report, args=("today",), daemon=True).start()
        except requests.RequestException: messagebox.showerror(t("error"), t("pair_fail", e=t("rep_err_offline")))
        except Exception as e: messagebox.showerror(t("error"), t("pair_fail", e=t(activation_logic.error_key(str(e)))))

    def switch_shop(self):
        """جداسازی محلی برای جفت‌شدن با فروشگاه/حساب دیگر؛ صف ارسال حفظ می‌شود."""
        pend = self.core.q.counts().get("pending", 0)
        if not messagebox.askyesno(t("b_switch_shop"), t("switch_confirm", shop=self.core.cfg.get("shop_name") or "—", n=pend), icon="warning"): return
        self.core.unpair_local(); self.nb.select(self.t_set); messagebox.showinfo(t("b_switch_shop"), t("switch_done"))

    def rotate(self):
        try: messagebox.showinfo(t("b_rotate"), t("done") if self.core.rotate() else t("failed"))
        except Exception as e: messagebox.showerror(t("error"), str(e))

    def ports(self):
        try:
            from serial.tools import list_ports
            messagebox.showinfo(t("b_ports"), "\n".join(f"{p.device} — {p.description}" for p in list_ports.comports()) or t("no_ports"))
        except Exception as e: messagebox.showerror(t("error"), str(e))

    def discover_ui(self):
        if not messagebox.askyesno(t("b_discover"), t("disc_confirm")): return
        def run():
            try:
                n = self.core.discover_senders()
                msg = t("disc_none") if n == 0 else t("disc_ok", n=n) if n > 0 else t("disc_http", s=-n)
            except Exception as e: msg = t("err_generic", e=e)
            self.after(0, lambda: messagebox.showinfo(t("b_discover"), msg))
        threading.Thread(target=run, daemon=True).start()

    def modem_test_ui(self):
        def run():
            r = self.core.modem_test(); self.after(0, lambda: messagebox.showinfo(t("b_test_modem"), r))
        threading.Thread(target=run, daemon=True).start()

    def test_conn(self):
        def run():
            try: s, _ = self.core.call("GET", "/config"); self.after(0, lambda: messagebox.showinfo(t("b_testconn"), t("conn_ok") if s == 200 else t("conn_http", s=s)))
            except Exception as e: self.after(0, lambda: messagebox.showerror(t("b_testconn"), t("conn_down", e=e)))
        threading.Thread(target=run, daemon=True).start()

    def manual_send(self):
        if not activation_logic.can_receive(self.core.token(), self.core.cfg["revoked"]): return messagebox.showwarning(t("tab_manual"), t("locked_need_activation"))
        sender, body = self.m_sender.get().strip().upper(), self.m_body.get("1.0", "end").strip()
        if not sender or not body: return messagebox.showwarning(t("tab_manual"), t("m_need"))
        if not messagebox.askyesno(t("m_preview"), t("m_confirm", sender=sender, body=body[:300])): return
        self.core.q.add(sender, body, datetime.now(timezone.utc).isoformat(), "manual", self.core.cfg["operator"] or self.core.cfg["device_name"])
        self.m_body.delete("1.0", "end"); messagebox.showinfo(t("tab_manual"), t("m_queued"))

    # --- اعلان‌ها (بدون messagebox برای رویدادهای عادی)
    def notify_event(self, key, params):
        if not self.core.cfg.get("notify", True): return
        self.notify_text(t("n_" + key, **params))

    def notify_text(self, msg):
        if self.tray:
            try: self.tray.notify(msg, t("app_title")); return
            except Exception: pass  # آیکون هنوز آماده نیست → toast
        self.toast(msg)

    def toast(self, msg, ms=6000):
        try:
            if self.toast_win is not None: self.toast_win.destroy()
            w = self.toast_win = tk.Toplevel(self); w.overrideredirect(True); w.attributes("-topmost", True)
            th = THEMES[self.core.cfg["theme"]]
            tk.Label(w, text=msg, bg=th["card"], fg=th["fg"], font=("Tahoma", 10), padx=16, pady=12, wraplength=320,
                     justify=self.SIDE, highlightthickness=1, highlightbackground="#2563eb").pack()
            w.update_idletasks(); w.geometry(f"+{self.winfo_screenwidth() - w.winfo_width() - 24}+{self.winfo_screenheight() - w.winfo_height() - 72}")
            w.after(ms, lambda: w.destroy() if w.winfo_exists() else None)
        except Exception as e: log.warning("toast failed: %s", type(e).__name__)

    def check_notifications(self):
        c = self.core
        try: thr = int(c.cfg.get("queue_alert_threshold", 100))
        except (TypeError, ValueError): thr = 100
        errs = [p for p, s in c.mstat.items() if s == "error"] if c.cfg["modem_enabled"] else []
        for key, p in self.nstate.step(time.time(), c.server_ok if c.token() and not c.cfg["revoked"] else None,
                                       c.q.counts().get("pending", 0), c.rx_count, c.loop_alive(), errs, thr):
            self.notify_event(key, p)

    # --- به‌روزرسانی
    def handle_update(self, ui):
        act = updater.decide(ui, self.core.cfg.get("update_mode"))
        if act == "silent": return self.start_update(ui, False, False)
        extra = "" if ui.sha256 else "\n\n" + t("upd_nohash")
        if messagebox.askyesno(t("upd_title"), t("upd_prompt", v=ui.version, cur=VERSION) + extra, icon="question" if ui.sha256 else "warning"):
            self.start_update(ui, not ui.sha256, True)  # پذیرش در حالت بدون هش = تأیید صریح

    def start_update(self, ui, confirmed, interactive):
        if self.upd_busy: return
        self.upd_busy = True; self.notify_text(t("upd_downloading", v=ui.version))
        def run():
            try:
                path = updater.download_and_verify(ui, user_confirmed=confirmed)
                log.info("update %s verified; launching installer", ui.version)
                updater.run_installer(path); time.sleep(1.5); self.after(0, self.force_exit)
            except Exception as e:
                log.warning("update failed: %s", e); self.upd_busy = False
                m = t("upd_failed", e=e)
                self.after(0, (lambda: messagebox.showerror(t("upd_title"), m)) if interactive else (lambda: self.notify_text(m)))
        threading.Thread(target=run, daemon=True).start()

    # --- نمایش
    def apply_lock(self):
        """بدون فعال‌سازی ربات فقط تنظیمات و پشتیبانی باز است؛ بعد از فعال‌سازی همه‌چیز باز می‌شود."""
        paired = activation_logic.can_receive(self.core.token(), self.core.cfg["revoked"])
        for n, st in activation_logic.tab_states(self.tabs.keys(), paired).items():
            try: self.nb.tab(self.tabs[n], state=st)
            except tk.TclError: pass
        if not paired and self.nb.select() not in (str(self.tabs["set"]), str(self.tabs["support"])): self.nb.select(self.tabs["set"])

    def refresh(self):
        c, k = self.core, self.core.cfg
        self.v["shop"].set(k.get("bot") or k.get("shop_name") or t("shop_unknown")); self.apply_lock(); self.v["device"].set(k["device_name"] + (f" · {k['device_id'][:8]}" if k.get("device_id") else ""))
        self.v["srv"].set(t("srv_" + {None: "unknown", True: "ok", False: "down"}[c.server_ok]) + (t("srv_revoked") if k["revoked"] else ""))
        self.v["modem"].set(t("ms_" + c.modem_status) + (f" — {c.signal} dBm" if c.signal else "") + (" [" + " ".join(f"{p}:{s}" for p, s in c.mstat.items()) + "]" if c.mstat else ""))
        cnt = c.q.counts(); self.v["queue"].set(t("queue_line", p=cnt.get("pending", 0), s=cnt.get("sent", 0), r=cnt.get("rejected", 0)))
        self.v["sync"].set(c.last_sync.strftime("%Y-%m-%d %H:%M:%S") if c.last_sync else "—"); self.v["err"].set(c.last_error or "—")
        if c.alert:
            self.v["warn"].set("⚠ " + c.alert)
            if k.get("notify", True): messagebox.showwarning("KING SMS", c.alert)
            c.alert = None
        elif c.update_info: self.v["warn"].set(t("upd_available", v=c.update_info.version))
        elif c.update_required: self.v["warn"].set(t("upd_required"))
        self.m_sender["values"] = k["allowed_senders"]
        self.tree.delete(*self.tree.get_children())
        for rcv, snd, src, st, ss, er in c.q.recent():
            self.tree.insert("", "end", values=(rcv[:19].replace("T", " "), snd, src, t("loc_" + st) if st in LOC_KEYS else st,
                                                (t("srv_st_" + ss) if ss in SRV_KEYS else ss or "—") + (f" ({er})" if er else "")))
        self.refresh_modems()
        try: self.check_notifications()
        except Exception as e: log.warning("notify check failed: %s", type(e).__name__)
        ui = c.update_info
        if ui and ui.version != self.upd_seen and not self.upd_busy:
            self.upd_seen = ui.version; self.after(200, lambda: self.handle_update(ui))
        self.after(3000, self.refresh)

    def theme(self):
        t_ = THEMES[self.core.cfg["theme"]]; self.configure(bg=t_["bg"]); st = ttk.Style(); st.theme_use("clam")
        F, FB = ("Tahoma", 10), ("Tahoma", 10, "bold")
        for w in ("TFrame", "TLabel", "TCheckbutton", "TNotebook"): st.configure(w, background=t_["bg"], foreground=t_["fg"], font=F)
        st.configure("Card.TFrame", background=t_["card"], relief="flat"); st.configure("Card.TLabel", background=t_["card"], foreground=t_["fg"], font=F)
        st.configure("TButton", padding=(18, 9), font=FB, background=t_["card"], foreground=t_["fg"], bordercolor=t_["line"], relief="flat")
        st.map("TButton", background=[("active", t_["hover"])])
        st.configure("Accent.TButton", background="#2563eb", foreground="#ffffff", bordercolor="#2563eb")
        st.map("Accent.TButton", background=[("active", "#1d4ed8")])
        st.configure("TNotebook", tabmargins=(0, 0, 0, 8), borderwidth=0)
        st.configure("TNotebook.Tab", padding=(16, 10), font=FB, background=t_["card"], foreground=t_["fg"], borderwidth=0)
        st.map("TNotebook.Tab", background=[("selected", "#2563eb")], foreground=[("selected", "#ffffff")])
        st.configure("TEntry", padding=7, fieldbackground=t_["card"], foreground=t_["fg"]); st.configure("TCombobox", padding=7, fieldbackground=t_["card"], foreground=t_["fg"])
        st.configure("Treeview", background=t_["card"], fieldbackground=t_["card"], foreground=t_["fg"], rowheight=32, font=F, borderwidth=0)
        st.configure("Treeview.Heading", font=FB, background=t_["card"], foreground=t_["fg"], padding=8)
        st.map("Treeview", background=[("selected", "#2563eb")], foreground=[("selected", "#ffffff")])
        self.m_body.configure(bg=t_["card"], fg=t_["fg"], insertbackground=t_["fg"], relief="flat", padx=10, pady=8, font=F,
                              highlightthickness=1, highlightbackground=t_["line"], highlightcolor="#2563eb")

    def toggle_theme(self):
        self.core.cfg["theme"] = "dark" if self.core.cfg["theme"] == "light" else "light"; save_cfg(self.core.cfg); self.theme()

    def hide(self):  # بستن پنجره برنامه را متوقف نمی‌کند
        if self.tray: self.withdraw()  # با Tray می‌توان بازش کرد
        else: self.iconify()  # بدون Tray فقط Minimize (پنهان‌کردن کامل غیرقابل‌بازگشت است)

    tray = None
    def force_exit(self):
        self.core.stop.set()
        if self.tray:
            try: self.tray.stop()
            except Exception: pass
        self.destroy()

    def quit_app(self):
        if messagebox.askyesno(t("b_quit"), t("quit_confirm")): self.force_exit()

def main():
    try:  # جلوگیری از اجرای هم‌زمان دو نمونه (دو نمونه یعنی خواندن دوباره‌ی مودم و صف تکراری)
        lock = socket.socket(); lock.bind(("127.0.0.1", 47653))
    except OSError:
        if os.name == "nt": ctypes.windll.user32.MessageBoxW(0, t("already_running"), "KING SMS", 0x40)
        return
    cfg = load_cfg(); i18n.set_lang(cfg.get("lang"))
    if cfg.get("consent_version") != CONSENT_VERSION:  # رضایت‌نامه: انصراف = خروج بدون شروع هیچ سرویسی
        c = Consent(cfg); c.mainloop()
        if not c.accepted: return
    i18n.set_lang(load_cfg().get("lang"))
    core = Core(); core.thread = threading.Thread(target=core.loop, daemon=True); core.thread.start()
    app = App(core)
    try:  # آیکون Tray (اختیاری)
        import pystray
        from PIL import Image, ImageDraw
        img = Image.new("RGB", (64, 64), "#1f5fbf"); ImageDraw.Draw(img).rectangle((16, 16, 48, 48), fill="white")
        app.tray = pystray.Icon(APP, img, "KING SMS", pystray.Menu(pystray.MenuItem(t("tray_show"), lambda: app.after(0, app.deiconify), default=True),
                                                               pystray.MenuItem(t("b_quit"), lambda: app.after(0, app.quit_app))))
        threading.Thread(target=app.tray.run, daemon=True).start()
    except Exception:
        pass
    app.mainloop()

if __name__ == "__main__":
    main()
