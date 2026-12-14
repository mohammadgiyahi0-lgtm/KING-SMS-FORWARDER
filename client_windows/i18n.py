# -*- coding: utf-8 -*-
"""متن‌های رابط کلاینت ویندوز (فارسی/انگلیسی). بدون tkinter و شبکه؛ قابل تست مستقل.

استفاده: i18n.set_lang("fa"|"en"); t("کلید", پارامتر=...); num(1234)؛ is_rtl().
اگر کلیدی در زبان فعال نبود، متن فارسی و در نهایت خود کلید برگردانده می‌شود (هرگز استثنا نمی‌دهد).
با تغییر هر متن «consent_*» باید CONSENT_VERSION در version.py افزایش یابد (test_i18n.py کنترل می‌کند).
"""
DEFAULT_LANG = "fa"
LANGS = ("fa", "en")
_lang = DEFAULT_LANG

FA = {
    "app_title": "KING SMS",
    "already_running": "برنامه از قبل در حال اجراست.",
    # --- رضایت‌نامه
    "consent_title": "رضایت‌نامه و مجوزها",
    "consent_h_read": "چه چیزی خوانده می‌شود",
    "consent_p_read": "این برنامه فقط پیامک‌هایی را که از مودم متصل به همین رایانه می‌رسد می‌خواند و تنها پیامک فرستنده‌های مجاز فروشگاه (بانک‌ها) را پردازش می‌کند. پیامک‌های شخصی و فرستنده‌های غیرمجاز پردازش یا ارسال نمی‌شوند.",
    "consent_h_sent": "چه چیزی به سرور ارسال می‌شود",
    "consent_p_sent": "متن پیامک‌های فرستنده‌ی مجاز، شماره‌ی فرستنده، زمان دریافت، وضعیت مودم و صف و نسخه‌ی برنامه به سرور فروشگاه شما ارسال می‌شود تا پرداخت‌ها با سفارش‌ها تطبیق داده شوند. اگر «کشف فرستنده‌ها» را بزنید، نام فرستنده‌ها و تعداد پیام‌هایشان (بدون متن) هم به‌عنوان پیشنهاد ارسال می‌شود. اتصال با توکن اختصاصی همین دستگاه برقرار می‌شود و مدیر فروشگاه هر زمان می‌تواند دسترسی را لغو کند.",
    "consent_h_local": "چه چیزی روی همین رایانه می‌ماند",
    "consent_p_local": "صف ارسال، تنظیمات و توکن (رمزنگاری‌شده با حساب ویندوز) در پوشه‌ی KingSMS در AppData ذخیره می‌شوند. پیامک‌های ارسال‌شده پس از تعداد روز تنظیم‌شده در «تنظیمات» از صف پاک می‌شوند.",
    "consent_footer": "با «می‌پذیرم» موافقت می‌کنید که برنامه طبق توضیحات بالا کار کند. با «نمی‌پذیرم» برنامه بسته می‌شود و هیچ سرویسی شروع نمی‌شود.",
    "consent_accept": "می‌پذیرم",
    "consent_decline": "نمی‌پذیرم",
    # --- تب‌ها و دکمه‌ها
    "tab_dash": "داشبورد", "tab_inbox": "صندوق", "tab_report": "گزارش", "tab_modems": "مودم‌ها", "tab_manual": "ورود دستی", "tab_set": "تنظیمات", "tab_support": "پشتیبانی",
    "support_title": "🛟 پشتیبانی و ارتباط با مدیریت", "support_admin": "👤 پشتیبانی و ارتباط با مدیریت", "support_shop": "🤖 ربات فروش کانفیگ", "support_channel": "📢 کانال اطلاعیه‌ها", "support_group": "🦅 گروه قلمرو عقاب", "support_bot2": "🎁 ربات فروش کانفیگ برای همه", "support_trial": "🚀 تست رایگان ۳ روزه",
    "b_sync": "همگام‌سازی", "b_testconn": "تست اتصال", "b_readmodem": "خواندن مودم", "b_theme": "تغییر تم", "b_switch_shop": "تغییر فروشگاه", "b_quit": "خروج",
    "b_save": "ذخیره", "b_pair": "فعال‌سازی با کد ربات", "b_rotate": "چرخش توکن", "b_ports": "فهرست پورت‌ها", "b_test_modem": "تست مودم", "b_reconnect": "اتصال مجدد مودم",
    "b_discover": "کشف فرستنده‌ها", "b_manual_send": "ارسال", "b_set_default": "تعیین مودم پیش‌فرض", "b_clear_modem": "پاک‌سازی حافظه‌ی مودم",
    # --- داشبورد
    "d_shop": "فروشگاه", "d_device": "دستگاه", "d_srv": "سرور", "d_modem": "مودم", "d_queue": "صف", "d_sync": "آخرین همگام‌سازی", "d_err": "آخرین خطا",
    "shop_unknown": "نامشخص",
    "srv_unknown": "نامشخص", "srv_ok": "متصل", "srv_down": "قطع", "srv_revoked": " — دسترسی لغو شده",
    "ms_ok": "آماده", "ms_no_sim": "بدون سیم‌کارت", "ms_error": "خطا", "ms_off": "خاموش/بدون مودم",
    "queue_line": "در انتظار: {p} · ارسال‌شده: {s} · ردشده: {r}",
    "alert_review": "یک پیامک نیازمند بررسی دستی است. به داشبورد یا ربات مراجعه کنید.",
    "alert_revoked": "دسترسی این دستگاه توسط مدیر لغو شد. برای ادامه دوباره جفت‌سازی کنید.",
    # --- صندوق
    "col_time": "زمان", "col_sender": "فرستنده", "col_source": "منبع", "col_local": "وضعیت محلی", "col_server": "وضعیت سرور",
    "loc_pending": "در انتظار", "loc_sent": "ارسال‌شده", "loc_rejected": "ردشده",
    "srv_st_received": "دریافت‌شده", "srv_st_recorded": "ثبت‌شده", "srv_st_needs_review": "نیازمند بررسی", "srv_st_confirmed": "تأییدشده",
    "srv_st_rejected": "ردشده", "srv_st_duplicate": "تکراری", "srv_st_error": "خطا",
    "inbox_note": "فقط پیامک فرستنده‌های مجاز نمایش داده می‌شود. «تأییدشده» یعنی سرور پرداخت را با سفارش تطبیق داده است.",
    # --- گزارش
    "rng_today": "امروز", "rng_yesterday": "دیروز", "rng_7d": "۷ روز", "rng_30d": "۳۰ روز",
    "rep_received": "دریافت‌شده", "rep_confirmed": "تأییدشده", "rep_needs_review": "نیازمند بررسی", "rep_rejected": "ردشده",
    "rep_duplicate": "تکراری", "rep_error": "خطا", "rep_confirmed_amount": "جمع مبلغ تأییدشده (ریال)", "rep_date": "تاریخ",
    "rep_loading": "در حال دریافت گزارش…",
    "rep_err_offline": "اتصال به سرور برقرار نشد.", "rep_err_unauthorized": "دسترسی این دستگاه معتبر نیست؛ دوباره جفت‌سازی کنید.",
    "rep_err_http_error": "خطای سرور ({s}).", "rep_err_bad_response": "پاسخ سرور نامعتبر بود.",
    "rep_period": "فروشگاه: {shop} — از {a} تا {b}",
    "rep_device": "صف این دستگاه: {q} — آخرین ارتباط: {seen}",
    # --- مودم‌ها
    "mcol_port": "پورت", "mcol_name": "نام", "mcol_model": "مدل", "mcol_status": "وضعیت", "mcol_signal": "سیگنال", "mcol_last_rx": "آخرین دریافت", "mcol_default": "پیش‌فرض",
    "modems_note": "مودم پیش‌فرض برای ارسال/تست استفاده می‌شود. «پاک‌سازی حافظه‌ی مودم» پیامک‌های ذخیره‌شده روی سیم‌کارت را پس از اطمینان از ثبت در صف حذف می‌کند.",
    "pick_modem": "ابتدا یک مودم را از فهرست انتخاب کنید.",
    "clr_confirm": "پیامک‌های حافظه‌ی مودم {port} خوانده و پس از ثبت در صف پاک شوند؟",
    "clr_done": "{d} پیامک پاک شد؛ {k} پیامک (غیرمجاز/ناقص) نگه داشته شد.",
    "mt_line": "{port}: {r} — سیگنال {sig} — سیم‌کارت {sim}", "mt_err": "{port}: خطا — {e}", "mt_noports": "پورتی تنظیم نشده است.", "mt_nosim": "ندارد",
    "no_ports": "پورت سریالی پیدا نشد.",
    # --- ورود دستی
    "m_sender": "فرستنده:", "m_body": "متن پیامک:", "m_warn": "فقط برای پیامک‌هایی که مودم دریافت نکرده است. این پیامک مثل پیامک عادی توسط سرور بررسی می‌شود.",
    "m_need": "فرستنده و متن را وارد کنید.", "m_preview": "پیش‌نمایش", "m_confirm": "ارسال شود؟\n\nفرستنده: {sender}\n\n{body}", "m_queued": "در صف ارسال قرار گرفت.",
    # --- تنظیمات
    "s_server": "آدرس سرور", "s_device_name": "نام دستگاه", "s_operator": "اپراتور", "s_ports": "پورت مودم‌ها (با کاما)", "s_poll": "فاصله‌ی خواندن مودم (ثانیه)",
    "s_retain": "نگهداری صف (روز)", "s_queue_thr": "آستانه‌ی هشدار صف", "s_lang": "زبان", "s_update_mode": "به‌روزرسانی",
    "um_prompt": "با پرسش", "um_silent": "خودکار", "s_modem_on": "خواندن از مودم فعال باشد", "s_autostart": "اجرای خودکار با ویندوز", "s_notify": "اعلان‌ها",
    "s_version": "نسخه: {v}", "saved": "ذخیره شد.", "restart_for_lang": "برای اعمال زبان، برنامه را ببندید و دوباره باز کنید.",
    "done": "انجام شد.", "failed": "ناموفق بود.", "error": "خطا", "err_generic": "خطا: {e}",
    "pair_title": "فعال‌سازی", "pair_confirm": "این لینک فعال‌سازی، برنامه را به سرور «{host}» وصل می‌کند و پیامک‌های بانکی به آن فرستاده می‌شود.\nفقط اگر مال خود/ربات شماست تأیید کنید.", "pair_prompt": "«کد اتصال» را که ربات به شما داده وارد کنید (با KSC1. شروع می‌شود؛ یا کد KS-XXXX-XXXX-XXXX اگر آدرس سرور را در تنظیمات داده‌اید):", "pair_ok_bot": "فعال‌سازی انجام شد.\nربات: {bot}", "locked_need_activation": "ابتدا با «کد فعال‌سازی» ربات برنامه را فعال کنید (تب تنظیمات).", "pair_err_code": "کد فعال‌سازی نامعتبر، مصرف‌شده یا منقضی است. کد تازه را از ربات بگیرید.", "pair_err_shop": "این ربات/فروشگاه غیرفعال است. با پشتیبانی تماس بگیرید.", "pair_err_rate": "تلاش بیش از حد؛ چند دقیقه بعد دوباره امتحان کنید.", "pair_err_other": "خطای نامشخص؛ دوباره تلاش کنید یا با پشتیبانی تماس بگیرید.", "pair_ok": "جفت‌سازی انجام شد.", "pair_fail": "جفت‌سازی ناموفق بود: {e}",
    "switch_confirm": "این دستگاه از فروشگاه «{shop}» جدا می‌شود. {n} پیامک در انتظار ارسال هنوز برای همین فروشگاه ارسال نشده‌اند. ادامه می‌دهید؟",
    "switch_done": "دستگاه جدا شد. در تنظیمات با کد فروشگاه جدید جفت‌سازی کنید.",
    "conn_ok": "اتصال برقرار است.", "conn_http": "سرور پاسخ داد اما خطا برگرداند ({s}).", "conn_down": "اتصال به سرور برقرار نشد: {e}",
    "disc_confirm": "پیامک‌های صندوق مودم برای کشف فرستنده‌های جدید بررسی شوند؟ فقط نام فرستنده و تعداد پیام‌ها (نه متن) به سرور پیشنهاد داده می‌شود و چیزی پاک نمی‌شود.",
    "disc_none": "فرستنده‌ی تازه‌ای پیدا نشد.", "disc_ok": "{n} فرستنده‌ی تازه به مدیر پیشنهاد شد.", "disc_http": "خطای سرور ({s}).",
    "quit_confirm": "با خروج، دریافت پیامک متوقف می‌شود. خارج شوید؟", "tray_show": "نمایش",
    # --- اعلان‌ها
    "n_sms_received": "{n} پیامک جدید دریافت شد.", "n_net_lost": "ارتباط با سرور قطع شد؛ پیامک‌ها در صف می‌مانند.", "n_net_restored": "ارتباط با سرور برقرار شد.",
    "n_queue_full": "صف ارسال پر شده است: {n} پیامک (آستانه {threshold}).", "n_loop_stopped": "سرویس دریافت متوقف شده است؛ برنامه را دوباره اجرا کنید.",
    "n_modem_error": "مشکل در مودم: {ports}",
    # --- به‌روزرسانی
    "upd_title": "به‌روزرسانی", "upd_available": "نسخه‌ی {v} موجود است.", "upd_required": "این نسخه قدیمی است و باید به‌روزرسانی شود.",
    "upd_prompt": "نسخه‌ی {v} موجود است (نسخه‌ی فعلی {cur}). دانلود و نصب شود؟", "upd_nohash": "هشدار: برای این نسخه امضای SHA-256 تعریف نشده و صحت فایل بررسی نمی‌شود.",
    "upd_downloading": "در حال دانلود نسخه‌ی {v}…", "upd_failed": "به‌روزرسانی ناموفق بود: {e}",
}

EN = {
    "app_title": "KING SMS",
    "already_running": "The application is already running.",
    "consent_title": "Consent and permissions",
    "consent_h_read": "What is read",
    "consent_p_read": "This app only reads SMS messages received by the modem connected to this computer, and only processes messages from your shop's allowed senders (banks). Personal messages and unlisted senders are neither processed nor sent.",
    "consent_h_sent": "What is sent to the server",
    "consent_p_sent": "The text of allowed-sender messages, sender number, receive time, modem/queue status and app version are sent to your shop's server so payments can be matched to orders. If you use \"Discover senders\", sender names and their message counts (without text) are also sent as suggestions. The connection uses a token unique to this device, and the shop manager can revoke access at any time.",
    "consent_h_local": "What stays on this computer",
    "consent_p_local": "The send queue, settings and the token (protected with your Windows account) are stored in the KingSMS folder under AppData. Sent messages are removed from the queue after the number of days set in Settings.",
    "consent_footer": "By choosing \"Accept\" you agree that the app works as described above. \"Decline\" closes the app and starts no service.",
    "consent_accept": "Accept",
    "consent_decline": "Decline",
    "tab_dash": "Dashboard", "tab_inbox": "Inbox", "tab_report": "Report", "tab_modems": "Modems", "tab_manual": "Manual entry", "tab_set": "Settings", "tab_support": "Support",
    "support_title": "🛟 Support & contact", "support_admin": "👤 Support / contact the admin", "support_shop": "🤖 Config sales bot", "support_channel": "📢 Announcements channel", "support_group": "🦅 Eagle Empire group", "support_bot2": "🎁 Config sales bot for everyone", "support_trial": "🚀 Free 3-day trial",
    "b_sync": "Sync now", "b_testconn": "Test connection", "b_readmodem": "Read modem", "b_theme": "Toggle theme", "b_switch_shop": "Switch shop", "b_quit": "Quit",
    "b_save": "Save", "b_pair": "Activate with bot code", "b_rotate": "Rotate token", "b_ports": "List ports", "b_test_modem": "Test modem", "b_reconnect": "Reconnect modem",
    "b_discover": "Discover senders", "b_manual_send": "Send", "b_set_default": "Set default modem", "b_clear_modem": "Clear modem memory",
    "d_shop": "Shop", "d_device": "Device", "d_srv": "Server", "d_modem": "Modem", "d_queue": "Queue", "d_sync": "Last sync", "d_err": "Last error",
    "shop_unknown": "Unknown",
    "srv_unknown": "Unknown", "srv_ok": "Connected", "srv_down": "Down", "srv_revoked": " — access revoked",
    "ms_ok": "Ready", "ms_no_sim": "No SIM", "ms_error": "Error", "ms_off": "Off / no modem",
    "queue_line": "Pending: {p} · Sent: {s} · Rejected: {r}",
    "alert_review": "A message needs manual review. Open the dashboard or the bot.",
    "alert_revoked": "This device's access was revoked by the manager. Pair again to continue.",
    "col_time": "Time", "col_sender": "Sender", "col_source": "Source", "col_local": "Local status", "col_server": "Server status",
    "loc_pending": "Pending", "loc_sent": "Sent", "loc_rejected": "Rejected",
    "srv_st_received": "Received", "srv_st_recorded": "Recorded", "srv_st_needs_review": "Needs review", "srv_st_confirmed": "Confirmed",
    "srv_st_rejected": "Rejected", "srv_st_duplicate": "Duplicate", "srv_st_error": "Error",
    "inbox_note": "Only messages from allowed senders are shown. \"Confirmed\" means the server matched the payment to an order.",
    "rng_today": "Today", "rng_yesterday": "Yesterday", "rng_7d": "7 days", "rng_30d": "30 days",
    "rep_received": "Received", "rep_confirmed": "Confirmed", "rep_needs_review": "Needs review", "rep_rejected": "Rejected",
    "rep_duplicate": "Duplicate", "rep_error": "Error", "rep_confirmed_amount": "Confirmed amount total (IRR)", "rep_date": "Date",
    "rep_loading": "Loading report…",
    "rep_err_offline": "Could not reach the server.", "rep_err_unauthorized": "This device is no longer authorized; pair again.",
    "rep_err_http_error": "Server error ({s}).", "rep_err_bad_response": "The server's response was invalid.",
    "rep_period": "Shop: {shop} — {a} to {b}",
    "rep_device": "This device's queue: {q} — last contact: {seen}",
    "mcol_port": "Port", "mcol_name": "Name", "mcol_model": "Model", "mcol_status": "Status", "mcol_signal": "Signal", "mcol_last_rx": "Last received", "mcol_default": "Default",
    "modems_note": "The default modem is used for sending/testing. \"Clear modem memory\" deletes messages stored on the SIM only after they are safely queued.",
    "pick_modem": "Select a modem from the list first.",
    "clr_confirm": "Read the messages stored on modem {port} and delete them once queued?",
    "clr_done": "{d} message(s) deleted; {k} (unauthorized/incomplete) kept.",
    "mt_line": "{port}: {r} — signal {sig} — SIM {sim}", "mt_err": "{port}: error — {e}", "mt_noports": "No port configured.", "mt_nosim": "missing",
    "no_ports": "No serial port found.",
    "m_sender": "Sender:", "m_body": "Message text:", "m_warn": "Only for messages the modem did not receive. The server checks it like any other message.",
    "m_need": "Enter the sender and the text.", "m_preview": "Preview", "m_confirm": "Send this?\n\nSender: {sender}\n\n{body}", "m_queued": "Added to the send queue.",
    "s_server": "Server URL", "s_device_name": "Device name", "s_operator": "Operator", "s_ports": "Modem ports (comma-separated)", "s_poll": "Modem poll interval (s)",
    "s_retain": "Queue retention (days)", "s_queue_thr": "Queue alert threshold", "s_lang": "Language", "s_update_mode": "Updates",
    "um_prompt": "Ask first", "um_silent": "Automatic", "s_modem_on": "Read from modem", "s_autostart": "Start with Windows", "s_notify": "Notifications",
    "s_version": "Version: {v}", "saved": "Saved.", "restart_for_lang": "Restart the app to apply the language.",
    "done": "Done.", "failed": "Failed.", "error": "Error", "err_generic": "Error: {e}",
    "pair_title": "Activation", "pair_confirm": "This link connects the app to server \"{host}\" and bank SMS will be sent to it.\nConfirm only if it is yours/your bot's.", "pair_prompt": "Enter the connection code your bot gave you (starts with KSC1.; or the KS-XXXX-XXXX-XXXX code if you set the server URL in Settings):", "pair_ok_bot": "Activated.\nBot: {bot}", "locked_need_activation": "Activate the app first with your bot's activation code (Settings tab).", "pair_err_code": "The activation code is invalid, already used or expired. Get a new one from the bot.", "pair_err_shop": "This bot/shop is inactive. Contact support.", "pair_err_rate": "Too many attempts; try again in a few minutes.", "pair_err_other": "Unknown error; try again or contact support.", "pair_ok": "Paired.", "pair_fail": "Pairing failed: {e}",
    "switch_confirm": "This device will be detached from shop \"{shop}\". {n} pending message(s) have not been sent for this shop yet. Continue?",
    "switch_done": "Device detached. Pair it with the new shop's code in Settings.",
    "conn_ok": "Connection OK.", "conn_http": "The server answered with an error ({s}).", "conn_down": "Could not reach the server: {e}",
    "disc_confirm": "Scan the modem's stored messages for new senders? Only sender names and message counts (not the text) are suggested to the server, and nothing is deleted.",
    "disc_none": "No new senders found.", "disc_ok": "{n} new sender(s) suggested to the manager.", "disc_http": "Server error ({s}).",
    "quit_confirm": "Quitting stops SMS reception. Quit?", "tray_show": "Show",
    "n_sms_received": "{n} new SMS received.", "n_net_lost": "Lost connection to the server; messages stay queued.", "n_net_restored": "Connection to the server restored.",
    "n_queue_full": "Send queue is full: {n} messages (threshold {threshold}).", "n_loop_stopped": "The receiving service stopped; restart the app.",
    "n_modem_error": "Modem problem: {ports}",
    "upd_title": "Update", "upd_available": "Version {v} is available.", "upd_required": "This version is outdated and must be updated.",
    "upd_prompt": "Version {v} is available (current {cur}). Download and install?", "upd_nohash": "Warning: no SHA-256 is defined for this version, so the file cannot be verified.",
    "upd_downloading": "Downloading version {v}…", "upd_failed": "Update failed: {e}",
}

STRINGS = {"fa": FA, "en": EN}
_FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def set_lang(code):
    """زبان نامعتبر/خالی → فارسی (پیش‌فرض)."""
    global _lang
    _lang = code if code in STRINGS else DEFAULT_LANG
    return _lang


def get_lang():
    return _lang


def is_rtl(code=None):
    return (code or _lang) == "fa"


def t(key, **kw):
    s = STRINGS[_lang].get(key)
    if s is None:
        s = FA.get(key, key)
    if kw:
        try:
            return s.format(**kw)
        except (KeyError, IndexError, ValueError):
            return s
    return s


def num(n):
    """عدد با جداکننده‌ی هزارگان؛ در فارسی با رقم فارسی. ورودی نامعتبر → «—»."""
    try:
        s = f"{int(n):,}"
    except (TypeError, ValueError):
        return "—"
    return s.translate(_FA_DIGITS).replace(",", "٬") if _lang == "fa" else s
