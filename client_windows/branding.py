"""برندینگ ویندوز: آیکون برنامه، لوگوی عقاب در هدر و واترمارک پس‌زمینه.
مسیر فایل‌ها هم در حالت اسکریپت و هم داخل exe (PyInstaller --add-data) درست پیدا می‌شود."""
import os, sys

FILES = ("king.ico", "logo.png", "watermark.png")


def resource_path(name: str) -> str:
    base = getattr(sys, "_MEIPASS", None) or os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, name)


def have(name: str) -> bool:
    return os.path.isfile(resource_path(name))


def apply_icon(win) -> None:
    """آیکون نوار عنوان/تسک‌بار؛ هر خطایی بی‌صدا رد می‌شود (برند نباید برنامه را از کار بیندازد)."""
    try:
        if sys.platform == "win32" and have("king.ico"):
            win.iconbitmap(resource_path("king.ico")); return
    except Exception:
        pass
    try:
        if have("logo.png"):
            import tkinter as tk
            win._icon_img = tk.PhotoImage(file=resource_path("logo.png")); win.iconphoto(True, win._icon_img)
    except Exception:
        pass


def header(parent, side: str, title: str = "KING SMS CONNECT"):
    """نوار برند بالای پنجره: لوگو + نام (کنار راست در حالت راست‌به‌چپ)."""
    import tkinter as tk
    from tkinter import ttk
    bar = ttk.Frame(parent); bar.pack(fill="x", padx=14, pady=(10, 0))
    try:
        bar._img = tk.PhotoImage(file=resource_path("logo.png")); ttk.Label(bar, image=bar._img).pack(side=side)
    except Exception:
        pass
    ttk.Label(bar, text=title, font=("Tahoma", 15, "bold"), foreground="#b8860b").pack(side=side, padx=8)
    return bar


def watermark(parent) -> None:
    """عقاب کم‌رنگ وسط یک قاب، پشت بقیه‌ی ویجت‌ها (ttk.Label تا رنگ زمینه با تم هماهنگ بماند)."""
    try:
        import tkinter as tk
        from tkinter import ttk
        img = tk.PhotoImage(file=resource_path("watermark.png"))
        lab = ttk.Label(parent, image=img); lab._img = img
        lab.place(relx=0.5, rely=0.52, anchor="center"); lab.lower()
    except Exception:
        pass
