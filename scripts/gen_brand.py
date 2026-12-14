#!/usr/bin/env python3
"""ساخت لوگوی «عقاب سلطنتی» KING SMS از یک هندسه‌ی واحد → SVG، PNG، ICO و وکتور اندروید.
اجرا: python3 scripts/gen_brand.py   (نیاز: Pillow)"""
import os
from PIL import Image, ImageDraw

ROOT = os.path.join(os.path.dirname(__file__), "..")
GOLD_TOP, GOLD_BOT, BG = (255, 224, 138), (184, 134, 11), (10, 10, 12)

# هندسه‌ی نیمه‌ی راست بال (viewBox 200×200)؛ نیمه‌ی چپ قرینه می‌شود. عقاب رو‌به‌راست، بال‌ها افراشته.
WING_R = [(112, 68), (140, 44), (170, 26), (196, 12), (192, 34), (199, 40), (188, 52), (196, 62), (182, 70), (188, 84), (172, 86), (174, 100), (156, 96), (150, 108), (136, 100), (122, 102), (114, 88)]
mirror = lambda pts: [(200 - x, y) for x, y in pts]
WING_L = mirror(WING_R)
BODY = [(88, 62), (112, 62), (124, 84), (121, 118), (109, 138), (91, 138), (79, 118), (76, 84)]
TAIL = [(88, 134), (78, 170), (92, 178), (100, 190), (108, 178), (122, 170), (112, 134)]
CLAWS = [[(88, 136), (80, 154), (94, 146)], [(112, 136), (120, 154), (106, 146)]]
HEAD_P = [(92, 46), (95, 33), (106, 27), (116, 31), (119, 39), (134, 45), (126, 53), (119, 51), (114, 58), (110, 66), (92, 66), (89, 56)]
EYE = (108, 38)
pts = lambda p: " ".join(f"{x},{y}" for x, y in p)
dpath = lambda p: "M" + " L".join(f"{x} {y}" for x, y in p) + " Z"

def svg(bg=False):
    r = ""
    if bg:
        r += f'<rect width="200" height="200" rx="44" fill="rgb{BG}"/><circle cx="100" cy="100" r="92" fill="none" stroke="#d4af37" stroke-width="3" opacity=".55"/>'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200"><defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="#ffe08a"/><stop offset="1" stop-color="#b8860b"/></linearGradient></defs>{r}'
            f'<g fill="url(#g)"><polygon points="{pts(WING_L)}"/><polygon points="{pts(WING_R)}"/><polygon points="{pts(TAIL)}"/>'
            f'<polygon points="{pts(BODY)}"/><polygon points="{pts(HEAD_P)}"/>' + "".join(f'<polygon points="{pts(c)}"/>' for c in CLAWS) + '</g>'
            f'<circle cx="{EYE[0]}" cy="{EYE[1]}" r="2.6" fill="#0a0a0c"/></svg>')

def render(size, bg=True):
    k = 4; S = size * k; f = S / 200
    sc = lambda p: [(x * f, y * f) for x, y in p]
    mask = Image.new("L", (S, S), 0); d = ImageDraw.Draw(mask)
    for p in (WING_L, WING_R, TAIL, BODY, HEAD_P, *CLAWS): d.polygon(sc(p), fill=255)
    grad = Image.new("RGB", (S, S)); gd = ImageDraw.Draw(grad)
    for y in range(S):
        t = y / S; gd.line([(0, y), (S, y)], fill=tuple(round(GOLD_TOP[i] + (GOLD_BOT[i] - GOLD_TOP[i]) * t) for i in range(3)))
    out = Image.new("RGBA", (S, S), BG + (255,) if bg else (0, 0, 0, 0))
    if bg:
        rr = Image.new("L", (S, S), 0); ImageDraw.Draw(rr).rounded_rectangle([0, 0, S - 1, S - 1], radius=int(44 * f), fill=255)
        ring = ImageDraw.Draw(out); ring.ellipse([8 * f, 8 * f, 192 * f, 192 * f], outline=(212, 175, 55, 140), width=max(1, int(3 * f)))
    out.paste(grad, (0, 0), mask)
    dd = ImageDraw.Draw(out)
    dd.ellipse([(EYE[0] - 2.6) * f, (EYE[1] - 2.6) * f, (EYE[0] + 2.6) * f, (EYE[1] + 2.6) * f], fill=(10, 10, 12, 255))
    if bg:
        clip = Image.new("RGBA", (S, S), (0, 0, 0, 0)); clip.paste(out, (0, 0), rr); out = clip
    return out.resize((size, size), Image.LANCZOS)

def write(path, data, mode="w"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, mode, **({"encoding": "utf-8"} if mode == "w" else {})) as f: f.write(data)

if __name__ == "__main__":
    A = lambda *p: os.path.join(ROOT, *p)
    write(A("assets", "eagle.svg"), svg(False)); write(A("assets", "eagle_icon.svg"), svg(True))
    for n in (192, 512): render(n).save(A("dashboard", f"icon-{n}.png"))
    render(256, False).save(A("assets", "eagle.png")); render(256).save(A("assets", "eagle_icon.png"))
    render(256).save(A("client_windows", "king.ico"), sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    render(64, False).save(A("client_windows", "logo.png"))
    wm = render(360, False); a = wm.getchannel("A").point(lambda v: int(v * 0.11)); wm.putalpha(a); wm.save(A("client_windows", "watermark.png"))
    # اندروید: وکتور طلایی ساده (آیکون برنامه = پس‌زمینه‌ی مشکی + عقاب؛ واترمارک = همان عقاب با شفافیت)
    vec = lambda color, w, h: (f'<?xml version="1.0" encoding="utf-8"?>\n<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="{w}dp" android:height="{h}dp" android:viewportWidth="200" android:viewportHeight="200">\n'
        + "".join(f'  <path android:fillColor="{color}" android:pathData="{dpath(p)}"/>\n' for p in (WING_L, WING_R, TAIL, BODY))
        + f'  <path android:fillColor="{color}" android:pathData="{dpath(HEAD_P)}"/>\n'
        + ''.join(f'  <path android:fillColor="{color}" android:pathData="{dpath(c)}"/>\n' for c in CLAWS) + '</vector>\n')
    R = A("client_android", "app", "src", "main", "res")
    write(os.path.join(R, "drawable", "ic_eagle.xml"), vec("#FFD4AF37", 96, 96))
    write(os.path.join(R, "drawable", "ic_eagle_wm.xml"), vec("#1FD4AF37", 260, 260))
    write(os.path.join(R, "drawable", "ic_eagle_fg.xml"), vec("#FFD4AF37", 108, 108).replace('android:viewportWidth="200" android:viewportHeight="200"', 'android:viewportWidth="200" android:viewportHeight="200"').replace("<path", '<path', 1))
    write(os.path.join(R, "values", "colors.xml"), '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n    <color name="ic_launcher_bg">#0A0A0C</color>\n</resources>\n')
    write(os.path.join(R, "mipmap-anydpi-v26", "ic_launcher.xml"), '<?xml version="1.0" encoding="utf-8"?>\n<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n    <background android:drawable="@color/ic_launcher_bg"/>\n    <foreground>\n        <inset android:drawable="@drawable/ic_eagle_fg" android:inset="22%"/>\n    </foreground>\n</adaptive-icon>\n')
    write(os.path.join(R, "drawable", "bg_eagle.xml"), '<?xml version="1.0" encoding="utf-8"?>\n<layer-list xmlns:android="http://schemas.android.com/apk/res/android">\n    <item android:drawable="@drawable/ic_eagle_wm" android:gravity="center" android:width="260dp" android:height="260dp"/>\n</layer-list>\n')
    print("OK")
