# -*- coding: utf-8 -*-
"""منطق خالص تشخیص لبه‌ی رویدادها برای اعلان‌ها (بدون tkinter/شبکه). خروجی: فهرست (کلید، پارامترها)."""


class NotifyState:
    def __init__(self, sms_rate_sec=30, net_debounce_sec=20, hysteresis=0.8, modem_cooldown_sec=120):
        self.sms_rate, self.net_debounce, self.hyst, self.modem_cooldown = sms_rate_sec, net_debounce_sec, hysteresis, modem_cooldown_sec
        self._rx_seen = None          # مبنای شمارنده‌ی دریافت (اولین فراخوانی اعلان نمی‌دهد)
        self._sms_pending, self._sms_last = 0, None
        self._down_since, self._lost = None, False
        self._q_alert = False
        self._loop_alert = False
        self._modem_notified, self._modem_last = set(), None

    def step(self, now, server_ok, pending, rx_count, loop_alive, modem_errors, threshold):
        ev = []
        # --- دریافت پیامک: تجمیعی و محدود به یک اعلان در هر sms_rate ثانیه
        if self._rx_seen is None:
            self._rx_seen = rx_count
        delta = rx_count - self._rx_seen
        self._rx_seen = rx_count
        if delta > 0:
            self._sms_pending += delta
        if self._sms_pending > 0 and (self._sms_last is None or now - self._sms_last >= self.sms_rate):
            ev.append(("sms_received", {"n": self._sms_pending}))
            self._sms_pending, self._sms_last = 0, now
        # --- اینترنت: فقط بعد از قطعی پایدار (debounce) و یک‌بار؛ سپس یک‌بار «وصل شد»
        if server_ok is False:
            if self._down_since is None:
                self._down_since = now
            if not self._lost and now - self._down_since >= self.net_debounce:
                self._lost = True
                ev.append(("net_lost", {}))
        elif server_ok is True:
            self._down_since = None
            if self._lost:
                self._lost = False
                ev.append(("net_restored", {}))
        # --- پر شدن صف: یک‌بار در هر عبور از آستانه؛ بازتنظیم فقط پس از افت زیر hysteresis*آستانه
        if threshold and threshold > 0:
            if pending >= threshold and not self._q_alert:
                self._q_alert = True
                ev.append(("queue_full", {"n": pending, "threshold": threshold}))
            elif self._q_alert and pending < threshold * self.hyst:
                self._q_alert = False
        else:
            self._q_alert = False
        # --- توقف حلقه‌ی سرویس
        if not loop_alive and not self._loop_alert:
            self._loop_alert = True
            ev.append(("loop_stopped", {}))
        elif loop_alive:
            self._loop_alert = False
        # --- قطع/خطای مودم (هر پورت یک‌بار؛ با فاصله‌ی حداقلی برای جلوگیری از اعلان‌های پشت‌سرهم در نوسان)
        errs = set(modem_errors or ())
        self._modem_notified &= errs
        new = errs - self._modem_notified
        if new and (self._modem_last is None or now - self._modem_last >= self.modem_cooldown):
            self._modem_notified |= new
            self._modem_last = now
            ev.append(("modem_error", {"ports": ", ".join(sorted(new))}))
        return ev
