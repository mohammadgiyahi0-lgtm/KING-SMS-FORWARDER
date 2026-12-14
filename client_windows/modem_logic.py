# -*- coding: utf-8 -*-
"""منطق خالص مودم: پارس هویت (AT+CGMI/CGMM)، نام نمایشی، مودم پیش‌فرض و بار heartbeat (فیلد modems)."""


def parse_identity(out, cmd):
    """اولین خط معنادار پاسخ AT (بدون echo دستور، OK و خطا). رشته‌ی خالی اگر چیزی نبود."""
    c = cmd.strip().upper()
    for ln in str(out).splitlines():
        ln = ln.strip()
        u = ln.upper()
        if not ln or u == "OK" or u == c or u.startswith("ERROR") or u.startswith("+CME") or u.startswith("+CMS"):
            continue
        return ln[:60]
    return ""


def modem_name(port, ident):
    ident = ident or {}
    man, mod = (ident.get("manufacturer") or "").strip(), (ident.get("model") or "").strip()
    if mod and man and man.lower() not in mod.lower():
        return f"{man} {mod}"[:40]
    return (mod or man or port)[:40]


def default_port(ports, wanted):
    """پورت پیش‌فرض معتبر: همان انتخاب کاربر اگر در فهرست پورت‌ها باشد، وگرنه اولین پورت."""
    if wanted in ports:
        return wanted
    return ports[0] if ports else ""


def build_modems(ports, mstat, msig, mident, last_rx, wanted_default):
    """دقیقاً فیلدهای مورد قبول cleanModems سرور: port,name,manufacturer,model,status,signal,default,last_rx."""
    dflt = default_port(ports, wanted_default)
    out = []
    for p in ports:
        ident = mident.get(p) or {}
        out.append({
            "port": p, "name": modem_name(p, ident),
            "manufacturer": ident.get("manufacturer") or None, "model": ident.get("model") or None,
            "status": mstat.get(p) or "off", "signal": msig.get(p),
            "default": p == dflt, "last_rx": last_rx.get(p),
        })
    return out
