"""تست برندینگ: فایل‌ها هستند، ico معتبر و چندسایزه است، PNGها شفاف‌اند، مسیر منبع در حالت exe درست است."""
import os, struct, sys
import branding

for f in branding.FILES:
    assert branding.have(f), f"فایل برند نیست: {f}"
ico = open(branding.resource_path("king.ico"), "rb").read()
res, typ, count = struct.unpack("<HHH", ico[:6])
assert (res, typ) == (0, 1) and count >= 5, "king.ico باید ICO معتبر با چند سایز باشد"
for f, size in (("logo.png", 64), ("watermark.png", 360)):
    d = open(branding.resource_path(f), "rb").read()
    assert d[:8] == b"\x89PNG\r\n\x1a\n", f
    w, h = struct.unpack(">II", d[16:24]); assert (w, h) == (size, size), (f, w, h)
    assert d[25] == 6, f"{f} باید RGBA (شفاف) باشد"  # color type 6
sys._MEIPASS = "/tmp/fake_meipass"
assert branding.resource_path("king.ico") == os.path.join("/tmp/fake_meipass", "king.ico"), "در exe باید از _MEIPASS خوانده شود"
del sys._MEIPASS
print("test_branding OK")
