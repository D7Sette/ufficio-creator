"""Genera le texture degli schermi di ogni reparto (finte interfacce, ma credibili)."""
import os, random, math, glob
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = os.path.join(os.path.dirname(__file__), "tex")
os.makedirs(OUT, exist_ok=True)
F = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
FR = "/usr/share/fonts/opentype/inter/Inter-Regular.otf" if os.path.exists("/usr/share/fonts/opentype/inter/Inter-Regular.otf") else F
random.seed(7)

COL = {
    "dir": "#F5B942", "str": "#8B6CFF", "scr": "#4F8BFF", "mon": "#FF6B4A", "col": "#FF4FA3",
    "aud": "#2EC4B6", "cop": "#FFD23F", "seo": "#3DDC84", "cpy": "#E5484D", "sho": "#00C2FF",
    "dis": "#A78BFA", "ana": "#5EEAD4", "spo": "#F59E0B", "tu": "#FFFFFF",
}


def hx(h, a=255):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


def base(w=512, h=320, title="", c="#ffffff"):
    im = Image.new("RGBA", (w, h), (14, 16, 24, 255))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w, 26], fill=(24, 27, 38, 255))
    for i, cc in enumerate(["#ff5f57", "#febc2e", "#28c840"]):
        d.ellipse([8 + i * 14, 9, 17 + i * 14, 18], fill=hx(cc))
    d.text((60, 5), title, font=ImageFont.truetype(F, 14), fill=hx(c))
    return im, d


def mon():
    im, d = base(title="Montaggio · Timeline", c=COL["mon"])
    d.rectangle([110, 36, 400, 180], fill=(30, 34, 48, 255))
    d.rectangle([120, 44, 390, 172], fill=(70, 90, 120, 255))
    d.ellipse([220, 70, 290, 140], fill=(225, 180, 150, 255))
    d.line([20, 196, 492, 196], fill=(60, 64, 80, 255), width=1)
    for t in range(5):
        y = 205 + t * 22
        x = 20
        while x < 490:
            w = random.randint(30, 110)
            cc = [COL["mon"], COL["scr"], COL["aud"], COL["cop"], COL["sho"]][t]
            d.rounded_rectangle([x, y, min(x + w, 490), y + 16], 3, fill=hx(cc, 210))
            x += w + random.randint(2, 10)
    d.line([300, 190, 300, 315], fill=(255, 255, 255, 255), width=2)
    return im


def col():
    im, d = base(title="Color · Scopes", c=COL["col"])
    d.rectangle([14, 36, 250, 190], fill=(5, 6, 10, 255))
    for x in range(14, 250, 2):
        for _ in range(6):
            y = int(110 + 50 * math.sin(x / 30) + random.gauss(0, 18))
            d.point((x, max(40, min(186, y))), fill=(120, 255, 160, 200))
    for i, cc in enumerate(["#ff5577", "#55ff99", "#5599ff"]):
        cx, cy = 300 + i * 70, 110
        d.ellipse([cx - 30, cy - 30, cx + 30, cy + 30], outline=hx(cc), width=3)
        d.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=(255, 255, 255, 255))
    for i in range(3):
        d.rounded_rectangle([20 + i * 160, 220, 160 + i * 160, 300], 6, fill=(30, 34, 48, 255))
        d.rectangle([28 + i * 160, 228, 152 + i * 160, 292], fill=hx(["#c98a5a", "#6f8fb8", "#d9a35f"][i]))
    return im


def aud():
    im, d = base(title="Audio · Mix  -14 LUFS", c=COL["aud"])
    for x in range(14, 420):
        a = abs(math.sin(x / 9) * math.sin(x / 47)) * 60 + random.random() * 12
        d.line([x, 110 - a, x, 110 + a], fill=hx(COL["aud"], 230))
    for i in range(6):
        h = random.randint(40, 140)
        d.rectangle([440 + i * 11, 300 - h, 448 + i * 11, 300], fill=hx("#3ddc84" if h < 110 else "#febc2e"))
    for i in range(8):
        d.rounded_rectangle([20 + i * 50, 200, 50 + i * 50, 300], 4, fill=(30, 34, 48, 255))
        y = random.randint(215, 280)
        d.rectangle([24 + i * 50, y, 46 + i * 50, y + 8], fill=(220, 220, 230, 255))
    return im


def cop(thumbs):
    im, d = base(title="Copertine · Test & Compare", c=COL["cop"])
    for i in range(6):
        x, y = 16 + (i % 3) * 164, 40 + (i // 3) * 138
        if thumbs:
            t = Image.open(thumbs[i % len(thumbs)]).convert("RGBA").resize((150, 84))
            im.paste(t, (x, y))
        else:
            d.rectangle([x, y, x + 150, y + 84], fill=hx(COL["cop"]))
        d.text((x, y + 90), ["A 6,1%", "B 4,8%", "C 7,4%", "D 5,2%", "E 3,9%", "F 6,6%"][i],
               font=ImageFont.truetype(F, 14), fill=hx(COL["cop"]))
    return im


def text_doc(title, c, lines=12):
    im, d = base(title=title, c=c)
    d.rectangle([60, 36, 452, 316], fill=(236, 238, 244, 255))
    y = 50
    for i in range(lines):
        w = random.randint(180, 360)
        col_ = hx(c) if i in (0, 5) else (70, 76, 90, 255)
        d.rounded_rectangle([80, y, 80 + w, y + 8], 3, fill=col_)
        y += 20
    return im


def seo():
    im, d = base(title="Titoli · SEO · CTR", c=COL["seo"])
    for i in range(4):
        y = 44 + i * 46
        d.rounded_rectangle([16, y, 496, y + 36], 6, fill=(30, 34, 48, 255))
        d.rounded_rectangle([26, y + 13, 26 + random.randint(200, 330), y + 23], 4, fill=(200, 205, 220, 255))
        w = random.randint(40, 110)
        d.rounded_rectangle([380, y + 11, 380 + w, y + 25], 4, fill=hx(COL["seo"]))
    d.text((16, 236), "CTR stimato", font=ImageFont.truetype(F, 16), fill=(200, 205, 220, 255))
    d.rounded_rectangle([16, 266, 496, 290], 8, fill=(30, 34, 48, 255))
    d.rounded_rectangle([16, 266, 380, 290], 8, fill=hx(COL["seo"]))
    return im


def ana(w=512, h=320, big=False):
    im, d = base(w, h, title="Analytics · Crescita del canale", c=COL["ana"])
    pts = []
    v = h * 0.75
    for i in range(40):
        v -= random.uniform(-6, 12) * (h / 320)
        pts.append((20 + i * (w - 40) / 39, max(40, v)))
    d.line(pts, fill=hx(COL["ana"]), width=4 if big else 3)
    for x, y in pts[::4]:
        d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=hx(COL["ana"]))
    if big:
        for i, (k, val) in enumerate([("Iscritti", "2.520"), ("Views 28g", "41,3K"), ("CTR", "6,8%"), ("Retention", "54%")]):
            x = 30 + i * (w - 60) / 4
            d.text((x, h - 110), k, font=ImageFont.truetype(F, 26), fill=(160, 170, 190, 255))
            d.text((x, h - 76), val, font=ImageFont.truetype(F, 48), fill=(255, 255, 255, 255))
    return im


def strat():
    im, d = base(title="Strategia · Trend", c=COL["str"])
    for i in range(3):
        x = 16 + i * 166
        d.rounded_rectangle([x, 40, x + 150, 160], 8, fill=(30, 34, 48, 255))
        d.text((x + 10, 50), f"Idea {i + 1}", font=ImageFont.truetype(F, 16), fill=hx(COL["str"]))
        d.text((x + 10, 120), ["18/20", "15/20", "12/20"][i], font=ImageFont.truetype(F, 22), fill=(255, 255, 255, 255))
    pts = [(20 + i * 12, 300 - (i ** 1.6) * 1.2 - random.random() * 10) for i in range(40)]
    d.line(pts, fill=hx(COL["str"]), width=3)
    return im


def cpy():
    im, d = base(title="Copyright · Sicurezza", c=COL["cpy"])
    d.polygon([(256, 50), (330, 80), (320, 170), (256, 210), (192, 170), (182, 80)], fill=hx("#3ddc84"))
    d.line([(222, 130), (248, 156), (296, 104)], fill=(255, 255, 255, 255), width=10)
    for i, t in enumerate(["Musica: libreria YouTube", "B-roll: proprio", "Marchi: sfocati"]):
        d.text((120, 226 + i * 28), "✓ " + t, font=ImageFont.truetype(F, 18), fill=(220, 225, 235, 255))
    return im


def sho():
    im, d = base(title="Short · Reels · TikTok", c=COL["sho"])
    for i in range(4):
        x = 24 + i * 122
        d.rounded_rectangle([x, 40, x + 100, 300], 12, fill=(30, 34, 48, 255))
        d.rounded_rectangle([x + 6, 50, x + 94, 290], 8, fill=hx(["#ff6b4a", "#00c2ff", "#ffd23f", "#8b6cff"][i], 200))
        d.rounded_rectangle([x + 14, 240, x + 86, 256], 4, fill=(255, 255, 255, 255))
    return im


def dis():
    im, d = base(title="Distribuzione · Calendario", c=COL["dis"])
    for r in range(5):
        for c_ in range(7):
            x, y = 16 + c_ * 70, 40 + r * 55
            d.rounded_rectangle([x, y, x + 64, y + 50], 5, fill=(30, 34, 48, 255))
            if random.random() < 0.35:
                d.rounded_rectangle([x + 4, y + 24, x + 60, y + 44], 4, fill=hx(random.choice([COL["dis"], COL["sho"], COL["mon"]])))
    return im


def spo():
    im, d = base(title="Sponsorship · Pipeline", c=COL["spo"])
    for c_, name in enumerate(["Contatti", "Proposta", "Firmato"]):
        x = 16 + c_ * 166
        d.text((x, 34), name, font=ImageFont.truetype(F, 14), fill=hx(COL["spo"]))
        for r in range(3 - c_):
            d.rounded_rectangle([x, 60 + r * 80, x + 150, 128 + r * 80], 8, fill=(30, 34, 48, 255))
            d.rounded_rectangle([x + 10, 72 + r * 80, x + 110, 82 + r * 80], 4, fill=(200, 205, 220, 255))
    return im


def dir_():
    im, d = base(title="Direttore · Catena di produzione", c=COL["dir"])
    for c_ in range(4):
        x = 12 + c_ * 125
        d.rounded_rectangle([x, 36, x + 117, 312], 8, fill=(24, 27, 38, 255))
        for r in range(random.randint(2, 5)):
            cc = random.choice(list(COL.values()))
            d.rounded_rectangle([x + 6, 46 + r * 52, x + 111, 92 + r * 52], 6, fill=(36, 40, 56, 255))
            d.rectangle([x + 6, 46 + r * 52, x + 11, 92 + r * 52], fill=hx(cc))
    return im


def neon_wall():
    w, h = 1024, 512
    im = ana(w, h, big=True)
    return im


def main():
    thumbs = sorted(glob.glob("/mnt/project-files/ufficio-creator/prova-copertine/copertina_*.jpg"))
    tex = {
        "mon": mon(), "col": col(), "aud": aud(), "cop": cop(thumbs), "seo": seo(), "ana": ana(),
        "str": strat(), "scr": text_doc("Script · Gancio e scheda riprese", COL["scr"]), "cpy": cpy(),
        "sho": sho(), "dis": dis(), "spo": spo(), "dir": dir_(), "wall_ana": neon_wall(),
    }
    for k, im in tex.items():
        im.convert("RGB").save(os.path.join(OUT, f"screen_{k}.png"))
    for i, t in enumerate(thumbs[:6]):
        Image.open(t).convert("RGB").resize((640, 360)).save(os.path.join(OUT, f"thumb_{i}.jpg"), quality=88)
    print("ok", len(tex), "schermi,", len(thumbs), "copertine")


if __name__ == "__main__":
    main()
