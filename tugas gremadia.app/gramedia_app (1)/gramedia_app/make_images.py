"""
Pembuat gambar untuk aplikasi Gramedia demo.
Menghasilkan ke folder images/ : sampul buku (3 ukuran), banner, ilustrasi login, logo.
Butuh Pillow:  pip install pillow
Jalankan   :  python make_images.py
(Gambar sudah disertakan di dalam zip, script ini hanya untuk membuat ulang / mengubah desain.)
"""
import math
import os
import random
import textwrap

from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "images")
os.makedirs(OUT, exist_ok=True)

BOLD_CANDS = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf",
              "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
              "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]
REG_CANDS = ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
             "C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf",
             "/System/Library/Fonts/Supplemental/Arial.ttf",
             "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"]


def font(size, bold=True):
    for p in (BOLD_CANDS if bold else REG_CANDS):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


BOOKS = [
    (1, "Atomic Habits", "James Clear", "Self Improvement", "#F2B134", "Gramedia Pustaka Utama"),
    (2, "Laut Bercerita", "Leila S. Chudori", "Novel", "#1B6CA8", "KPG"),
    (3, "Filosofi Teras", "Henry Manampiring", "Self Improvement", "#2E9E5B", "Kompas"),
    (4, "Bumi", "Tere Liye", "Novel", "#7B4FA3", "Gramedia Pustaka Utama"),
    (5, "Sapiens", "Yuval Noah Harari", "Sejarah", "#C0392B", "KPG"),
    (6, "Python Crash Course", "Eric Matthes", "Komputer", "#306998", "No Starch Press"),
    (7, "Clean Code", "Robert C. Martin", "Komputer", "#34495E", "Prentice Hall"),
    (8, "Dilan 1990", "Pidi Baiq", "Novel", "#E67E22", "Pastel Books"),
    (9, "Detective Conan Vol. 100", "Gosho Aoyama", "Komik", "#2980B9", "Elex Media"),
    (10, "One Piece Vol. 105", "Eiichiro Oda", "Komik", "#D35400", "Elex Media"),
    (11, "Rich Dad Poor Dad", "Robert T. Kiyosaki", "Bisnis", "#8E44AD", "Gramedia Pustaka Utama"),
    (12, "Hujan", "Tere Liye", "Novel", "#16A085", "Gramedia Pustaka Utama"),
]


def hex2rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(c1, c2, t):
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


def gradient(w, h, top, bottom):
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        d.line([(0, y), (w, y)], fill=mix(top, bottom, y / (h - 1)))
    return img


def wrap_text(draw, text, fnt, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=fnt) <= max_w:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


# ---------------- Motif per kategori (digambar semi transparan) ----------------
def motif(layer, cat, W, H, seed):
    d = ImageDraw.Draw(layer, "RGBA")
    rnd = random.Random(seed)
    white = (255, 255, 255)
    top = int(H * 0.08)
    area_h = int(H * 0.45)
    cx = W // 2
    if cat == "Novel":  # bulan + gunung + gelombang
        d.ellipse([cx - 110, top + 20, cx + 110, top + 240], fill=white + (70,))
        d.ellipse([cx - 70, top + 60, cx + 70, top + 200], fill=white + (90,))
        base = top + area_h
        for k, (a, hgt) in enumerate([(0.0, 150), (0.35, 190), (0.7, 130)]):
            x0 = int(W * a) - 40
            d.polygon([(x0, base), (x0 + 200, base - hgt), (x0 + 400, base)], fill=white + (45 + k * 15,))
        for i in range(5):
            y = base + 10 + i * 14
            pts = [(x, y + 6 * math.sin(x / 28 + i)) for x in range(0, W + 1, 6)]
            d.line(pts, fill=white + (80,), width=3)
    elif cat == "Self Improvement":  # matahari terbit + tangga
        d.ellipse([cx - 120, top + 60, cx + 120, top + 300], fill=white + (60,))
        for a in range(0, 360, 20):
            r1, r2 = 150, 230
            x1, y1 = cx + r1 * math.cos(math.radians(a)), top + 180 + r1 * math.sin(math.radians(a))
            x2, y2 = cx + r2 * math.cos(math.radians(a)), top + 180 + r2 * math.sin(math.radians(a))
            d.line([(x1, y1), (x2, y2)], fill=white + (70,), width=5)
        for i in range(5):
            d.rectangle([cx - 150 + i * 60, top + 340 - i * 28, cx - 90 + i * 60, top + 400], fill=white + (60 + i * 15,))
    elif cat == "Komputer":  # kode + grid titik
        for gx in range(8):
            for gy in range(5):
                d.ellipse([40 + gx * 66, top + gy * 66, 52 + gx * 66, top + 12 + gy * 66], fill=white + (60,))
        d.text((cx, top + 190), "</>", font=font(170), fill=white + (150,), anchor="mm")
        d.rectangle([60, top + 330, W - 60, top + 346], fill=white + (60,))
        d.rectangle([60, top + 360, W - 200, top + 376], fill=white + (60,))
    elif cat == "Komik":  # starburst + halftone
        pts = []
        for i in range(32):
            r = 230 if i % 2 == 0 else 130
            a = math.radians(i * 360 / 32)
            pts.append((cx + r * math.cos(a), top + 210 + r * math.sin(a)))
        d.polygon(pts, fill=white + (85,))
        for gx in range(14):
            for gy in range(8):
                r = 3 + (gy * 0.6)
                d.ellipse([gx * 40 - r, top + 360 + gy * 18 - r, gx * 40 + r, top + 360 + gy * 18 + r], fill=white + (70,))
        d.text((cx, top + 210), "!!", font=font(150), fill=white + (200,), anchor="mm")
    elif cat == "Bisnis":  # grafik batang + koin
        for i, hgt in enumerate([80, 130, 110, 190, 250, 320]):
            x = 60 + i * 70
            d.rectangle([x, top + 400 - hgt, x + 48, top + 400], fill=white + (70 + i * 10,))
        pts = [(60 + i * 70 + 24, top + 380 - h) for i, h in enumerate([80, 130, 110, 190, 250, 320])]
        d.line(pts, fill=white + (200,), width=6)
        d.ellipse([W - 190, top + 10, W - 60, top + 140], fill=white + (110,))
        d.text((W - 125, top + 75), "$", font=font(100), fill=(0, 0, 0, 90), anchor="mm")
    elif cat == "Sejarah":  # pilar + lengkung
        for i in range(5):
            x = 60 + i * 88
            d.rectangle([x, top + 130, x + 44, top + 400], fill=white + (65,))
            d.rectangle([x - 8, top + 118, x + 52, top + 136], fill=white + (95,))
            d.rectangle([x - 8, top + 396, x + 52, top + 414], fill=white + (95,))
        d.polygon([(40, top + 118), (cx, top), (W - 40, top + 118)], fill=white + (95,))
    # bintang kecil acak
    for _ in range(14):
        x, y, r = rnd.randint(10, W - 10), rnd.randint(10, int(H * 0.5)), rnd.randint(2, 5)
        d.ellipse([x - r, y - r, x + r, y + r], fill=white + (120,))


def make_cover(book, W=540, H=720):
    _id, title, author, cat, color, pub = book
    base = hex2rgb(color)
    img = gradient(W, H, mix(base, (255, 255, 255), 0.25), mix(base, (0, 0, 0), 0.45)).convert("RGBA")
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    motif(layer, cat, W, H, _id)
    img = Image.alpha_composite(img, layer).convert("RGB")  # RGB agar transparansi ter-blend
    d = ImageDraw.Draw(img, "RGBA")

    # panel judul
    py = int(H * 0.60)
    d.rectangle([0, py, W, H], fill=(0, 0, 0, 105))
    d.rectangle([0, py, W, py + 6], fill=(255, 255, 255, 220))
    fs = 62
    while True:
        f = font(fs)
        lines = wrap_text(d, title.upper(), f, W - 90)
        fits_w = all(d.textlength(l, font=f) <= W - 90 for l in lines)
        if fits_w and len(lines) * fs * 1.15 <= 128:
            break
        fs -= 2
    y = py + 28 + int((128 - len(lines) * fs * 1.15) / 2)
    for l in lines:
        d.text((W // 2, y), l, font=f, fill="white", anchor="mt")
        y += int(fs * 1.15)
    d.line([(W // 2 - 50, H - 118), (W // 2 + 50, H - 118)], fill=(255, 255, 255, 200), width=3)
    d.text((W // 2, H - 90), author, font=font(30, False), fill="white", anchor="mt")
    d.text((W // 2, H - 40), pub.upper(), font=font(18), fill=(255, 255, 255, 190), anchor="mt")
    d.text((W // 2, 26), cat.upper(), font=font(20), fill=(255, 255, 255, 200), anchor="mt")

    # punggung buku + bingkai + bayangan halus
    for x in range(34):
        d.line([(x, 0), (x, H)], fill=(0, 0, 0, int(95 * (1 - x / 34))))
    d.rectangle([0, 0, W - 1, H - 1], outline=(0, 0, 0, 90), width=3)
    return img.convert("RGB")


def save_sizes(img, name, sizes):
    for tag, (w, h) in sizes.items():
        img.resize((w, h), Image.LANCZOS).save(os.path.join(OUT, f"{name}_{tag}.png"))


# ---------------- Banner ----------------
def make_banner(W=1060, H=170):
    img = gradient(W, H, (255, 150, 40), (236, 98, 10)).convert("RGBA")
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    for i in range(7):
        d.ellipse([W - 330 + i * 40, -80 + i * 22, W - 120 + i * 40, 130 + i * 22], outline=(255, 255, 255, 40), width=3)
    # tumpukan buku
    cols = [(0, 96, 175), (46, 158, 91), (123, 79, 163), (192, 57, 43), (242, 177, 52)]
    by = H - 16
    for i, c in enumerate(cols):
        w = 250 - i * 16
        x0 = W - 420 + (i % 2) * 16
        d.rounded_rectangle([x0, by - 26, x0 + w, by], 6, fill=c + (255,))
        d.rectangle([x0 + 14, by - 20, x0 + w - 14, by - 16], fill=(255, 255, 255, 150))
        by -= 28
    # lencana diskon
    d.ellipse([W - 160, 24, W - 28, 156], fill=(255, 255, 255, 255))
    d.ellipse([W - 150, 34, W - 38, 146], outline=(245, 130, 32, 255), width=3)
    img = Image.alpha_composite(img, layer)
    d = ImageDraw.Draw(img)
    d.text((36, 22), "FESTIVAL BUKU AKHIR TAHUN", font=font(34), fill="white")
    d.text((36, 78), "Diskon hingga 30% untuk ribuan judul pilihan", font=font(20, False), fill="white")
    d.rounded_rectangle([36, 118, 290, 152], 17, fill="white")
    d.text((163, 135), "Kode: GRAMEDIA10", font=font(17), fill=(236, 98, 10), anchor="mm")
    d.text((W - 94, 76), "30%", font=font(40), fill=(236, 98, 10), anchor="mm")
    d.text((W - 94, 112), "DISKON", font=font(15), fill=(120, 120, 120), anchor="mm")
    img.convert("RGB").save(os.path.join(OUT, "banner.png"))


# ---------------- Ilustrasi sisi login ----------------
def make_login_art(W=470, H=640):
    img = gradient(W, H, (0, 110, 200), (0, 52, 110)).convert("RGBA")
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    rnd = random.Random(7)
    for _ in range(26):
        x, y, r = rnd.randint(0, W), rnd.randint(0, H), rnd.randint(14, 70)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, rnd.randint(10, 28)))
    # rak buku
    shelf_y = [330, 450, 570]
    palette = [(242, 177, 52), (46, 158, 91), (192, 57, 43), (123, 79, 163), (245, 245, 245), (230, 126, 34), (22, 160, 133)]
    for sy in shelf_y:
        x = 36
        while x < W - 60:
            w, h = rnd.randint(22, 40), rnd.randint(70, 105)
            c = rnd.choice(palette)
            d.rounded_rectangle([x, sy - h, x + w, sy], 4, fill=c + (255,))
            d.rectangle([x + 4, sy - h + 10, x + w - 4, sy - h + 14], fill=(255, 255, 255, 140))
            x += w + 3
        d.rectangle([20, sy, W - 20, sy + 10], fill=(255, 255, 255, 230))
    img = Image.alpha_composite(img, layer)
    d = ImageDraw.Draw(img)
    d.text((W // 2, 80), "Gramedia", font=font(54), fill="white", anchor="mm")
    d.text((W // 2, 140), "Toko Buku Online Terlengkap", font=font(22, False), fill=(215, 235, 255), anchor="mm")
    d.text((W // 2, 200), "Baca. Belajar. Bertumbuh.", font=font(20), fill=(255, 190, 110), anchor="mm")
    img.convert("RGB").save(os.path.join(OUT, "login_art.png"))


def make_logo(h=44):
    img = Image.new("RGBA", (215, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # ikon buku
    d.polygon([(4, 12), (22, 8), (22, 36), (4, 40)], fill=(255, 255, 255, 255))
    d.polygon([(22, 8), (40, 12), (40, 40), (22, 36)], fill=(255, 190, 110, 255))
    d.text((50, h // 2), "Gramedia", font=font(28), fill="white", anchor="lm")
    img.save(os.path.join(OUT, "logo.png"))


if __name__ == "__main__":
    SIZES = {"card": (180, 240), "detail": (270, 360), "thumb": (60, 80)}
    for b in BOOKS:
        save_sizes(make_cover(b), f"cover{b[0]}", SIZES)
    make_banner()
    make_login_art()
    make_logo()
    print("Selesai ->", OUT)
