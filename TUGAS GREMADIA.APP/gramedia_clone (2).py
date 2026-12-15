#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GRAMEDIA.COM CLONE  -  Python GUI (Tkinter)
=============================================
Program contoh (kuis praktek) yang meniru tampilan & alur belanja toko buku
online https://www.gramedia.com/ :

  Tampilan : top bar (Promo / Toko Kami / Hubungi Kami), header + pencarian,
             menu kategori, banner promo (auto-slide), Year End Sale,
             Buku Terlaris, Rekomendasi Brand Pilihan, footer.
  Proses   : Daftar/Masuk -> cari & filter produk -> detail produk ->
             keranjang (centang, qty, voucher) -> checkout (alamat, kurir,
             pembayaran) -> instruksi bayar -> riwayat & status pesanan.

Catatan: Data produk diambil dari halaman depan gramedia.com; data tambahan
dan semua voucher/toko adalah DATA CONTOH untuk simulasi (bukan transaksi asli).

Tambahan versi ini:
  * Menu Awal (sebelum masuk aplikasi): Belanja sebagai Pelanggan / Login Admin
  * Login Admin dengan password (bawaan: admin123 -> WAJIB diganti di Panel Admin)
  * Panel Admin: kelola produk (tambah/edit/hapus), ganti foto produk,
    kelola pesanan, baca pesan masuk, ganti password
  * Gambar produk & ikon menu. Foto asli: taruh file <id-produk>.png/.jpg di folder
    "gambar" (atau lewat Panel Admin > Ganti Foto). Tanpa foto -> gambar bawaan.
    (JPG/WEBP butuh Pillow: pip install pillow; PNG/GIF jalan tanpa Pillow)

Cara menjalankan :  python gramedia_clone.py        (Python 3.8+, tkinter)
"""

import tkinter as tk
from tkinter import ttk, messagebox
import tkinter.font as tkfont
import json
import os
import re
import random
import hashlib
import datetime
import webbrowser
import shutil
import hmac
from tkinter import filedialog

try:                                   # Pillow opsional (untuk foto JPG/WEBP)
    from PIL import Image, ImageOps, ImageTk
    HAS_PIL = True
except Exception:
    HAS_PIL = False

# ----------------------------------------------------------------- TEMA
FONT = "Arial"
BLUE = "#0060AE"
BLUE_DARK = "#004A87"
RED = "#E53935"
ORANGE = "#F59E0B"
BG = "#F3F4F6"
BORDER = "#E5E7EB"
TEXT = "#1F2937"
MUTED = "#6B7280"
GREEN = "#16A34A"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "gramedia_data.json")
IMG_DIR = os.path.join(BASE_DIR, "gambar")          # folder foto produk
IMG_EXTS = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp")
DEFAULT_ADMIN_PW = "admin123"                        # password awal admin (segera ganti!)

PALETTE = ["#0060AE", "#E53935", "#16A34A", "#7C3AED", "#EA580C", "#0891B2",
           "#BE185D", "#4D7C0F", "#B45309", "#1D4ED8", "#0F766E", "#9333EA"]


def rp(n):
    return "Rp" + f"{int(n):,}".replace(",", ".")


def color_for(text):
    return random.Random(text).choice(PALETTE)


def darken(hexcolor, f=0.85):
    h = hexcolor.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return "#%02x%02x%02x" % (int(r * f), int(g * f), int(b * f))


def short(text, n=52):
    return text if len(text) <= n else text[:n - 1] + "…"


def lighten(hexcolor, f=0.6):
    h = hexcolor.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return "#%02x%02x%02x" % (int(r + (255 - r) * f), int(g + (255 - g) * f), int(b + (255 - b) * f))


# ------------------------------------------------------------ GAMBAR PRODUK
def art_kind(p):
    """Tentukan jenis gambar bawaan dari produk."""
    n, pid, cat = p["name"].lower(), p["id"], p["cat"]
    if "mouse" in n:
        return "mouse"
    if cat in ("Buku", "International Book") or pid == "python-dasar":
        return "book"
    if any(k in n for k in ("kukiko", "sonny", "smiski")):
        return "plush"
    if "bag" in n.split() and ("paper" in n or "shopping" in n):
        return "shopbag"
    if cat == "Tas":
        return "backpack"
    if "origami" in n:
        return "origami"
    if "crayon" in n:
        return "crayon"
    if "pen" in n.split():
        return "pen"
    if "botol" in n:
        return "bottle"
    if "tali" in n:
        return "rope"
    return "box"


def draw_art(cv, kind, cx, cy, r, col, bg, label=""):
    """Gambar ilustrasi produk sederhana langsung di Canvas (tanpa file gambar)."""
    if bg == "white":
        bg = "#FFFFFF"
    dk = darken(col, 0.7)
    sh = darken(bg, 0.88)
    fs = max(7, int(r * 0.13))
    if kind == "book":
        w, h = r * 1.0, r * 1.4
        x0, y0, x1, y1 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
        cv.create_rectangle(x0 + 5, y0 + 6, x1 + 5, y1 + 6, fill=sh, outline="")
        cv.create_rectangle(x0, y0, x1, y1, fill=col, outline=dk, width=2)
        cv.create_rectangle(x0, y0, x0 + w * .12, y1, fill=dk, outline="")
        cv.create_rectangle(x0 + w * .2, y0 + h * .07, x1 - w * .07, y0 + h * .38, fill="white", outline="")
        if label:
            cv.create_text(cx + w * .06, y0 + h * .225, text=label, width=w * .66, fill=dk,
                           font=(FONT, fs, "bold"), justify="center")
        cv.create_oval(cx - w * .12, y0 + h * .46, cx + w * .38, y0 + h * .46 + w * .5,
                       fill=lighten(col, .5), outline="")
        cv.create_rectangle(x0 + w * .2, y1 - h * .17, x1 - w * .07, y1 - h * .13, fill="white", outline="")
        cv.create_rectangle(x0 + w * .2, y1 - h * .1, x1 - w * .3, y1 - h * .06, fill="white", outline="")
    elif kind == "backpack":
        w, h = r * 1.1, r * 1.35
        x0, y0 = cx - w / 2, cy - h / 2 + r * .1
        cv.create_oval(x0 + 5, y0 + 6, x0 + w + 5, y0 + w * .7 + 6, fill=sh, outline="")
        cv.create_rectangle(x0 + 5, y0 + w * .35 + 6, x0 + w + 5, y0 + h + 6, fill=sh, outline="")
        cv.create_arc(cx - w * .2, y0 - h * .16, cx + w * .2, y0 + h * .1, start=0, extent=180,
                      style="arc", outline=dk, width=4)
        cv.create_oval(x0, y0, x0 + w, y0 + w * .7, fill=col, outline="")
        cv.create_rectangle(x0, y0 + w * .35, x0 + w, y0 + h, fill=col, outline="")
        cv.create_rectangle(x0 + w * .15, y0 + h * .5, x0 + w * .85, y0 + h * .92, fill=dk, outline="")
        cv.create_rectangle(x0 + w * .22, y0 + h * .58, x0 + w * .78, y0 + h * .64, fill=lighten(col, .4), outline="")
        cv.create_line(x0 + w * .15, y0 + h * .3, x0 + w * .85, y0 + h * .3, fill=dk, width=3)
        cv.create_oval(cx - 5, y0 + h * .3 - 5, cx + 5, y0 + h * .3 + 5, fill=lighten(col, .6), outline="")
    elif kind == "plush":
        pc = lighten(col, .35)
        cv.create_oval(cx - r * .12, cy - r * 1.1, cx + r * .12, cy - r * .82, outline="#9CA3AF", width=3)
        cv.create_oval(cx - r * .62, cy - r * .95, cx - r * .15, cy - r * .45, fill=pc, outline="")
        cv.create_oval(cx + r * .15, cy - r * .95, cx + r * .62, cy - r * .45, fill=pc, outline="")
        cv.create_oval(cx - r * .45, cy + r * .05, cx + r * .45, cy + r * .95, fill=pc, outline="")
        cv.create_oval(cx - r * .62, cy - r * .8, cx + r * .62, cy + r * .2, fill=pc, outline="")
        cv.create_oval(cx - r * .3, cy - r * .42, cx - r * .18, cy - r * .28, fill="#1F2937", outline="")
        cv.create_oval(cx + r * .18, cy - r * .42, cx + r * .3, cy - r * .28, fill="#1F2937", outline="")
        cv.create_oval(cx - r * .08, cy - r * .25, cx + r * .08, cy - r * .12, fill="#7F1D1D", outline="")
        cv.create_oval(cx - r * .5, cy - r * .2, cx - r * .32, cy - r * .08, fill="#FBCFE8", outline="")
        cv.create_oval(cx + r * .32, cy - r * .2, cx + r * .5, cy - r * .08, fill="#FBCFE8", outline="")
    elif kind == "shopbag":
        w, h = r * 1.1, r * 1.2
        x0, y0 = cx - w / 2, cy - h / 2 + r * .2
        cv.create_polygon(x0 + 5, y0 + 6, x0 + w + 5, y0 + 6, x0 + w * .94 + 5, y0 + h + 6,
                          x0 + w * .06 + 5, y0 + h + 6, fill=sh, outline="")
        cv.create_arc(cx - w * .26, y0 - h * .32, cx + w * .26, y0 + h * .12, start=0, extent=180,
                      style="arc", outline=dk, width=4)
        cv.create_polygon(x0, y0, x0 + w, y0, x0 + w * .94, y0 + h, x0 + w * .06, y0 + h, fill=col, outline="")
        cv.create_text(cx, y0 + h * .48, text=label or "G", fill="white",
                       font=(FONT, max(8, int(r * .4)), "bold"))
    elif kind == "pen":
        cv.create_line(cx - r * .55, cy + r * .55, cx + r * .55, cy - r * .55, width=max(8, int(r * .2)),
                       fill=col, capstyle="round")
        cv.create_line(cx - r * .45, cy + r * .45, cx + r * .45, cy - r * .45, width=max(3, int(r * .06)),
                       fill=lighten(col, .5))
        cv.create_polygon(cx - r * .62, cy + r * .5, cx - r * .5, cy + r * .62, cx - r * .85, cy + r * .85,
                          fill="#374151", outline="")
        cv.create_line(cx + r * .3, cy - r * .3, cx + r * .62, cy - r * .62, width=4, fill="#9CA3AF")
    elif kind == "origami":
        for dx, dy, c in ((-.38, .18, "#F472B6"), (.34, .12, "#60A5FA"), (0, -.3, "#FBBF24")):
            x, y, sz = cx + dx * r, cy + dy * r, r * .58
            cv.create_polygon(x, y - sz, x + sz, y, x, y + sz, x - sz, y, fill=c, outline="white", width=2)
            cv.create_line(x - sz, y, x + sz, y, fill="white")
            cv.create_line(x, y - sz, x, y + sz, fill="white")
    elif kind == "crayon":
        cv.create_rectangle(cx - r * .75, cy + r * .1, cx + r * .75, cy + r * .75, fill=col, outline=dk, width=2)
        for i in range(6):
            x = cx - r * .6 + i * r * .22
            c = PALETTE[(i * 2) % len(PALETTE)]
            cv.create_rectangle(x, cy - r * .55, x + r * .17, cy + r * .1, fill=c, outline="")
            cv.create_polygon(x, cy - r * .55, x + r * .17, cy - r * .55, x + r * .085, cy - r * .8, fill=c, outline="")
        if r >= 30:
            cv.create_text(cx, cy + r * .42, text="CRAYON", fill="white", font=(FONT, fs, "bold"))
    elif kind == "bottle":
        cv.create_rectangle(cx - r * .3, cy - r * .6, cx + r * .3, cy + r * .9, fill=col, outline="")
        cv.create_rectangle(cx - r * .18, cy - r * .85, cx + r * .18, cy - r * .6, fill=dk, outline="")
        cv.create_rectangle(cx - r * .3, cy - r * .1, cx + r * .3, cy + r * .4, fill="white", outline="")
        if r >= 30:
            cv.create_text(cx, cy + r * .15, text="SPORT", fill=col, font=(FONT, fs, "bold"))
    elif kind == "rope":
        cv.create_line(cx - r * .6, cy - r * .4, cx - r * .95, cy + r * .3, cx - r * .4, cy + r * .9,
                       cx + r * .4, cy + r * .9, cx + r * .95, cy + r * .3, cx + r * .6, cy - r * .4,
                       smooth=True, width=4, fill=dk)
        for sx in (-1, 1):
            cv.create_rectangle(cx + sx * r * .6 - r * .1, cy - r * .85, cx + sx * r * .6 + r * .1, cy - r * .3,
                                fill=col, outline="")
    elif kind == "mouse":
        cv.create_oval(cx - r * .45, cy - r * .7, cx + r * .45, cy + r * .8, fill=col, outline=dk, width=2)
        cv.create_line(cx, cy - r * .7, cx, cy - r * .05, fill=dk, width=2)
        cv.create_line(cx - r * .45, cy - r * .05, cx + r * .45, cy - r * .05, fill=dk, width=2)
        cv.create_rectangle(cx - 4, cy - r * .5, cx + 4, cy - r * .25, fill="white", outline="")
    elif kind == "ebook":
        cv.create_rectangle(cx - r * .55, cy - r * .8, cx + r * .55, cy + r * .8, fill="#1F2937", outline="")
        cv.create_rectangle(cx - r * .45, cy - r * .68, cx + r * .45, cy + r * .6, fill="white", outline="")
        for i in range(5):
            xe = cx + r * .35 - (r * .3 if i == 4 else 0)
            cv.create_line(cx - r * .35, cy - r * .48 + i * r * .22, xe, cy - r * .48 + i * r * .22,
                           fill=col, width=3)
        cv.create_oval(cx - 4, cy + r * .66, cx + 4, cy + r * .74, fill="#9CA3AF", outline="")
    elif kind == "console":
        cv.create_rectangle(cx - r * .55, cy - r * .45, cx + r * .55, cy + r * .45, fill="#111827", outline="")
        cv.create_rectangle(cx - r * .47, cy - r * .37, cx + r * .47, cy + r * .37, fill="#93C5FD", outline="")
        cv.create_rectangle(cx - r * .95, cy - r * .5, cx - r * .58, cy + r * .5, fill="#38BDF8", outline="")
        cv.create_rectangle(cx + r * .58, cy - r * .5, cx + r * .95, cy + r * .5, fill="#F87171", outline="")
    else:  # box
        w = r * 1.1
        cv.create_rectangle(cx - w / 2, cy - w * .35, cx + w / 2, cy + w * .55, fill=col, outline=dk, width=2)
        cv.create_polygon(cx - w / 2, cy - w * .35, cx - w / 2 + w * .2, cy - w * .6, cx + w / 2 + w * .2,
                          cy - w * .6, cx + w / 2, cy - w * .35, fill=lighten(col, .3), outline=dk)
        cv.create_rectangle(cx - 6, cy - w * .35, cx + 6, cy + w * .55, fill=lighten(col, .6), outline="")


def product_canvas(app, parent, p, w, h):
    """Canvas gambar produk: foto asli jika ada, kalau tidak gambar bawaan."""
    base = color_for(p["name"])
    ph = app.photo_for(p, w, h)
    cv = tk.Canvas(parent, width=w, height=h, bg="white" if ph else lighten(base, .8), highlightthickness=0)
    if ph:
        cv.create_image(w // 2, h // 2, image=ph)
        cv._ph = ph
    else:
        kind = art_kind(p)
        label = short(p["name"].split(":")[-1].strip(), 28) if kind == "book" else ""
        draw_art(cv, kind, w / 2, h / 2 + h * .02, min(w, h) * 0.38, base, lighten(base, .8), label)
    return cv


# ------------------------------------------------------------ DATA PRODUK
def P(pid, name, brand, price, orig, sold, sold_n, rating, cat, sec, stock=40, desc=""):
    return dict(id=pid, name=name, brand=brand, price=price, orig=orig or price,
                sold=sold, sold_n=sold_n, rating=rating, cat=cat, sec=sec,
                stock=stock, desc=desc)


PRODUCTS = [
    # ---- Year End Sale (data dari beranda gramedia.com)
    P("kukiko-corn", "Kukiko Keychain Plush Corn Yx25815", "Gramedia", 24500, 49000, "7 terjual", 7, None, "Mainan & Hobi", "sale"),
    P("eversac-omega", "Eversac Backpack Junio Omega Navy Army Khaki", "Gramedia", 171600, 429000, "5 terjual", 5, None, "Tas", "sale"),
    P("kukiko-bear", "Kukiko Keychain Plush Flower Bear White Yx24237", "Gramedia", 29950, 59900, "5 terjual", 5, None, "Mainan & Hobi", "sale"),
    P("piknik-capetown", "Piknik Backpack Capetown Grey", "Gramedia", 189500, 379000, "8 terjual", 8, None, "Tas", "sale"),
    P("kukiko-fries", "Kukiko Keychain Plush Fries Yx23722", "Gramedia", 29950, 59900, "3 terjual", 3, None, "Mainan & Hobi", "sale"),
    P("eversac-x", "Eversac Backpack X Pakai Lagi", "Gramedia", 175600, 439000, "5 terjual", 5, None, "Tas", "sale"),
    P("eversac-sigma", "Eversac Backpack Junio Sigma Navy Army Khaki", "Gramedia", 171600, 429000, "1 terjual", 1, None, "Tas", "sale,brand"),
    P("eversac-nero", "Eversac Office Nero Backpack Primo", "Gramedia", 159600, 399000, "2 terjual", 2, None, "Tas", "sale"),
    P("kukiko-chicken", "Kukiko Keychain Plush Fried Chiken Yx23722", "Gramedia", 29950, 59900, "1 terjual", 1, None, "Mainan & Hobi", "sale"),
    P("kukiko-cat", "Kukiko Keychain Plush Furry Cat Light Green Yx25812", "Gramedia", 34500, 69000, "2 terjual", 2, None, "Mainan & Hobi", "sale"),
    # ---- Buku Terlaris
    P("tintin-sovyet", "Petualangan Tintin: Di Tanah Sovyet", "Herge", 81750, 109000, "400+ terjual", 400, 5.0, "Buku", "book", 60, "Petualangan pertama Tintin sang reporter muda, kali ini ke Uni Soviet."),
    P("tintin-firaun", "Petualangan Tintin: Cerutu Sang Firaun", "Herge", 74250, 99000, "100+ terjual", 100, 5.0, "Buku", "book", 60, "Tintin dan Snowy terlibat misteri di Mesir dan India."),
    P("tintin-congo", "Petualangan Tintin: Tintin Di Congo", "Herge", 74250, 99000, "200+ terjual", 200, 5.0, "Buku", "book", 60, "Tintin berpetualang ke Kongo."),
    P("tintin-rackham", "Petualangan Tintin: Harta Karun Rackham Merah", "Herge", 74250, 99000, "200+ terjual", 200, None, "Buku", "book", 60, "Pencarian harta karun bajak laut legendaris."),
    P("tintin-picaros", "Petualangan Tintin: Tintin & Picaros", "Herge", 74250, 99000, "500+ terjual", 500, 5.0, "Buku", "book", 60, "Petualangan Tintin di negeri San Theodoros."),
    P("tintin-pulau", "Petualangan Tintin: Pulau Hitam", "Herge", 74250, 99000, "100+ terjual", 100, None, "Buku", "book", 60, "Tintin memburu komplotan pemalsu uang."),
    P("tintin-emas", "Petualangan Tintin: Tintin Di Negeri Emas Hitam", "Herge", 74250, 99000, "200+ terjual", 200, 5.0, "Buku", "book", 60, "Misteri minyak di Timur Tengah."),
    P("tintin-amerika", "Petualangan Tintin: Tintin di Amerika", "Herge", 67130, 99000, "100+ terjual", 100, 5.0, "Buku", "book", 60, "Tintin melawan gangster Chicago."),
    P("tintin-kuping", "Petualangan Tintin: Si Kuping Belah", "Herge", 74250, 99000, "200+ terjual", 200, None, "Buku", "book", 60, "Pencarian berhala yang dicuri."),
    P("tintin-capit", "Petualangan Tintin: Kepiting Bercapit Emas", "Herge", 74250, 99000, "200+ terjual", 200, 5.0, "Buku", "book", 60, "Petualangan pertama Kapten Haddock."),
    # ---- Rekomendasi Brand Pilihan
    P("paperbag-m", "Gramedia paper bag 2 side M 2025", "Gramedia", 3000, None, "10rb+ terjual", 10000, 5.0, "Stationery", "brand", 500),
    P("shopping-bag", "Gramedia Shopping Bag", "Gramedia", 9900, None, "200+ terjual", 200, 5.0, "Tas", "brand", 200),
    P("origami-50", "Estudee Origami Paper 50 Sheets 16X16 Nongnoi Pikkumi", "Gramedia", 18800, None, "1 terjual", 1, None, "Stationery", "brand"),
    P("origami-40", "Estudee Origami Paper 40 Sheets 16X16 Neon & Pastel Nongnoi", "Gramedia", 21100, None, "0 terjual", 0, None, "Stationery", "brand"),
    P("origami-faber", "Origami Faber Castell Washi Paper 16x16", "Gramedia", 23000, None, "3 terjual", 3, None, "Stationery", "brand"),
    P("pen-kurikku", "Color Pen Estudee Kurikku Blue 02 Es-Cp619", "Gramedia", 6230, 8900, "70+ terjual", 70, None, "Stationery", "brand", 120),
    P("eversac-delta", "Eversac Backpack Junio Delta Black Grey Yellow", "Gramedia", 171600, 429000, "0 terjual", 0, None, "Tas", "brand"),
    P("eversac-shopbag", "Eversac Shopping Bag Nongnoi Pikkumi", "Gramedia", 9900, None, "80+ terjual", 80, None, "Tas", "brand", 100),
    P("crayon-faber", "Crayon Faber Hexagonal Oil P48 120090n Ndvd Unicorn", "Gramedia", 194000, None, "1 terjual", 1, None, "Stationery", "brand"),
    # ---- Data contoh tambahan agar semua kategori terisi
    P("sonny-cat", "Sonny Angel Cat Christmas Series (contoh)", "Sonny Angel", 175000, None, "20+ terjual", 20, None, "Mainan & Hobi", "extra"),
    P("smiski-hang", "Hanging Smiski (contoh)", "Smiski", 145000, None, "15+ terjual", 15, None, "Mainan & Hobi", "extra"),
    P("botol-sport", "Botol Minum Olahraga 750 ml (contoh)", "Gramedia", 45000, 60000, "30+ terjual", 30, None, "Olahraga", "extra"),
    P("jump-rope", "Tali Skipping Olahraga (contoh)", "Gramedia", 35000, None, "10+ terjual", 10, None, "Olahraga", "extra"),
    P("python-dasar", "Belajar Pemrograman Python untuk Pemula (contoh)", "Penulis Contoh", 89000, 110000, "50+ terjual", 50, 4.5, "Teknologi", "extra"),
    P("mouse-wl", "Mouse Wireless Compact (contoh)", "Gramedia", 79000, 99000, "25+ terjual", 25, None, "Teknologi", "extra"),
    P("little-prince", "The Little Prince (English Edition) (contoh)", "Antoine de Saint-Exupery", 95000, None, "60+ terjual", 60, 5.0, "International Book", "extra"),
    P("atomic-habits", "Atomic Habits (English Edition) (contoh)", "James Clear", 189000, 225000, "90+ terjual", 90, 5.0, "International Book", "extra"),
]
PBY = {p["id"]: p for p in PRODUCTS}


def disc_pct(p):
    return round((1 - p["price"] / p["orig"]) * 100) if p["orig"] > p["price"] else 0


NAV = [("Bags", "Tas"), ("New Arrival", "Buku"), ("Sport", "Olahraga"),
       ("English Books", "International Book"), ("Stationery", "Stationery"),
       ("Toys", "Mainan & Hobi"), ("IT", "Teknologi"),
       ("Gramedia Digital (E-book)", "https://ebooks.gramedia.com/")]

NAV_ART = {"Bags": "backpack", "New Arrival": "book", "Sport": "bottle", "English Books": "book",
           "Stationery": "pen", "Toys": "plush", "IT": "mouse", "Gramedia Digital (E-book)": "ebook"}

PROMOS = [
    ("Special Offer Sonny Angel Cat Christmas Series", "Koleksi natal terbatas", "#7C3AED", ["sonny-cat"]),
    ("Special Offer Hanging Smiski", "Smiski lucu untuk dipajang", "#16A34A", ["smiski-hang"]),
    ("12.12 Year End Sale 2026", "Diskon hingga 60% akhir tahun", "#EA580C", "sale"),
    ("Available Now Nintendo", "Pre-order Nintendo Switch 2", "#E53935", []),
    ("Year End Sale", "Ratusan produk diskon", "#0060AE", "sale"),
    ("Promo Bundling E-book", "Hemat dengan paket e-book", "#0891B2", []),
]

PROMO_ART = ["plush", "plush", "shopbag", "console", "backpack", "ebook"]

SHIPPING = {
    "JNE Reguler": (18000, "2-4 hari"), "J&T Express": (20000, "2-3 hari"),
    "SiCepat BEST": (15000, "1-2 hari"), "GrabExpress Instant": (35000, "Hari ini"),
}
PAYMENTS = ["BCA Virtual Account", "Mandiri Virtual Account", "BNI Virtual Account",
            "GoPay", "OVO", "ShopeePay"]
VOUCHERS = {
    "GRAMEDIA10": "Diskon 10% (maks Rp20.000), min. belanja Rp100.000",
    "ONGKIRGRATIS": "Potongan ongkir maks Rp20.000, min. belanja Rp150.000",
    "NEWUSER": "Potongan Rp15.000, min. belanja Rp50.000",
}
STATUS = ["Menunggu Pembayaran", "Diproses", "Dikirim", "Selesai"]

STORES = [
    ("Gramedia Online", "Jalan Palmerah Selatan no.14, Lt.1, Jakarta Pusat 10270", "Belanja 24 jam di gramedia.com"),
    ("Gramedia Matraman (contoh)", "Jl. Matraman Raya No. 46-48, Jakarta Timur", "Buka 09.00 - 21.00"),
    ("Gramedia Centre Point Medan (contoh)", "Centre Point Mall, Medan", "Buka 10.00 - 22.00"),
    ("Gramedia Merdeka Bandung (contoh)", "Jl. Merdeka No. 43, Bandung", "Buka 09.00 - 21.00"),
    ("Gramedia Expo Surabaya (contoh)", "Jl. Basuki Rahmat, Surabaya", "Buka 10.00 - 21.00"),
]


# ------------------------------------------------------------ UTILITAS UI
def btn(parent, text, cmd, bg=BLUE, fg="white", size=10, padx=16, pady=7):
    lb = tk.Label(parent, text=text, bg=bg, fg=fg, font=(FONT, size, "bold"),
                  padx=padx, pady=pady, cursor="hand2")
    hv = darken(bg) if bg != "white" else "#EEF2F7"
    lb.bind("<Button-1>", lambda e: cmd())
    lb.bind("<Enter>", lambda e: lb.config(bg=hv))
    lb.bind("<Leave>", lambda e: lb.config(bg=bg))
    return lb


def link(parent, text, cmd, fg=BLUE, bg="white", size=10, bold=False):
    f = (FONT, size, "bold") if bold else (FONT, size)
    lb = tk.Label(parent, text=text, fg=fg, bg=bg, font=f, cursor="hand2")
    lb.bind("<Button-1>", lambda e: cmd())
    lb.bind("<Enter>", lambda e: lb.config(font=f + ("underline",)))
    lb.bind("<Leave>", lambda e: lb.config(font=f))
    return lb


def bind_click(widget, fn):
    widget.bind("<Button-1>", lambda e: fn())
    try:
        widget.config(cursor="hand2")
    except tk.TclError:
        pass
    for c in widget.winfo_children():
        bind_click(c, fn)


def card_frame(parent, **kw):
    return tk.Frame(parent, bg="white", highlightbackground=BORDER, highlightthickness=1, **kw)


def center(win, parent, w, h):
    x = parent.winfo_rootx() + (parent.winfo_width() - w) // 2
    y = parent.winfo_rooty() + 60
    win.geometry(f"{w}x{h}+{max(x, 0)}+{max(y, 0)}")


# ------------------------------------------------------------ PENYIMPANAN
class Store:
    """Data pengguna & pesanan disimpan di gramedia_data.json."""

    def __init__(self):
        self.users = {}
        self.messages = []
        self.admin = {}             # salt + hash password admin
        self.photos = {}            # pid -> nama file foto di folder gambar/
        self.overrides = {}         # perubahan admin pada produk bawaan
        self.custom_products = []   # produk tambahan dari admin
        self.stock = {}             # pid -> stok terakhir
        if os.path.exists(DATA_FILE):
            try:
                with open(DATA_FILE, encoding="utf-8") as f:
                    d = json.load(f)
                self.users = d.get("users", {})
                self.messages = d.get("messages", [])
                self.admin = d.get("admin", {})
                self.photos = d.get("photos", {})
                self.overrides = d.get("overrides", {})
                self.custom_products = d.get("custom_products", [])
                self.stock = d.get("stock", {})
            except Exception:
                pass
        if not self.admin.get("hash"):
            self.set_admin_pw(DEFAULT_ADMIN_PW, default=True)
            self.save()

    def save(self):
        snap = dict(self.stock)
        snap.update({p["id"]: p["stock"] for p in PRODUCTS})
        data = {"users": self.users, "messages": self.messages, "admin": self.admin, "photos": self.photos,
                "overrides": self.overrides, "custom_products": self.custom_products, "stock": snap}
        try:
            with open(DATA_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except OSError:
            pass

    @staticmethod
    def _pbk(pw, salt):
        return hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), 120000).hex()

    def set_admin_pw(self, pw, default=False):
        salt = os.urandom(16).hex()
        self.admin = {"salt": salt, "hash": self._pbk(pw, salt), "default": default}

    def check_admin_pw(self, pw):
        a = self.admin
        return bool(a.get("hash")) and hmac.compare_digest(a["hash"], self._pbk(pw, a["salt"]))

    @staticmethod
    def hash(pw):
        return hashlib.sha256(pw.encode()).hexdigest()


# ------------------------------------------------------------ KARTU PRODUK
class Card(tk.Frame):
    W = 200

    def __init__(self, master, app, p):
        super().__init__(master, bg="white", highlightbackground=BORDER, highlightthickness=1)
        w = self.W
        cv = product_canvas(app, self, p, w, 180)
        cv.pack()
        d = disc_pct(p)
        if d:
            cv.create_rectangle(0, 0, 46, 24, fill=RED, outline="")
            cv.create_text(23, 12, text=f"{d}%", fill="white", font=(FONT, 10, "bold"))
        if p["stock"] <= 0:
            cv.create_rectangle(0, 70, w, 110, fill="#000000", stipple="gray50", outline="")
            cv.create_text(w // 2, 90, text="STOK HABIS", fill="white", font=(FONT, 12, "bold"))
        tk.Label(self, text=short(p["name"], 48), bg="white", fg=TEXT, font=(FONT, 10),
                 wraplength=w - 20, justify="left", anchor="nw", height=2).pack(fill="x", padx=10, pady=(8, 0))
        tk.Label(self, text=p["brand"], bg="white", fg=MUTED, font=(FONT, 9), anchor="w").pack(fill="x", padx=10)
        tk.Label(self, text=rp(p["price"]), bg="white", fg=TEXT, font=(FONT, 12, "bold"), anchor="w").pack(fill="x", padx=10, pady=(4, 0))
        row = tk.Frame(self, bg="white", height=20)
        row.pack(fill="x", padx=10)
        if d:
            strike = tkfont.Font(family=FONT, size=9, overstrike=True)
            tk.Label(row, text=rp(p["orig"]), bg="white", fg=MUTED, font=strike).pack(side="left")
            tk.Label(row, text=f" {d}%", bg="white", fg=RED, font=(FONT, 9, "bold")).pack(side="left")
        rt = f"★ {p['rating']}" if p["rating"] else "★ N/A"
        tk.Label(self, text=f"{rt}  |  {p['sold']}", bg="white", fg=MUTED,
                 font=(FONT, 9), anchor="w").pack(fill="x", padx=10, pady=(2, 10))
        bind_click(self, lambda: app.show_detail(p["id"]))


# ------------------------------------------------------------ APLIKASI
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Toko Buku Online Terbesar | Gramedia.com  (Clone - Python Tkinter)")
        self.geometry("1240x860")
        self.minsize(1100, 700)
        self.configure(bg=BG)
        self.store = Store()
        self.user = None            # email user yang login
        self.cart = {}              # pid -> qty
        self.selected = {}          # pid -> bool
        self.voucher = ""
        self._banner_job = None
        self._pending = None
        self.is_admin = False       # True saat login sebagai admin
        self._photos = {}           # cache foto produk
        os.makedirs(IMG_DIR, exist_ok=True)
        self.apply_saved()

        self.build_topbar()
        self.build_header()
        self.build_nav()
        self.build_scroll_area()
        self.build_footer()
        self.show_home()
        self.build_welcome()        # Menu Awal menutupi aplikasi sampai pengguna memilih

    # ---------------------------------------------------------- kerangka
    def build_topbar(self):
        bar = tk.Frame(self, bg="#F9FAFB", highlightbackground=BORDER, highlightthickness=1)
        bar.pack(fill="x")
        inner = tk.Frame(bar, bg="#F9FAFB")
        inner.pack(fill="x", padx=30, pady=3)
        link(inner, "Menu Awal", self.show_welcome, BLUE, "#F9FAFB", 9, True).pack(side="left", padx=(0, 16))
        link(inner, "Promo", self.show_promo, MUTED, "#F9FAFB", 9).pack(side="left", padx=(0, 16))
        link(inner, "Toko Kami", self.show_stores, MUTED, "#F9FAFB", 9).pack(side="left", padx=(0, 16))
        link(inner, "Hubungi Kami", self.show_contact, MUTED, "#F9FAFB", 9).pack(side="left")
        tk.Label(inner, text="Toko buku online terbesar, terlengkap dan terpercaya di Indonesia",
                 bg="#F9FAFB", fg=MUTED, font=(FONT, 9)).pack(side="right")

    def build_header(self):
        h = tk.Frame(self, bg="white", highlightbackground=BORDER, highlightthickness=1)
        h.pack(fill="x")
        inner = tk.Frame(h, bg="white")
        inner.pack(fill="x", padx=30, pady=10)
        logo = tk.Label(inner, text="Gramedia", bg="white", fg=BLUE, font=(FONT, 24, "bold"), cursor="hand2")
        logo.pack(side="left")
        logo.bind("<Button-1>", lambda e: self.show_home())
        tk.Label(inner, text=".com", bg="white", fg=ORANGE, font=(FONT, 12, "bold")).pack(side="left", anchor="s", pady=6)

        sb = tk.Frame(inner, bg="white", highlightbackground=BLUE, highlightthickness=2)
        sb.pack(side="left", fill="x", expand=True, padx=24)
        self.search_var = tk.StringVar()
        ent = tk.Entry(sb, textvariable=self.search_var, font=(FONT, 12), relief="flat", bd=6)
        ent.pack(side="left", fill="x", expand=True)
        ent.bind("<Return>", lambda e: self.do_search())
        btn(sb, "Cari", self.do_search, pady=5).pack(side="right")

        self.cart_btn = btn(inner, "Keranjang (0)", self.show_cart, bg="white", fg=BLUE, pady=6)
        self.cart_btn.config(highlightbackground=BLUE, highlightthickness=1)
        self.cart_btn.pack(side="left", padx=(0, 10))
        self.auth_box = tk.Frame(inner, bg="white")
        self.auth_box.pack(side="left")
        self.refresh_auth()

    def refresh_auth(self):
        for w in self.auth_box.winfo_children():
            w.destroy()
        if self.is_admin:
            self.cart_btn.pack_forget()
            mb = tk.Menubutton(self.auth_box, text="ADMIN ▾", bg=ORANGE, fg="white",
                               font=(FONT, 10, "bold"), padx=14, pady=7, relief="flat", cursor="hand2")
            m = tk.Menu(mb, tearoff=0)
            m.add_command(label="Panel Admin", command=lambda: self.show_admin(0))
            m.add_command(label="Ganti Password", command=lambda: self.show_admin(3))
            m.add_command(label="Lihat Tampilan Toko", command=self.show_home)
            m.add_separator()
            m.add_command(label="Keluar Admin (Menu Awal)", command=self.show_welcome)
            mb.config(menu=m)
            mb.pack()
            return
        self.cart_btn.pack_forget()
        self.cart_btn.pack(side="left", padx=(0, 10), before=self.auth_box)
        if self.user:
            name = self.store.users[self.user]["name"].split()[0]
            mb = tk.Menubutton(self.auth_box, text=f"Hai, {name} ▾", bg=BLUE, fg="white",
                               font=(FONT, 10, "bold"), padx=14, pady=7, relief="flat", cursor="hand2")
            m = tk.Menu(mb, tearoff=0)
            m.add_command(label="Pesanan Saya", command=self.show_orders)
            m.add_command(label="Profil & Alamat", command=self.show_profile)
            m.add_separator()
            m.add_command(label="Keluar", command=self.logout)
            mb.config(menu=m)
            mb.pack()
        else:
            btn(self.auth_box, "Masuk", lambda: self.login_dialog(0), bg="white", fg=BLUE, pady=6).pack(side="left", padx=(0, 6))
            btn(self.auth_box, "Daftar", lambda: self.login_dialog(1), pady=6).pack(side="left")

    def build_nav(self):
        nav = tk.Frame(self, bg=BLUE)
        nav.pack(fill="x")
        inner = tk.Frame(nav, bg=BLUE)
        inner.pack(padx=30, pady=0)
        for label, target in NAV:
            def go(t=target, l=label):
                if t.startswith("http"):
                    webbrowser.open(t)
                else:
                    self.show_listing(l if l != "New Arrival" else "New Arrival (Buku)",
                                      [p for p in PRODUCTS if p["cat"] == t])
            fr = tk.Frame(inner, bg=BLUE, cursor="hand2")
            ic = tk.Canvas(fr, width=30, height=30, bg=BLUE, highlightthickness=0, cursor="hand2")
            draw_art(ic, NAV_ART.get(label, "box"), 15, 15, 11, "#BFDBFE", BLUE, "")
            ic.pack(side="left", padx=(12, 0), pady=6)
            lb = tk.Label(fr, text=label, bg=BLUE, fg="white", font=(FONT, 10, "bold"),
                          padx=8, pady=9, cursor="hand2")
            lb.pack(side="left", padx=(0, 6))
            parts = (fr, ic, lb)

            def paint(color, parts=parts):
                for w_ in parts:
                    w_.config(bg=color)
            for w_ in parts:
                w_.bind("<Button-1>", lambda e, f=go: f())
                w_.bind("<Enter>", lambda e, pt=paint: pt(BLUE_DARK))
                w_.bind("<Leave>", lambda e, pt=paint: pt(BLUE))
            fr.pack(side="left")

    def build_scroll_area(self):
        wrap = tk.Frame(self, bg=BG)
        wrap.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(wrap, bg=BG, highlightthickness=0)
        sb = ttk.Scrollbar(wrap, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.inner = tk.Frame(self.canvas, bg=BG)
        self.win_id = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self.win_id, width=e.width))
        self.bind_all("<MouseWheel>", self._wheel)
        self.bind_all("<Button-4>", self._wheel)
        self.bind_all("<Button-5>", self._wheel)
        self.page = tk.Frame(self.inner, bg=BG)
        self.page.pack(pady=12)

    def _wheel(self, e):
        try:
            if e.widget.winfo_toplevel() is not self:
                return
        except (AttributeError, KeyError, tk.TclError):
            return
        if e.num == 4:
            d = -1
        elif e.num == 5:
            d = 1
        else:
            d = -1 if e.delta > 0 else 1
        self.canvas.yview_scroll(d * 3, "units")

    def build_footer(self):
        f = tk.Frame(self.inner, bg="#111827")
        f.pack(fill="x", pady=(20, 0))
        top = tk.Frame(f, bg="#111827")
        top.pack(padx=60, pady=24)
        left = tk.Frame(top, bg="#111827")
        left.pack(side="left", anchor="n", padx=(0, 50))
        tk.Label(left, text="Gramedia.com", bg="#111827", fg="white", font=(FONT, 18, "bold")).pack(anchor="w")
        tk.Label(left, text="Toko buku online terbesar,\nterlengkap dan terpercaya\ndi Indonesia", bg="#111827",
                 fg="#9CA3AF", font=(FONT, 10), justify="left").pack(anchor="w", pady=6)
        cols = [
            ("Produk Gramedia", ["Gramedia Affiliate", "Mitra Gramedia"]),
            ("Informasi Berbelanja", ["Berbelanja", "Pembayaran", "Pengiriman"]),
            ("Tentang Gramedia", ["Tentang Kami", "Toko Kami"]),
            ("Lainnya", ["Blog", "Syarat & Ketentuan", "Kebijakan Privasi", "Hubungi Kami", "Kerja Sama"]),
        ]
        for title, items in cols:
            c = tk.Frame(top, bg="#111827")
            c.pack(side="left", anchor="n", padx=20)
            tk.Label(c, text=title, bg="#111827", fg="white", font=(FONT, 10, "bold")).pack(anchor="w", pady=(0, 6))
            for it in items:
                link(c, it, lambda i=it: self.footer_click(i), "#9CA3AF", "#111827", 9).pack(anchor="w", pady=1)
        app = tk.Frame(top, bg="#111827")
        app.pack(side="left", anchor="n", padx=20)
        tk.Label(app, text="Aplikasi Seluler Kami", bg="#111827", fg="white", font=(FONT, 10, "bold")).pack(anchor="w")
        tk.Label(app, text="Download aplikasi Gramedia.com\nuntuk iOS dan Android", bg="#111827", fg="#9CA3AF",
                 font=(FONT, 9), justify="left").pack(anchor="w", pady=6)
        btn(app, "App Store", lambda: webbrowser.open("https://apps.apple.com/id/app/gramedia/id1422591223"),
            bg="#374151", size=9, pady=4).pack(anchor="w", pady=2)
        btn(app, "Google Play", lambda: webbrowser.open("https://play.google.com/store/apps/details?id=com.gramedia.retail"),
            bg="#374151", size=9, pady=4).pack(anchor="w", pady=2)
        bot = tk.Frame(f, bg="#0B1220")
        bot.pack(fill="x")
        tk.Label(bot, text="© 2026 PT Gramedia Asri Media  (tiruan untuk latihan - bukan situs resmi)",
                 bg="#0B1220", fg="#9CA3AF", font=(FONT, 9)).pack(side="left", padx=60, pady=10)
        link(bot, "Customer Service (WhatsApp)", lambda: webbrowser.open("https://wa.me/+628111450436"),
             "#9CA3AF", "#0B1220", 9).pack(side="right", padx=60)

    def footer_click(self, item):
        if item == "Toko Kami":
            self.show_stores()
        elif item == "Hubungi Kami":
            self.show_contact()
        elif item in ("Berbelanja", "Pembayaran", "Pengiriman"):
            self.show_policy(item)
        else:
            messagebox.showinfo("Gramedia", f"Halaman \"{item}\" hanya tersedia di situs asli gramedia.com.")

    # ---------------------------------------------------------- helper halaman
    def clear(self):
        if self._banner_job:
            self.after_cancel(self._banner_job)
            self._banner_job = None
        for w in self.page.winfo_children():
            w.destroy()
        tk.Frame(self.page, width=1140, height=1, bg=BG).pack()
        self.canvas.yview_moveto(0)
        self.update_cart_badge()

    def update_cart_badge(self):
        n = sum(self.cart.values())
        self.cart_btn.config(text=f"Keranjang ({n})")

    def crumb(self, *parts):
        f = tk.Frame(self.page, bg=BG)
        f.pack(fill="x", pady=(0, 8))
        link(f, "Beranda", self.show_home, MUTED, BG, 9).pack(side="left")
        for i, (txt, cmd) in enumerate(parts):
            tk.Label(f, text="  ›  ", bg=BG, fg=MUTED, font=(FONT, 9)).pack(side="left")
            if cmd and i < len(parts) - 1:
                link(f, txt, cmd, MUTED, BG, 9).pack(side="left")
            else:
                tk.Label(f, text=txt, bg=BG, fg=TEXT, font=(FONT, 9, "bold")).pack(side="left")

    def need_login(self, then):
        if self.user:
            return True
        self._pending = then
        self.login_dialog(0)
        return False

    # ---------------------------------------------------------- HOME
    def show_home(self):
        self.clear()
        self.build_banner()
        # tile kategori
        tiles = card_frame(self.page)
        tiles.pack(fill="x", pady=8)
        row = tk.Frame(tiles, bg="white")
        row.pack(pady=14)
        for label, target in NAV:
            t = tk.Frame(row, bg="white")
            t.pack(side="left", padx=14)
            base = color_for(label)
            c = tk.Canvas(t, width=64, height=64, bg="white", highlightthickness=0)
            c.create_oval(2, 2, 62, 62, fill=lighten(base, .8), outline="")
            draw_art(c, NAV_ART.get(label, "box"), 32, 33, 20, base, lighten(base, .8), "")
            c.pack()
            tk.Label(t, text=short(label, 14), bg="white", fg=TEXT, font=(FONT, 9)).pack(pady=(4, 0))

            def go(tg=target, lb=label):
                if tg.startswith("http"):
                    webbrowser.open(tg)
                else:
                    self.show_listing(lb, [p for p in PRODUCTS if p["cat"] == tg])
            bind_click(t, go)
        # dua banner kecil
        two = tk.Frame(self.page, bg=BG)
        two.pack(fill="x", pady=8)
        for txt, col, kind in (("Pantone - Available Now at Gramedia.com", "#7C3AED", "crayon"),
                               ("Promo Bundling E-book", "#0891B2", "ebook")):
            c = tk.Canvas(two, width=560, height=110, bg=col, highlightthickness=0, cursor="hand2")
            c.create_text(28, 55, text=txt, anchor="w", width=380, fill="white", font=(FONT, 15, "bold"))
            draw_art(c, kind, 485, 55, 40, lighten(col, .5), darken(col, .8), "")
            c.pack(side="left", padx=(0, 20))
            c.bind("<Button-1>", lambda e: self.show_promo())
        by = lambda key: [p for p in PRODUCTS if key in p["sec"].split(",")]
        self.product_row("Year End Sale", by("sale"), lambda: self.show_listing("Year End Sale", by("sale")))
        self.product_row("Buku Terlaris", by("book"), lambda: self.show_listing("Buku Terlaris", by("book")))
        self.product_row("Rekomendasi Brand Pilihan", by("brand"), lambda: self.show_listing("Rekomendasi Brand Pilihan", by("brand")))

    def build_banner(self):
        W, H = 1140, 250
        cv = tk.Canvas(self.page, width=W, height=H, highlightthickness=0, cursor="hand2")
        cv.pack(pady=(0, 6))
        state = {"i": 0}

        def draw():
            cv.delete("all")
            title, sub, col, _ = PROMOS[state["i"]]
            cv.create_rectangle(0, 0, W, H, fill=col, outline="")
            cv.create_oval(W - 380, -120, W + 60, 320, fill=darken(col, 0.8), outline="")
            cv.create_oval(W - 250, 60, W - 20, 290, fill=darken(col, 0.65), outline="")
            cv.create_text(60, 95, text=title, anchor="w", width=700, fill="white", font=(FONT, 26, "bold"))
            cv.create_text(60, 175, text=sub, anchor="w", fill="#E5E7EB", font=(FONT, 14))
            draw_art(cv, PROMO_ART[state["i"]], W - 150, H // 2 + 5, 85, lighten(col, .55), darken(col, .8), "")
            cv.create_rectangle(60, 200, 190, 232, fill="white", outline="")
            cv.create_text(125, 216, text="Lihat Promo", fill=col, font=(FONT, 10, "bold"))
            cv.create_text(24, H // 2, text="‹", fill="white", font=(FONT, 36, "bold"))
            cv.create_text(W - 24, H // 2, text="›", fill="white", font=(FONT, 36, "bold"))
            for k in range(len(PROMOS)):
                x = W // 2 - 10 * len(PROMOS) + k * 20
                cv.create_oval(x, H - 16, x + 8, H - 8, fill="white" if k == state["i"] else darken(col, 0.7), outline="")

        def move(d):
            state["i"] = (state["i"] + d) % len(PROMOS)
            draw()

        def auto():
            if not cv.winfo_exists():
                return
            move(1)
            self._banner_job = self.after(4000, auto)

        def click(e):
            if e.x < 60:
                move(-1)
            elif e.x > W - 60:
                move(1)
            else:
                self.open_promo(state["i"])
        cv.bind("<Button-1>", click)
        draw()
        self._banner_job = self.after(4000, auto)

    def product_row(self, title, items, see_all=None, per=5):
        box = card_frame(self.page)
        box.pack(fill="x", pady=8)
        head = tk.Frame(box, bg="white")
        head.pack(fill="x", padx=16, pady=(12, 6))
        tk.Label(head, text=title, bg="white", fg=TEXT, font=(FONT, 15, "bold")).pack(side="left")
        if see_all:
            link(head, "Lihat Semua", see_all, bold=True).pack(side="right")
        body = tk.Frame(box, bg="white")
        body.pack(fill="x", padx=6, pady=(0, 12))
        idx = [0]
        cards = tk.Frame(body, bg="white")

        def render():
            for w in cards.winfo_children():
                w.destroy()
            for p in items[idx[0]:idx[0] + per]:
                Card(cards, self, p).pack(side="left", padx=5)

        def step(d):
            n = idx[0] + d * per
            if 0 <= n < len(items):
                idx[0] = n
                render()
        left = tk.Label(body, text="‹", bg="white", fg=BLUE, font=(FONT, 28, "bold"), cursor="hand2")
        right = tk.Label(body, text="›", bg="white", fg=BLUE, font=(FONT, 28, "bold"), cursor="hand2")
        left.bind("<Button-1>", lambda e: step(-1))
        right.bind("<Button-1>", lambda e: step(1))
        left.pack(side="left", padx=4)
        cards.pack(side="left")
        right.pack(side="left", padx=4)
        render()

    # ---------------------------------------------------------- PROMO / TOKO / KONTAK / KEBIJAKAN
    def show_promo(self):
        self.clear()
        self.crumb(("Promo", None))
        tk.Label(self.page, text="Semua Promo", bg=BG, fg=TEXT, font=(FONT, 18, "bold")).pack(anchor="w", pady=6)
        grid = tk.Frame(self.page, bg=BG)
        grid.pack(fill="x")
        for i, (title, sub, col, _) in enumerate(PROMOS):
            c = tk.Canvas(grid, width=360, height=150, bg=col, highlightthickness=0, cursor="hand2")
            c.create_text(18, 60, text=title, anchor="w", fill="white", width=230, font=(FONT, 13, "bold"))
            c.create_text(18, 122, text=sub, anchor="w", fill="#E5E7EB", width=240, font=(FONT, 10))
            draw_art(c, PROMO_ART[i], 300, 75, 42, lighten(col, .55), darken(col, .8), "")
            c.grid(row=i // 3, column=i % 3, padx=8, pady=8)
            c.bind("<Button-1>", lambda e, k=i: self.open_promo(k))

    def open_promo(self, i):
        title, _, _, ref = PROMOS[i]
        if ref == "sale":
            items = [p for p in PRODUCTS if "sale" in p["sec"].split(",")]
        else:
            items = [PBY[x] for x in ref]
        if not items:
            messagebox.showinfo(title, "Produk promo ini belum tersedia pada versi contoh.")
            return
        self.show_listing(title, items)

    def show_stores(self):
        self.clear()
        self.crumb(("Toko Kami", None))
        tk.Label(self.page, text="Toko Kami", bg=BG, fg=TEXT, font=(FONT, 18, "bold")).pack(anchor="w", pady=6)
        for name, addr, info in STORES:
            c = card_frame(self.page)
            c.pack(fill="x", pady=5)
            tk.Label(c, text=name, bg="white", fg=BLUE, font=(FONT, 12, "bold")).pack(anchor="w", padx=16, pady=(10, 0))
            tk.Label(c, text=addr, bg="white", fg=TEXT, font=(FONT, 10)).pack(anchor="w", padx=16)
            tk.Label(c, text=info, bg="white", fg=MUTED, font=(FONT, 9)).pack(anchor="w", padx=16, pady=(0, 10))

    def show_contact(self):
        self.clear()
        self.crumb(("Hubungi Kami", None))
        c = card_frame(self.page)
        c.pack(fill="x", pady=6)
        tk.Label(c, text="Hubungi Kami", bg="white", fg=TEXT, font=(FONT, 18, "bold")).pack(anchor="w", padx=20, pady=(16, 4))
        tk.Label(c, text="PT Gramedia Asri Media\nJalan Palmerah Selatan no.14, Lantai 1, RT.3/RW.2\nJakarta Pusat 10270, DKI Jakarta\nWhatsApp: +62 811-1450-436",
                 bg="white", fg=MUTED, font=(FONT, 10), justify="left").pack(anchor="w", padx=20)
        vars_ = {}
        for lab in ("Nama", "Email", "Pesan"):
            tk.Label(c, text=lab, bg="white", fg=TEXT, font=(FONT, 10, "bold")).pack(anchor="w", padx=20, pady=(10, 2))
            if lab == "Pesan":
                t = tk.Text(c, height=5, width=70, font=(FONT, 10), relief="solid", bd=1)
                t.pack(anchor="w", padx=20)
                vars_[lab] = t
            else:
                e = tk.Entry(c, width=60, font=(FONT, 11), relief="solid", bd=1)
                e.pack(anchor="w", padx=20)
                vars_[lab] = e

        def send():
            n, em = vars_["Nama"].get().strip(), vars_["Email"].get().strip()
            msg = vars_["Pesan"].get("1.0", "end").strip()
            if not (n and em and msg):
                return messagebox.showwarning("Hubungi Kami", "Semua kolom wajib diisi.")
            if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", em):
                return messagebox.showwarning("Hubungi Kami", "Format email tidak valid.")
            self.store.messages.append({"nama": n, "email": em, "pesan": msg,
                                        "waktu": datetime.datetime.now().isoformat(timespec="seconds")})
            self.store.save()
            messagebox.showinfo("Hubungi Kami", "Pesan terkirim. Tim kami akan menghubungi Anda.")
            self.show_home()
        btn(c, "Kirim Pesan", send).pack(anchor="w", padx=20, pady=16)

    def show_policy(self, topic):
        self.clear()
        self.crumb(("Informasi Berbelanja", None), (topic, None))
        txt = {
            "Berbelanja": "1. Cari produk atau pilih kategori.\n2. Masukkan produk ke keranjang.\n3. Checkout, isi alamat, pilih kurir dan pembayaran.\n4. Selesaikan pembayaran dalam 24 jam.\n5. Pesanan diproses dan dikirim.",
            "Pembayaran": "Metode pembayaran (contoh): " + ", ".join(PAYMENTS) + ".\nPembayaran harus diselesaikan dalam 24 jam setelah pesanan dibuat.",
            "Pengiriman": "Kurir (contoh):\n" + "\n".join(f"- {k}: {rp(v[0])} ({v[1]})" for k, v in SHIPPING.items()),
        }[topic]
        c = card_frame(self.page)
        c.pack(fill="x")
        tk.Label(c, text=topic, bg="white", font=(FONT, 16, "bold")).pack(anchor="w", padx=20, pady=(16, 6))
        tk.Label(c, text=txt, bg="white", fg=TEXT, font=(FONT, 11), justify="left").pack(anchor="w", padx=20, pady=(0, 20))

    # ---------------------------------------------------------- PENCARIAN & LISTING
    def do_search(self):
        q = self.search_var.get().strip().lower()
        if not q:
            return
        words = q.split()
        res = [p for p in PRODUCTS if all(w in (p["name"] + " " + p["brand"] + " " + p["cat"]).lower() for w in words)]
        self.show_listing(f"Hasil pencarian \"{q}\"", res)

    def show_listing(self, title, items):
        self.clear()
        self.crumb((title, None))
        tk.Label(self.page, text=title, bg=BG, fg=TEXT, font=(FONT, 18, "bold")).pack(anchor="w")
        count_lbl = tk.Label(self.page, text="", bg=BG, fg=MUTED, font=(FONT, 10))
        count_lbl.pack(anchor="w", pady=(0, 8))
        main = tk.Frame(self.page, bg=BG)
        main.pack(fill="x")
        side = card_frame(main)
        side.pack(side="left", anchor="n", padx=(0, 14))
        tk.Label(side, text="Filter", bg="white", font=(FONT, 12, "bold")).pack(anchor="w", padx=14, pady=(12, 6))
        tk.Label(side, text="Urutkan", bg="white", fg=MUTED, font=(FONT, 9)).pack(anchor="w", padx=14)
        sort_var = tk.StringVar(value="Paling Relevan")
        ttk.Combobox(side, textvariable=sort_var, state="readonly", width=20,
                     values=["Paling Relevan", "Terlaris", "Harga Terendah", "Harga Tertinggi", "Diskon Terbesar"]).pack(padx=14, pady=(2, 10))
        tk.Label(side, text="Harga (Rp)", bg="white", fg=MUTED, font=(FONT, 9)).pack(anchor="w", padx=14)
        pmin, pmax = tk.StringVar(), tk.StringVar()
        tk.Entry(side, textvariable=pmin, width=22, relief="solid", bd=1).pack(padx=14, pady=2)
        tk.Entry(side, textvariable=pmax, width=22, relief="solid", bd=1).pack(padx=14, pady=2)
        only_disc = tk.BooleanVar()
        only_stock = tk.BooleanVar(value=True)
        tk.Checkbutton(side, text="Hanya diskon", variable=only_disc, bg="white").pack(anchor="w", padx=10, pady=(8, 0))
        tk.Checkbutton(side, text="Hanya tersedia", variable=only_stock, bg="white").pack(anchor="w", padx=10)
        grid_box = tk.Frame(main, bg=BG)
        grid_box.pack(side="left", fill="x", anchor="n")
        pager = tk.Frame(self.page, bg=BG)
        pager.pack(pady=12)
        st = {"page": 0}
        PER = 12

        def render(reset=True):
            if reset:
                st["page"] = 0
            try:
                lo = int(pmin.get().replace(".", "")) if pmin.get().strip() else 0
                hi = int(pmax.get().replace(".", "")) if pmax.get().strip() else 10 ** 12
            except ValueError:
                lo, hi = 0, 10 ** 12
            res = [p for p in items if lo <= p["price"] <= hi
                   and (not only_disc.get() or disc_pct(p) > 0)
                   and (not only_stock.get() or p["stock"] > 0)]
            s = sort_var.get()
            if s == "Terlaris":
                res.sort(key=lambda p: -p["sold_n"])
            elif s == "Harga Terendah":
                res.sort(key=lambda p: p["price"])
            elif s == "Harga Tertinggi":
                res.sort(key=lambda p: -p["price"])
            elif s == "Diskon Terbesar":
                res.sort(key=lambda p: -disc_pct(p))
            count_lbl.config(text=f"Menampilkan {len(res)} produk")
            for w in grid_box.winfo_children():
                w.destroy()
            for w in pager.winfo_children():
                w.destroy()
            if not res:
                tk.Label(grid_box, text="Produk tidak ditemukan.\nCoba kata kunci atau filter lain.",
                         bg=BG, fg=MUTED, font=(FONT, 12), pady=60, padx=200).pack()
                return
            start = st["page"] * PER
            for i, p in enumerate(res[start:start + PER]):
                Card(grid_box, self, p).grid(row=i // 4, column=i % 4, padx=6, pady=6)
            pages = (len(res) + PER - 1) // PER
            for k in range(pages):
                b = btn(pager, str(k + 1), lambda k=k: (st.update(page=k), render(False)),
                        bg=BLUE if k == st["page"] else "white",
                        fg="white" if k == st["page"] else BLUE, padx=10, pady=4)
                b.pack(side="left", padx=3)
        btn(side, "Terapkan", render).pack(padx=14, pady=14, fill="x")
        sort_var.trace_add("write", lambda *a: render())
        render()

    # ---------------------------------------------------------- DETAIL PRODUK
    def show_detail(self, pid):
        p = PBY[pid]
        self.clear()
        self.crumb((p["cat"], lambda: self.show_listing(p["cat"], [x for x in PRODUCTS if x["cat"] == p["cat"]])),
                   (short(p["name"], 50), None))
        box = card_frame(self.page)
        box.pack(fill="x")
        left = tk.Frame(box, bg="white")
        left.pack(side="left", padx=20, pady=20, anchor="n")
        cv = product_canvas(self, left, p, 340, 420)
        cv.pack()
        d = disc_pct(p)
        if d:
            cv.create_rectangle(0, 0, 70, 32, fill=RED, outline="")
            cv.create_text(35, 16, text=f"{d}%", fill="white", font=(FONT, 13, "bold"))
        right = tk.Frame(box, bg="white")
        right.pack(side="left", fill="both", expand=True, padx=(0, 24), pady=20, anchor="n")
        tk.Label(right, text=p["name"], bg="white", fg=TEXT, font=(FONT, 18, "bold"), wraplength=640, justify="left").pack(anchor="w")
        tk.Label(right, text=f"Oleh: {p['brand']}", bg="white", fg=BLUE, font=(FONT, 11)).pack(anchor="w", pady=(4, 0))
        rt = f"★ {p['rating']}" if p["rating"] else "★ Belum ada ulasan"
        tk.Label(right, text=f"{rt}   |   {p['sold']}", bg="white", fg=MUTED, font=(FONT, 10)).pack(anchor="w", pady=4)
        pr = tk.Frame(right, bg="#F9FAFB")
        pr.pack(fill="x", pady=8)
        tk.Label(pr, text=rp(p["price"]), bg="#F9FAFB", fg=TEXT, font=(FONT, 24, "bold")).pack(side="left", padx=14, pady=10)
        if d:
            strike = tkfont.Font(family=FONT, size=12, overstrike=True)
            tk.Label(pr, text=rp(p["orig"]), bg="#F9FAFB", fg=MUTED, font=strike).pack(side="left")
            tk.Label(pr, text=f"  Hemat {d}%", bg="#F9FAFB", fg=RED, font=(FONT, 11, "bold")).pack(side="left")
        info = tk.Frame(right, bg="white")
        info.pack(anchor="w", pady=6)
        for k, v in (("Kategori", p["cat"]), ("Kondisi", "Baru"), ("SKU", p["id"].upper()), ("Stok", str(p["stock"]))):
            r = tk.Frame(info, bg="white")
            r.pack(anchor="w")
            tk.Label(r, text=k, width=10, anchor="w", bg="white", fg=MUTED, font=(FONT, 10)).pack(side="left")
            tk.Label(r, text=v, bg="white", fg=TEXT, font=(FONT, 10)).pack(side="left")
        qrow = tk.Frame(right, bg="white")
        qrow.pack(anchor="w", pady=12)
        tk.Label(qrow, text="Jumlah", bg="white", fg=MUTED, font=(FONT, 10), width=10, anchor="w").pack(side="left")
        qty = tk.IntVar(value=1)
        tk.Spinbox(qrow, from_=1, to=max(p["stock"], 1), textvariable=qty, width=5, font=(FONT, 11)).pack(side="left")

        def get_qty():
            try:
                q = int(qty.get())
            except (ValueError, tk.TclError):
                q = 1
            return max(1, q)

        def add(go=False):
            if p["stock"] <= 0:
                return messagebox.showwarning("Stok habis", "Maaf, produk ini sedang habis.")
            q = get_qty()
            if self.cart.get(pid, 0) + q > p["stock"]:
                return messagebox.showwarning("Stok terbatas", f"Stok tersedia hanya {p['stock']}.")
            self.cart[pid] = self.cart.get(pid, 0) + q
            self.selected[pid] = True
            self.update_cart_badge()
            if go:
                self.show_cart()
            else:
                messagebox.showinfo("Keranjang", f"{short(p['name'], 40)} ditambahkan ke keranjang.")
        brow = tk.Frame(right, bg="white")
        brow.pack(anchor="w", pady=6)
        b1 = btn(brow, "+ Keranjang", add, bg="white", fg=BLUE, pady=10)
        b1.config(highlightbackground=BLUE, highlightthickness=1)
        b1.pack(side="left", padx=(0, 10))
        btn(brow, "Beli Sekarang", lambda: add(True), pady=10).pack(side="left")
        tk.Label(right, text="Deskripsi", bg="white", fg=TEXT, font=(FONT, 12, "bold")).pack(anchor="w", pady=(16, 2))
        tk.Label(right, text=p["desc"] or "Produk original dari Gramedia.com. (Deskripsi contoh)", bg="white", fg=MUTED,
                 font=(FONT, 10), wraplength=640, justify="left").pack(anchor="w")
        rel = [x for x in PRODUCTS if x["cat"] == p["cat"] and x["id"] != pid]
        if rel:
            self.product_row("Produk Terkait", rel)

    # ---------------------------------------------------------- KERANJANG
    def show_cart(self):
        self.clear()
        self.crumb(("Keranjang", None))
        tk.Label(self.page, text="Keranjang Belanja", bg=BG, fg=TEXT, font=(FONT, 18, "bold")).pack(anchor="w", pady=(0, 8))
        if not self.cart:
            c = card_frame(self.page)
            c.pack(fill="x")
            tk.Label(c, text="Keranjang Anda masih kosong", bg="white", fg=TEXT, font=(FONT, 14, "bold")).pack(pady=(40, 4))
            tk.Label(c, text="Yuk, mulai belanja buku dan produk favorit Anda!", bg="white", fg=MUTED).pack()
            btn(c, "Mulai Belanja", self.show_home).pack(pady=24)
            return
        main = tk.Frame(self.page, bg=BG)
        main.pack(fill="x")
        left = tk.Frame(main, bg=BG)
        left.pack(side="left", anchor="n", fill="x", expand=True)
        right = card_frame(main)
        right.pack(side="left", anchor="n", padx=(14, 0))
        sum_box = tk.Frame(right, bg="white")
        sum_box.pack(padx=18, pady=14)
        chk_vars = {}

        def refresh_summary():
            for w in sum_box.winfo_children():
                w.destroy()
            sel = [pid for pid in self.cart if self.selected.get(pid)]
            sub = sum(PBY[i]["price"] * self.cart[i] for i in sel)
            disc, _, msg = self.calc_voucher(sub, 0)
            tk.Label(sum_box, text="Ringkasan Belanja", bg="white", font=(FONT, 13, "bold")).pack(anchor="w")
            r = tk.Frame(sum_box, bg="white")
            r.pack(fill="x", pady=4)
            tk.Label(r, text=f"Subtotal ({sum(self.cart[i] for i in sel)} barang)", bg="white", fg=MUTED, width=24, anchor="w").pack(side="left")
            tk.Label(r, text=rp(sub), bg="white", font=(FONT, 10, "bold")).pack(side="right")
            vr = tk.Frame(sum_box, bg="white")
            vr.pack(fill="x", pady=(8, 0))
            ve = tk.StringVar(value=self.voucher)
            tk.Entry(vr, textvariable=ve, width=16, relief="solid", bd=1).pack(side="left")

            def apply():
                code = ve.get().strip().upper()
                if code and code not in VOUCHERS:
                    return messagebox.showwarning("Voucher", "Kode voucher tidak valid.")
                self.voucher = code
                refresh_summary()
            btn(vr, "Pakai", apply, size=9, padx=10, pady=3).pack(side="left", padx=4)
            tk.Label(sum_box, text="Contoh: GRAMEDIA10 / ONGKIRGRATIS / NEWUSER", bg="white", fg=MUTED, font=(FONT, 8)).pack(anchor="w")
            if self.voucher:
                tk.Label(sum_box, text=msg, bg="white", fg=GREEN if disc else RED, font=(FONT, 9), wraplength=260, justify="left").pack(anchor="w", pady=2)
            if disc:
                r2 = tk.Frame(sum_box, bg="white")
                r2.pack(fill="x")
                tk.Label(r2, text="Diskon voucher", bg="white", fg=GREEN, width=24, anchor="w").pack(side="left")
                tk.Label(r2, text="-" + rp(disc), bg="white", fg=GREEN, font=(FONT, 10, "bold")).pack(side="right")
            tk.Frame(sum_box, bg=BORDER, height=1).pack(fill="x", pady=8)
            r3 = tk.Frame(sum_box, bg="white")
            r3.pack(fill="x")
            tk.Label(r3, text="Total", bg="white", font=(FONT, 11, "bold"), width=18, anchor="w").pack(side="left")
            tk.Label(r3, text=rp(sub - disc), bg="white", fg=BLUE, font=(FONT, 14, "bold")).pack(side="right")
            b = btn(sum_box, f"Beli ({len(sel)})", self.go_checkout, pady=10)
            b.pack(fill="x", pady=(12, 0))

        def build_items():
            for w in left.winfo_children():
                w.destroy()
            for pid in list(self.cart):
                p = PBY[pid]
                row = card_frame(left)
                row.pack(fill="x", pady=4)
                var = tk.BooleanVar(value=self.selected.get(pid, True))
                chk_vars[pid] = var

                def toggle(i=pid, v=var):
                    self.selected[i] = v.get()
                    refresh_summary()
                tk.Checkbutton(row, variable=var, bg="white", command=toggle).pack(side="left", padx=8)
                c = product_canvas(self, row, p, 70, 90)
                c.pack(side="left", pady=8)
                info = tk.Frame(row, bg="white")
                info.pack(side="left", padx=12, fill="x", expand=True)
                lb = tk.Label(info, text=short(p["name"], 70), bg="white", fg=TEXT, font=(FONT, 11, "bold"), anchor="w", cursor="hand2")
                lb.pack(anchor="w")
                lb.bind("<Button-1>", lambda e, i=pid: self.show_detail(i))
                tk.Label(info, text=p["brand"], bg="white", fg=MUTED, font=(FONT, 9)).pack(anchor="w")
                tk.Label(info, text=rp(p["price"]), bg="white", fg=TEXT, font=(FONT, 12, "bold")).pack(anchor="w")
                ctl = tk.Frame(row, bg="white")
                ctl.pack(side="right", padx=14)
                tk.Label(ctl, text=rp(p["price"] * self.cart[pid]), bg="white", font=(FONT, 11, "bold")).pack(anchor="e")
                q = tk.Frame(ctl, bg="white")
                q.pack(pady=6)

                def chg(i, d):
                    n = self.cart[i] + d
                    if n < 1:
                        return
                    if n > PBY[i]["stock"]:
                        return messagebox.showwarning("Stok", f"Stok tersedia hanya {PBY[i]['stock']}.")
                    self.cart[i] = n
                    self.update_cart_badge()
                    build_items()
                    refresh_summary()

                def rem(i):
                    self.cart.pop(i, None)
                    self.selected.pop(i, None)
                    self.update_cart_badge()
                    if not self.cart:
                        self.show_cart()
                    else:
                        build_items()
                        refresh_summary()
                btn(q, "–", lambda i=pid: chg(i, -1), bg="white", fg=BLUE, padx=8, pady=1).pack(side="left")
                tk.Label(q, text=str(self.cart[pid]), bg="white", width=3, font=(FONT, 11)).pack(side="left")
                btn(q, "+", lambda i=pid: chg(i, 1), bg="white", fg=BLUE, padx=8, pady=1).pack(side="left")
                link(ctl, "Hapus", lambda i=pid: rem(i), RED, "white", 9).pack(anchor="e")
        build_items()
        refresh_summary()

    def calc_voucher(self, sub, ship):
        """return (diskon_barang, diskon_ongkir, pesan)"""
        code = self.voucher
        if not code:
            return 0, 0, ""
        if code == "GRAMEDIA10":
            if sub >= 100000:
                return min(int(sub * 0.10), 20000), 0, "Voucher GRAMEDIA10 diterapkan."
            return 0, 0, "Min. belanja Rp100.000 untuk GRAMEDIA10."
        if code == "ONGKIRGRATIS":
            if sub >= 150000:
                return 0, min(ship, 20000), "Voucher ONGKIRGRATIS diterapkan (berlaku di checkout)."
            return 0, 0, "Min. belanja Rp150.000 untuk ONGKIRGRATIS."
        if code == "NEWUSER":
            if sub >= 50000:
                return 15000, 0, "Voucher NEWUSER diterapkan."
            return 0, 0, "Min. belanja Rp50.000 untuk NEWUSER."
        return 0, 0, "Voucher tidak valid."

    # ---------------------------------------------------------- LOGIN / DAFTAR
    def login_dialog(self, tab=0):
        dlg = tk.Toplevel(self)
        dlg.title("Masuk / Daftar - Gramedia.com")
        dlg.configure(bg="white")
        dlg.resizable(False, False)
        center(dlg, self, 440, 520)
        dlg.transient(self)
        dlg.grab_set()
        tk.Label(dlg, text="Gramedia", bg="white", fg=BLUE, font=(FONT, 22, "bold")).pack(pady=(16, 4))
        nb = ttk.Notebook(dlg)
        nb.pack(fill="both", expand=True, padx=20, pady=10)
        f1, f2 = tk.Frame(nb, bg="white"), tk.Frame(nb, bg="white")
        nb.add(f1, text="  Masuk  ")
        nb.add(f2, text="  Daftar  ")
        nb.select(tab)

        def field(parent, label, show=None):
            tk.Label(parent, text=label, bg="white", fg=TEXT, font=(FONT, 10, "bold")).pack(anchor="w", pady=(10, 2), padx=10)
            e = tk.Entry(parent, font=(FONT, 11), relief="solid", bd=1, show=show or "")
            e.pack(fill="x", padx=10)
            return e
        le, lp = field(f1, "Email"), field(f1, "Kata Sandi", "*")

        def do_login():
            em, pw = le.get().strip().lower(), lp.get()
            u = self.store.users.get(em)
            if not u or u["pw"] != Store.hash(pw):
                return messagebox.showerror("Masuk", "Email atau kata sandi salah.", parent=dlg)
            self.user = em
            self.refresh_auth()
            dlg.destroy()
            self.after_login()
        btn(f1, "Masuk", do_login, pady=9).pack(fill="x", padx=10, pady=20)
        tk.Label(f1, text="Belum punya akun? Pilih tab Daftar.", bg="white", fg=MUTED, font=(FONT, 9)).pack()
        rn, rm, rh, rp1 = field(f2, "Nama Lengkap"), field(f2, "Email"), field(f2, "No. HP"), field(f2, "Kata Sandi (min. 6 karakter)", "*")

        def do_reg():
            n, em, hp, pw = rn.get().strip(), rm.get().strip().lower(), rh.get().strip(), rp1.get()
            if not (n and em and hp and pw):
                return messagebox.showwarning("Daftar", "Semua kolom wajib diisi.", parent=dlg)
            if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", em):
                return messagebox.showwarning("Daftar", "Format email tidak valid.", parent=dlg)
            if not re.match(r"^(\+62|62|0)8\d{7,12}$", hp):
                return messagebox.showwarning("Daftar", "No. HP tidak valid (contoh 081234567890).", parent=dlg)
            if len(pw) < 6:
                return messagebox.showwarning("Daftar", "Kata sandi minimal 6 karakter.", parent=dlg)
            if em in self.store.users:
                return messagebox.showwarning("Daftar", "Email sudah terdaftar.", parent=dlg)
            self.store.users[em] = {"name": n, "phone": hp, "pw": Store.hash(pw), "address": {}, "orders": []}
            self.store.save()
            self.user = em
            self.refresh_auth()
            dlg.destroy()
            messagebox.showinfo("Daftar", f"Selamat datang, {n}! Akun berhasil dibuat.")
            self.after_login()
        btn(f2, "Daftar", do_reg, pady=9).pack(fill="x", padx=10, pady=16)

    def after_login(self):
        fn, self._pending = self._pending, None
        if fn:
            fn()

    def logout(self):
        self.user = None
        self.refresh_auth()
        self.show_home()

    # ---------------------------------------------------------- PROFIL
    def show_profile(self):
        if not self.need_login(self.show_profile):
            return
        u = self.store.users[self.user]
        self.clear()
        self.crumb(("Profil & Alamat", None))
        c = card_frame(self.page)
        c.pack(fill="x")
        tk.Label(c, text="Profil & Alamat Pengiriman", bg="white", font=(FONT, 16, "bold")).pack(anchor="w", padx=20, pady=(16, 4))
        tk.Label(c, text=f"{u['name']}  |  {self.user}  |  {u['phone']}", bg="white", fg=MUTED).pack(anchor="w", padx=20)
        ents = self.address_form(c, u.get("address", {}), u)

        def save():
            a = self.read_address(ents)
            if a:
                u["address"] = a
                self.store.save()
                messagebox.showinfo("Profil", "Alamat tersimpan.")
        btn(c, "Simpan Alamat", save).pack(anchor="w", padx=20, pady=16)

    def address_form(self, parent, addr, u):
        ents = {}
        defaults = {"Nama Penerima": addr.get("nama", u["name"]), "No. HP": addr.get("hp", u["phone"]),
                    "Alamat Lengkap": addr.get("alamat", ""), "Kota/Kabupaten": addr.get("kota", ""),
                    "Kode Pos": addr.get("pos", "")}
        for lab, val in defaults.items():
            r = tk.Frame(parent, bg="white")
            r.pack(fill="x", padx=20, pady=3)
            tk.Label(r, text=lab, width=16, anchor="w", bg="white", fg=MUTED, font=(FONT, 10)).pack(side="left")
            e = tk.Entry(r, width=50, font=(FONT, 11), relief="solid", bd=1)
            e.insert(0, val)
            e.pack(side="left")
            ents[lab] = e
        return ents

    def read_address(self, ents):
        v = {k: e.get().strip() for k, e in ents.items()}
        if not all(v.values()):
            messagebox.showwarning("Alamat", "Semua kolom alamat wajib diisi.")
            return None
        if not v["Kode Pos"].isdigit() or len(v["Kode Pos"]) != 5:
            messagebox.showwarning("Alamat", "Kode pos harus 5 digit angka.")
            return None
        return {"nama": v["Nama Penerima"], "hp": v["No. HP"], "alamat": v["Alamat Lengkap"],
                "kota": v["Kota/Kabupaten"], "pos": v["Kode Pos"]}

    # ---------------------------------------------------------- CHECKOUT
    def go_checkout(self):
        sel = [i for i in self.cart if self.selected.get(i)]
        if not sel:
            return messagebox.showwarning("Keranjang", "Pilih minimal satu produk untuk dibeli.")
        if self.need_login(self.go_checkout):
            self.show_checkout()

    def show_checkout(self):
        sel = [i for i in self.cart if self.selected.get(i)]
        if not sel:
            return self.show_cart()
        u = self.store.users[self.user]
        self.clear()
        self.crumb(("Keranjang", self.show_cart), ("Checkout", None))
        tk.Label(self.page, text="Checkout", bg=BG, fg=TEXT, font=(FONT, 18, "bold")).pack(anchor="w", pady=(0, 8))
        main = tk.Frame(self.page, bg=BG)
        main.pack(fill="x")
        left = tk.Frame(main, bg=BG)
        left.pack(side="left", anchor="n", fill="x", expand=True)
        right = card_frame(main)
        right.pack(side="left", anchor="n", padx=(14, 0))

        a = card_frame(left)
        a.pack(fill="x", pady=4)
        tk.Label(a, text="1. Alamat Pengiriman", bg="white", font=(FONT, 12, "bold")).pack(anchor="w", padx=20, pady=(12, 4))
        ents = self.address_form(a, u.get("address", {}), u)
        tk.Frame(a, height=10, bg="white").pack()

        s = card_frame(left)
        s.pack(fill="x", pady=4)
        tk.Label(s, text="2. Metode Pengiriman", bg="white", font=(FONT, 12, "bold")).pack(anchor="w", padx=20, pady=(12, 4))
        ship_var = tk.StringVar(value="JNE Reguler")
        for k, (cost, eta) in SHIPPING.items():
            tk.Radiobutton(s, text=f"{k}  -  {rp(cost)}  (estimasi {eta})", variable=ship_var, value=k,
                           bg="white", font=(FONT, 10), anchor="w").pack(fill="x", padx=20)
        tk.Frame(s, height=8, bg="white").pack()

        pm = card_frame(left)
        pm.pack(fill="x", pady=4)
        tk.Label(pm, text="3. Metode Pembayaran", bg="white", font=(FONT, 12, "bold")).pack(anchor="w", padx=20, pady=(12, 4))
        pay_var = tk.StringVar(value=PAYMENTS[0])
        for k in PAYMENTS:
            tk.Radiobutton(pm, text=k, variable=pay_var, value=k, bg="white", font=(FONT, 10), anchor="w").pack(fill="x", padx=20)
        tk.Frame(pm, height=8, bg="white").pack()

        it = card_frame(left)
        it.pack(fill="x", pady=4)
        tk.Label(it, text="4. Rincian Produk", bg="white", font=(FONT, 12, "bold")).pack(anchor="w", padx=20, pady=(12, 4))
        for pid in sel:
            p = PBY[pid]
            r = tk.Frame(it, bg="white")
            r.pack(fill="x", padx=20, pady=2)
            tk.Label(r, text=f"{short(p['name'], 60)}  x{self.cart[pid]}", bg="white", font=(FONT, 10)).pack(side="left")
            tk.Label(r, text=rp(p["price"] * self.cart[pid]), bg="white", font=(FONT, 10, "bold")).pack(side="right")
        tk.Frame(it, height=8, bg="white").pack()

        sbox = tk.Frame(right, bg="white")
        sbox.pack(padx=18, pady=14)
        totals = {}

        def calc():
            sub = sum(PBY[i]["price"] * self.cart[i] for i in sel)
            ship = SHIPPING[ship_var.get()][0]
            dg, dship, msg = self.calc_voucher(sub, ship)
            total = sub - dg + ship - dship
            totals.update(sub=sub, ship=ship, dg=dg, dship=dship, total=total)
            for w in sbox.winfo_children():
                w.destroy()
            tk.Label(sbox, text="Ringkasan Pesanan", bg="white", font=(FONT, 13, "bold")).pack(anchor="w", pady=(0, 6))
            for lab, val, col in (("Subtotal", rp(sub), TEXT), ("Ongkos kirim", rp(ship), TEXT),
                                  ("Diskon voucher", "-" + rp(dg), GREEN), ("Diskon ongkir", "-" + rp(dship), GREEN)):
                if lab.startswith("Diskon") and val == "-Rp0":
                    continue
                r = tk.Frame(sbox, bg="white")
                r.pack(fill="x", pady=1)
                tk.Label(r, text=lab, bg="white", fg=MUTED, width=18, anchor="w").pack(side="left")
                tk.Label(r, text=val, bg="white", fg=col, font=(FONT, 10, "bold")).pack(side="right")
            if self.voucher:
                tk.Label(sbox, text=f"Voucher: {self.voucher}\n{msg}", bg="white", fg=MUTED, font=(FONT, 9), justify="left", wraplength=250).pack(anchor="w", pady=4)
            tk.Frame(sbox, bg=BORDER, height=1).pack(fill="x", pady=8)
            r = tk.Frame(sbox, bg="white")
            r.pack(fill="x")
            tk.Label(r, text="Total Bayar", bg="white", font=(FONT, 11, "bold"), width=14, anchor="w").pack(side="left")
            tk.Label(r, text=rp(total), bg="white", fg=BLUE, font=(FONT, 15, "bold")).pack(side="right")
            btn(sbox, "Bayar Sekarang", place_order, pady=11).pack(fill="x", pady=(14, 0))

        def place_order():
            addr = self.read_address(ents)
            if not addr:
                return
            for pid in sel:   # validasi stok akhir
                if self.cart[pid] > PBY[pid]["stock"]:
                    return messagebox.showerror("Stok", f"Stok {PBY[pid]['name']} tidak mencukupi.")
            u["address"] = addr
            now = datetime.datetime.now()
            order = {
                "id": "GM" + now.strftime("%y%m%d") + str(random.randint(10000, 99999)),
                "date": now.strftime("%d %b %Y %H:%M"),
                "items": [{"id": i, "name": PBY[i]["name"], "price": PBY[i]["price"], "qty": self.cart[i]} for i in sel],
                "subtotal": totals["sub"], "discount": totals["dg"] + totals["dship"], "shipping": totals["ship"],
                "total": totals["total"], "ship": ship_var.get(), "pay": pay_var.get(), "address": addr,
                "status": 0, "va": "".join(random.choice("0123456789") for _ in range(14)), "resi": "",
                "voucher": self.voucher,
            }
            for i in sel:
                PBY[i]["stock"] -= self.cart[i]
                PBY[i]["sold_n"] += self.cart[i]
                self.cart.pop(i)
                self.selected.pop(i, None)
            self.voucher = ""
            u.setdefault("orders", []).insert(0, order)
            self.store.save()
            self.show_payment(order)
        calc()
        ship_var.trace_add("write", lambda *a: calc())

    # ---------------------------------------------------------- PEMBAYARAN
    def show_payment(self, order):
        self.clear()
        self.crumb(("Pembayaran", None))
        c = card_frame(self.page)
        c.pack(fill="x")
        tk.Label(c, text="Pesanan Berhasil Dibuat!", bg="white", fg=GREEN, font=(FONT, 18, "bold")).pack(pady=(24, 4))
        tk.Label(c, text=f"No. Pesanan: {order['id']}", bg="white", fg=TEXT, font=(FONT, 12, "bold")).pack()
        tk.Label(c, text="Selesaikan pembayaran sebelum " +
                 (datetime.datetime.now() + datetime.timedelta(hours=24)).strftime("%d %b %Y %H:%M"),
                 bg="white", fg=MUTED).pack(pady=4)
        tk.Label(c, text=rp(order["total"]), bg="white", fg=BLUE, font=(FONT, 28, "bold")).pack(pady=8)
        pay = order["pay"]
        if "Virtual Account" in pay:
            prefix = {"BCA": "39", "Man": "88", "BNI": "98"}[pay[:3]]
            code = prefix + order["va"]
            tk.Label(c, text=f"{pay}", bg="white", font=(FONT, 11, "bold")).pack()
            tk.Label(c, text=code, bg="#F3F4F6", font=("Courier", 20, "bold"), padx=20, pady=8).pack(pady=6)
            how = "1. Buka m-banking / ATM\n2. Pilih Transfer > Virtual Account\n3. Masukkan nomor di atas\n4. Konfirmasi dan selesaikan pembayaran"
        else:
            tk.Label(c, text=pay, bg="white", font=(FONT, 11, "bold")).pack()
            how = f"1. Buka aplikasi {pay}\n2. Pilih Bayar / Scan QR\n3. Konfirmasi pembayaran sebesar {rp(order['total'])}"
        tk.Label(c, text=how, bg="white", fg=MUTED, justify="left", font=(FONT, 10)).pack(pady=8)
        row = tk.Frame(c, bg="white")
        row.pack(pady=(6, 24))

        def paid():
            order["status"] = 1
            self.store.save()
            messagebox.showinfo("Pembayaran", "Pembayaran berhasil (simulasi). Pesanan sedang diproses.")
            self.show_orders()
        btn(row, "Simulasikan Bayar Berhasil", paid, bg=GREEN).pack(side="left", padx=6)
        btn(row, "Bayar Nanti (Lihat Pesanan)", self.show_orders, bg="white", fg=BLUE).pack(side="left", padx=6)

    # ---------------------------------------------------------- PESANAN
    def show_orders(self):
        if not self.need_login(self.show_orders):
            return
        u = self.store.users[self.user]
        self.clear()
        self.crumb(("Pesanan Saya", None))
        tk.Label(self.page, text="Pesanan Saya", bg=BG, fg=TEXT, font=(FONT, 18, "bold")).pack(anchor="w", pady=(0, 8))
        orders = u.get("orders", [])
        if not orders:
            c = card_frame(self.page)
            c.pack(fill="x")
            tk.Label(c, text="Belum ada pesanan.", bg="white", fg=MUTED, font=(FONT, 12), pady=40).pack()
            return
        for o in orders:
            c = card_frame(self.page)
            c.pack(fill="x", pady=5)
            head = tk.Frame(c, bg="#F9FAFB")
            head.pack(fill="x")
            tk.Label(head, text=f"{o['id']}   |   {o['date']}", bg="#F9FAFB", fg=TEXT, font=(FONT, 10, "bold")).pack(side="left", padx=14, pady=8)
            st = "Dibatalkan" if o["status"] == -1 else STATUS[o["status"]]
            col = RED if o["status"] == -1 else (ORANGE if o["status"] == 0 else GREEN)
            tk.Label(head, text=st, bg="#F9FAFB", fg=col, font=(FONT, 10, "bold")).pack(side="right", padx=14)
            for it in o["items"]:
                r = tk.Frame(c, bg="white")
                r.pack(fill="x", padx=14, pady=2)
                tk.Label(r, text=f"{short(it['name'], 70)}  x{it['qty']}", bg="white", font=(FONT, 10)).pack(side="left")
                tk.Label(r, text=rp(it["price"] * it["qty"]), bg="white", font=(FONT, 10)).pack(side="right")
            info = f"Kurir: {o['ship']}   |   Bayar: {o['pay']}   |   Kirim ke: {o['address']['nama']}, {o['address']['kota']}"
            if o.get("resi"):
                info += f"   |   Resi: {o['resi']}"
            tk.Label(c, text=info, bg="white", fg=MUTED, font=(FONT, 9)).pack(anchor="w", padx=14, pady=(4, 0))
            # progress
            if o["status"] >= 0:
                pr = tk.Frame(c, bg="white")
                pr.pack(anchor="w", padx=14, pady=6)
                for k, name in enumerate(STATUS):
                    tk.Label(pr, text=("● " if k <= o["status"] else "○ ") + name, bg="white",
                             fg=BLUE if k <= o["status"] else MUTED, font=(FONT, 9, "bold" if k == o["status"] else "normal")).pack(side="left", padx=(0, 12))
            foot = tk.Frame(c, bg="white")
            foot.pack(fill="x", padx=14, pady=(2, 10))
            tk.Label(foot, text=f"Total: {rp(o['total'])}", bg="white", fg=BLUE, font=(FONT, 12, "bold")).pack(side="left")

            def advance(order=o):
                order["status"] += 1
                if order["status"] == 2:
                    order["resi"] = "".join(random.choice("0123456789") for _ in range(12))
                self.store.save()
                self.show_orders()

            def cancel(order=o):
                if not messagebox.askyesno("Batalkan", "Batalkan pesanan ini?"):
                    return
                for it in order["items"]:
                    PBY[it["id"]]["stock"] += it["qty"]
                order["status"] = -1
                self.store.save()
                self.show_orders()

            def rebuy(order=o):
                for it in order["items"]:
                    pid = it["id"]
                    if PBY[pid]["stock"] > 0:
                        self.cart[pid] = min(self.cart.get(pid, 0) + it["qty"], PBY[pid]["stock"])
                        self.selected[pid] = True
                self.show_cart()
            if o["status"] == 0:
                btn(foot, "Batalkan", cancel, bg="white", fg=RED, size=9, pady=4).pack(side="right", padx=4)
                btn(foot, "Bayar (Simulasi)", advance, bg=GREEN, size=9, pady=4).pack(side="right", padx=4)
            elif 1 <= o["status"] < 3:
                btn(foot, "Lanjutkan Status (Simulasi)", advance, size=9, pady=4).pack(side="right", padx=4)
            if o["status"] in (3, -1):
                btn(foot, "Beli Lagi", rebuy, size=9, pady=4).pack(side="right", padx=4)


    # ---------------------------------------------------------- DATA TERSIMPAN
    def apply_saved(self):
        """Terapkan produk tambahan, perubahan admin, dan stok terakhir dari file data."""
        for c in self.store.custom_products:
            if c["id"] not in PBY:
                PRODUCTS.append(c)
                PBY[c["id"]] = c
        for pid, o in self.store.overrides.items():
            if pid in PBY:
                PBY[pid].update(o)
        for pid, st in self.store.stock.items():
            if pid in PBY:
                PBY[pid]["stock"] = st

    # ---------------------------------------------------------- FOTO PRODUK
    def photo_path(self, pid):
        fn = self.store.photos.get(pid)
        if fn:
            pth = os.path.join(IMG_DIR, fn)
            if os.path.exists(pth):
                return pth
        for ext in IMG_EXTS:
            pth = os.path.join(IMG_DIR, pid + ext)
            if os.path.exists(pth):
                return pth
        return None

    def photo_for(self, p, w, h):
        """Foto produk (PhotoImage) atau None bila tidak ada / tidak bisa dibuka."""
        path = self.photo_path(p["id"])
        if not path:
            return None
        try:
            key = (path, w, h, os.path.getmtime(path))
        except OSError:
            return None
        if key in self._photos:
            return self._photos[key]
        ph = None
        try:
            ext = os.path.splitext(path)[1].lower()
            if HAS_PIL:
                img = ImageOps.contain(Image.open(path).convert("RGB"), (w, h))
                ph = ImageTk.PhotoImage(img)
            elif ext in (".png", ".gif"):
                ph = tk.PhotoImage(file=path)
                f = max(-(-ph.width() // w), -(-ph.height() // h), 1)
                if f > 1:
                    ph = ph.subsample(f, f)
        except Exception:
            ph = None
        self._photos[key] = ph
        return ph

    def remove_photo_files(self, pid, keep_ext=None):
        for ext in IMG_EXTS:
            if ext == keep_ext:
                continue
            f = os.path.join(IMG_DIR, pid + ext)
            if os.path.exists(f):
                try:
                    os.remove(f)
                except OSError:
                    pass

    # ---------------------------------------------------------- MENU AWAL
    def build_welcome(self):
        w = tk.Frame(self, bg=BLUE)
        self.welcome = w
        bgc = tk.Canvas(w, bg=BLUE, highlightthickness=0)
        bgc.place(x=0, y=0, relwidth=1, relheight=1)

        def paint(e=None):
            W, H = bgc.winfo_width(), bgc.winfo_height()
            bgc.delete("all")
            bgc.create_oval(-160, -160, 380, 380, fill=BLUE_DARK, outline="")
            bgc.create_oval(W - 380, H - 300, W + 120, H + 200, fill=BLUE_DARK, outline="")
            bgc.create_oval(W - 220, -80, W + 40, 180, fill="#0A6FC4", outline="")
            for kind, fx, fy, rr, col in (("book", .12, .72, 70, ORANGE), ("backpack", .88, .30, 70, "#93C5FD"),
                                          ("plush", .10, .28, 52, "#F9A8D4"), ("pen", .90, .76, 56, "#FDE68A")):
                draw_art(bgc, kind, W * fx, H * fy, rr, col, BLUE, "")
        bgc.bind("<Configure>", paint)

        card = tk.Frame(w, bg="white", highlightbackground=BORDER, highlightthickness=1)
        card.place(relx=.5, rely=.5, anchor="center")
        logo = tk.Frame(card, bg="white")
        logo.pack(padx=80, pady=(30, 0))
        tk.Label(logo, text="Gramedia", bg="white", fg=BLUE, font=(FONT, 34, "bold")).pack(side="left")
        tk.Label(logo, text=".com", bg="white", fg=ORANGE, font=(FONT, 16, "bold")).pack(side="left", anchor="s", pady=10)
        tk.Label(card, text="Toko buku online terbesar, terlengkap dan terpercaya", bg="white", fg=MUTED,
                 font=(FONT, 10)).pack(pady=(0, 8))
        ico = tk.Canvas(card, width=380, height=84, bg="white", highlightthickness=0)
        for k, (kind, col) in enumerate((("book", BLUE), ("backpack", RED), ("plush", "#EC4899"),
                                         ("pen", GREEN), ("bottle", ORANGE))):
            draw_art(ico, kind, 38 + k * 76, 44, 26, col, "white", "")
        ico.pack()
        tk.Label(card, text="Selamat datang! Silakan pilih menu:", bg="white", fg=TEXT,
                 font=(FONT, 12, "bold")).pack(pady=(10, 4))
        btn(card, "Belanja Sebagai Pelanggan", self.enter_customer, size=12, pady=12).pack(fill="x", padx=60, pady=(8, 4))
        btn(card, "Masuk Sebagai Admin", self.admin_login_dialog, bg="#111827", size=12, pady=12).pack(fill="x", padx=60, pady=4)
        btn(card, "Keluar Aplikasi", self.destroy, bg="white", fg=MUTED, size=10, pady=8).pack(fill="x", padx=60, pady=(4, 6))
        tk.Label(card, text="Tiruan untuk latihan - bukan situs resmi Gramedia", bg="white", fg=MUTED,
                 font=(FONT, 8)).pack(pady=(0, 18))
        w.place(x=0, y=0, relwidth=1, relheight=1)
        w.tkraise()

    def show_welcome(self):
        """Kembali ke Menu Awal (sesi pelanggan/admin berakhir)."""
        self.user = None
        self.is_admin = False
        self.cart.clear()
        self.selected.clear()
        self.voucher = ""
        self.refresh_auth()
        self.show_home()
        self.welcome.place(x=0, y=0, relwidth=1, relheight=1)
        self.welcome.tkraise()

    def enter_customer(self):
        self.is_admin = False
        self.refresh_auth()
        self.welcome.place_forget()
        self.show_home()

    def admin_login_dialog(self):
        dlg = tk.Toplevel(self)
        dlg.title("Login Admin")
        dlg.configure(bg="white")
        dlg.resizable(False, False)
        center(dlg, self, 380, 290)
        dlg.transient(self)
        dlg.grab_set()
        tk.Label(dlg, text="Login Admin", bg="white", fg=BLUE, font=(FONT, 18, "bold")).pack(pady=(20, 2))
        tk.Label(dlg, text="Masukkan password admin", bg="white", fg=MUTED, font=(FONT, 10)).pack()
        pw = tk.StringVar()
        ent = tk.Entry(dlg, textvariable=pw, show="*", font=(FONT, 12), relief="solid", bd=1)
        ent.pack(fill="x", padx=40, pady=(16, 4))
        ent.focus_set()
        show = tk.BooleanVar()
        tk.Checkbutton(dlg, text="Tampilkan password", variable=show, bg="white", font=(FONT, 9),
                       command=lambda: ent.config(show="" if show.get() else "*")).pack(anchor="w", padx=36)
        tries = [0]

        def submit(e=None):
            if self.store.check_admin_pw(pw.get()):
                dlg.destroy()
                self.enter_admin()
                return
            tries[0] += 1
            pw.set("")
            if tries[0] >= 3:
                messagebox.showerror("Login Admin", "Password salah 3 kali. Silakan coba lagi nanti.", parent=dlg)
                dlg.destroy()
            else:
                messagebox.showerror("Login Admin", f"Password salah. Sisa percobaan: {3 - tries[0]}", parent=dlg)
        ent.bind("<Return>", submit)
        btn(dlg, "Masuk", submit, pady=9).pack(fill="x", padx=40, pady=(14, 4))
        btn(dlg, "Batal", dlg.destroy, bg="white", fg=MUTED, pady=6).pack(fill="x", padx=40)

    def enter_admin(self):
        self.is_admin = True
        self.user = None
        self.refresh_auth()
        self.welcome.place_forget()
        self.show_admin()

    # ---------------------------------------------------------- PANEL ADMIN
    def show_admin(self, tab=0):
        if not self.is_admin:
            return
        self.clear()
        self.crumb(("Panel Admin", None))
        tk.Label(self.page, text="Panel Admin", bg=BG, fg=TEXT, font=(FONT, 18, "bold")).pack(anchor="w", pady=(0, 8))
        orders = [o for u in self.store.users.values() for o in u.get("orders", [])]
        paid = sum(o["total"] for o in orders if o["status"] >= 1)
        stats = tk.Frame(self.page, bg=BG)
        stats.pack(fill="x", pady=(0, 8))
        for lab, val, col in (("Produk", str(len(PRODUCTS)), BLUE), ("Pelanggan", str(len(self.store.users)), "#7C3AED"),
                              ("Pesanan", str(len(orders)), ORANGE), ("Pendapatan (sudah bayar)", rp(paid), GREEN),
                              ("Pesan Masuk", str(len(self.store.messages)), RED)):
            b = card_frame(stats)
            b.pack(side="left", padx=(0, 10))
            tk.Label(b, text=lab, bg="white", fg=MUTED, font=(FONT, 9)).pack(anchor="w", padx=14, pady=(8, 0))
            tk.Label(b, text=val, bg="white", fg=col, font=(FONT, 16, "bold")).pack(anchor="w", padx=14, pady=(0, 8))
        if self.store.admin.get("default"):
            tk.Label(self.page, text="Peringatan: password admin masih bawaan. Segera ganti di tab Pengaturan.",
                     bg="#FEF3C7", fg="#92400E", font=(FONT, 10, "bold"), padx=12, pady=8, anchor="w").pack(fill="x", pady=(0, 8))
        bar = tk.Frame(self.page, bg=BG)
        bar.pack(fill="x")
        body = tk.Frame(self.page, bg=BG)
        body.pack(fill="x", pady=(8, 0))
        tabs = (("Produk", self._adm_products), ("Pesanan", self._adm_orders),
                ("Pesan Masuk", self._adm_messages), ("Pengaturan", self._adm_settings))
        for i, (nm, _) in enumerate(tabs):
            btn(bar, nm, lambda i=i: self.show_admin(i), bg=BLUE if i == tab else "white",
                fg="white" if i == tab else BLUE, pady=6).pack(side="left", padx=(0, 6))
        tabs[tab][1](body)

    # ---- tab produk
    def _adm_products(self, f):
        top = tk.Frame(f, bg=BG)
        top.pack(fill="x", pady=(0, 6))
        btn(top, "+ Tambah Produk", lambda: self.product_dialog(None), bg=GREEN).pack(side="left")
        tk.Label(top, text="Foto: klik 'Ganti Foto' atau taruh file <id-produk>.png / .jpg di folder gambar/",
                 bg=BG, fg=MUTED, font=(FONT, 9)).pack(side="left", padx=12)
        for p in PRODUCTS:
            row = card_frame(f)
            row.pack(fill="x", pady=3)
            product_canvas(self, row, p, 56, 72).pack(side="left", padx=10, pady=8)
            info = tk.Frame(row, bg="white")
            info.pack(side="left", fill="x", expand=True)
            tk.Label(info, text=short(p["name"], 70), bg="white", fg=TEXT, font=(FONT, 10, "bold")).pack(anchor="w")
            tk.Label(info, text=f"{p['brand']}  |  {p['cat']}  |  ID: {p['id']}", bg="white", fg=MUTED,
                     font=(FONT, 9)).pack(anchor="w")
            harga = rp(p["price"]) + (f"  (coret {rp(p['orig'])})" if p["orig"] > p["price"] else "")
            tk.Label(info, text=f"{harga}   |   Stok: {p['stock']}", bg="white", fg=TEXT, font=(FONT, 9)).pack(anchor="w")
            acts = tk.Frame(row, bg="white")
            acts.pack(side="right", padx=10)
            btn(acts, "Edit", lambda p=p: self.product_dialog(p), size=9, pady=4).pack(side="left", padx=3)
            btn(acts, "Ganti Foto", lambda p=p: self.change_photo(p), bg=ORANGE, size=9, pady=4).pack(side="left", padx=3)
            if self.photo_path(p["id"]):
                btn(acts, "Hapus Foto", lambda p=p: self.delete_photo(p), bg="white", fg=RED, size=9, pady=4).pack(side="left", padx=3)
            if p["id"].startswith("custom-"):
                btn(acts, "Hapus Produk", lambda p=p: self.delete_product(p), bg=RED, size=9, pady=4).pack(side="left", padx=3)

    def change_photo(self, p):
        exts = (".png", ".gif") + ((".jpg", ".jpeg", ".webp", ".bmp") if HAS_PIL else ())
        path = filedialog.askopenfilename(title=f"Pilih foto untuk {short(p['name'], 40)}",
                                          filetypes=[("Gambar", " ".join("*" + e for e in exts))])
        if not path:
            return
        ext = os.path.splitext(path)[1].lower()
        if ext not in exts:
            return messagebox.showwarning("Foto", "Format tidak didukung. Gunakan PNG/GIF"
                                          + ("." if HAS_PIL else " (untuk JPG/WEBP: pip install pillow)."))
        os.makedirs(IMG_DIR, exist_ok=True)
        dest = os.path.join(IMG_DIR, p["id"] + ext)
        try:
            if os.path.abspath(path) != os.path.abspath(dest):
                shutil.copyfile(path, dest)
        except OSError as e:
            return messagebox.showerror("Foto", f"Gagal menyimpan foto: {e}")
        self.remove_photo_files(p["id"], keep_ext=ext)
        self.store.photos[p["id"]] = p["id"] + ext
        self.store.save()
        self.show_admin(0)

    def delete_photo(self, p):
        if not messagebox.askyesno("Hapus Foto", "Hapus foto produk ini? (akan kembali ke gambar bawaan)"):
            return
        self.remove_photo_files(p["id"])
        self.store.photos.pop(p["id"], None)
        self.store.save()
        self.show_admin(0)

    def delete_product(self, p):
        if not messagebox.askyesno("Hapus Produk", f"Hapus produk \"{short(p['name'], 40)}\"?"):
            return
        self.remove_photo_files(p["id"])
        self.store.photos.pop(p["id"], None)
        PRODUCTS[:] = [x for x in PRODUCTS if x["id"] != p["id"]]
        PBY.pop(p["id"], None)
        self.store.custom_products = [c for c in self.store.custom_products if c["id"] != p["id"]]
        self.store.save()
        self.show_admin(0)

    def product_dialog(self, p):
        new = p is None
        dlg = tk.Toplevel(self)
        dlg.title("Tambah Produk" if new else "Edit Produk")
        dlg.configure(bg="white")
        dlg.resizable(False, False)
        center(dlg, self, 540, 470)
        dlg.transient(self)
        dlg.grab_set()
        tk.Label(dlg, text="Tambah Produk Baru" if new else "Edit Produk", bg="white", fg=BLUE,
                 font=(FONT, 15, "bold")).pack(pady=(14, 6))
        cats = sorted({x["cat"] for x in PRODUCTS})
        d = p or dict(name="", brand="Gramedia", price="", orig=0, stock=40, cat=cats[0], desc="")
        orig_txt = "" if (new or d["orig"] <= d["price"]) else str(d["orig"])
        spec = (("Nama Produk", "name", d["name"]), ("Brand", "brand", d["brand"]), ("Kategori", "cat", d["cat"]),
                ("Harga (Rp)", "price", str(d["price"])), ("Harga Coret (opsional)", "orig", orig_txt),
                ("Stok", "stock", str(d["stock"])), ("Deskripsi", "desc", d["desc"]))
        ents = {}
        for lab, key, val in spec:
            r = tk.Frame(dlg, bg="white")
            r.pack(fill="x", padx=24, pady=3)
            tk.Label(r, text=lab, width=20, anchor="w", bg="white", fg=MUTED, font=(FONT, 10)).pack(side="left")
            if key == "cat":
                e = ttk.Combobox(r, values=cats, width=36)
                e.set(val)
            else:
                e = tk.Entry(r, width=40, font=(FONT, 11), relief="solid", bd=1)
                e.insert(0, val)
            e.pack(side="left")
            ents[key] = e

        def save():
            g = {k: e.get().strip() for k, e in ents.items()}
            if not (g["name"] and g["brand"] and g["cat"]):
                return messagebox.showwarning("Produk", "Nama, brand, dan kategori wajib diisi.", parent=dlg)
            try:
                price = int(g["price"].replace(".", ""))
                orig = int(g["orig"].replace(".", "")) if g["orig"] else price
                stock = int(g["stock"])
            except ValueError:
                return messagebox.showwarning("Produk", "Harga dan stok harus berupa angka.", parent=dlg)
            if price <= 0 or stock < 0 or orig < price:
                return messagebox.showwarning("Produk", "Harga harus > 0, stok tidak boleh negatif, "
                                              "dan harga coret harus >= harga.", parent=dlg)
            if new:
                pid = "custom-" + datetime.datetime.now().strftime("%y%m%d%H%M%S")
                np_ = P(pid, g["name"], g["brand"], price, orig, "0 terjual", 0, None, g["cat"], "extra", stock, g["desc"])
                PRODUCTS.append(np_)
                PBY[pid] = np_
                self.store.custom_products.append(np_)
            else:
                p.update(name=g["name"], brand=g["brand"], price=price, orig=orig, stock=stock, cat=g["cat"], desc=g["desc"])
                if not p["id"].startswith("custom-"):
                    self.store.overrides[p["id"]] = dict(name=g["name"], brand=g["brand"], price=price,
                                                         orig=orig, cat=g["cat"], desc=g["desc"])
            self.store.save()
            dlg.destroy()
            self.show_admin(0)
        btn(dlg, "Simpan", save, pady=9).pack(fill="x", padx=24, pady=(16, 4))
        btn(dlg, "Batal", dlg.destroy, bg="white", fg=MUTED, pady=6).pack(fill="x", padx=24)

    # ---- tab pesanan
    def _adm_orders(self, f):
        rows = [(em, u, o) for em, u in self.store.users.items() for o in u.get("orders", [])]
        rows.sort(key=lambda t: t[2]["id"], reverse=True)
        if not rows:
            c = card_frame(f)
            c.pack(fill="x")
            tk.Label(c, text="Belum ada pesanan dari pelanggan.", bg="white", fg=MUTED, font=(FONT, 12), pady=40).pack()
            return
        for em, u, o in rows:
            c = card_frame(f)
            c.pack(fill="x", pady=4)
            head = tk.Frame(c, bg="#F9FAFB")
            head.pack(fill="x")
            tk.Label(head, text=f"{o['id']}   |   {o['date']}   |   {u['name']} ({em})", bg="#F9FAFB", fg=TEXT,
                     font=(FONT, 10, "bold")).pack(side="left", padx=14, pady=8)
            st = "Dibatalkan" if o["status"] == -1 else STATUS[o["status"]]
            col = RED if o["status"] == -1 else (ORANGE if o["status"] == 0 else GREEN)
            tk.Label(head, text=st, bg="#F9FAFB", fg=col, font=(FONT, 10, "bold")).pack(side="right", padx=14)
            for it in o["items"]:
                r = tk.Frame(c, bg="white")
                r.pack(fill="x", padx=14, pady=1)
                tk.Label(r, text=f"{short(it['name'], 70)}  x{it['qty']}", bg="white", font=(FONT, 10)).pack(side="left")
                tk.Label(r, text=rp(it["price"] * it["qty"]), bg="white", font=(FONT, 10)).pack(side="right")
            a = o["address"]
            info = f"Kirim ke: {a['nama']}, {a['alamat']}, {a['kota']} {a['pos']}   |   Kurir: {o['ship']}   |   Bayar: {o['pay']}"
            if o.get("resi"):
                info += f"   |   Resi: {o['resi']}"
            tk.Label(c, text=info, bg="white", fg=MUTED, font=(FONT, 9), wraplength=1050, justify="left").pack(anchor="w", padx=14, pady=(4, 0))
            foot = tk.Frame(c, bg="white")
            foot.pack(fill="x", padx=14, pady=(4, 10))
            tk.Label(foot, text=f"Total: {rp(o['total'])}", bg="white", fg=BLUE, font=(FONT, 12, "bold")).pack(side="left")

            def advance(order=o):
                order["status"] += 1
                if order["status"] == 2:
                    order["resi"] = "".join(random.choice("0123456789") for _ in range(12))
                self.store.save()
                self.show_admin(1)

            def cancel(order=o):
                if not messagebox.askyesno("Batalkan", "Batalkan pesanan ini?"):
                    return
                for it in order["items"]:
                    if it["id"] in PBY:
                        PBY[it["id"]]["stock"] += it["qty"]
                order["status"] = -1
                self.store.save()
                self.show_admin(1)
            label = {0: "Konfirmasi Pembayaran", 1: "Kirim Pesanan", 2: "Tandai Selesai"}.get(o["status"])
            if label:
                btn(foot, label, advance, bg=GREEN, size=9, pady=4).pack(side="right", padx=4)
            if o["status"] in (0, 1):
                btn(foot, "Batalkan", cancel, bg="white", fg=RED, size=9, pady=4).pack(side="right", padx=4)

    # ---- tab pesan masuk
    def _adm_messages(self, f):
        msgs = list(enumerate(self.store.messages))[::-1]
        if not msgs:
            c = card_frame(f)
            c.pack(fill="x")
            tk.Label(c, text="Belum ada pesan masuk.", bg="white", fg=MUTED, font=(FONT, 12), pady=40).pack()
            return

        def clear_all():
            if messagebox.askyesno("Hapus Semua", "Hapus semua pesan masuk?"):
                self.store.messages.clear()
                self.store.save()
                self.show_admin(2)
        btn(f, "Hapus Semua Pesan", clear_all, bg="white", fg=RED, size=9, pady=4).pack(anchor="e", pady=(0, 4))
        for i, m in msgs:
            c = card_frame(f)
            c.pack(fill="x", pady=4)
            head = tk.Frame(c, bg="#F9FAFB")
            head.pack(fill="x")
            tk.Label(head, text=f"{m['nama']}  <{m['email']}>   |   {m['waktu'].replace('T', ' ')}", bg="#F9FAFB",
                     fg=TEXT, font=(FONT, 10, "bold")).pack(side="left", padx=14, pady=8)

            def delete(k=i):
                self.store.messages.pop(k)
                self.store.save()
                self.show_admin(2)
            link(head, "Hapus", delete, RED, "#F9FAFB", 9).pack(side="right", padx=14)
            tk.Label(c, text=m["pesan"], bg="white", fg=TEXT, font=(FONT, 10), wraplength=1050,
                     justify="left").pack(anchor="w", padx=14, pady=10)

    # ---- tab pengaturan
    def _adm_settings(self, f):
        c = card_frame(f)
        c.pack(fill="x", pady=4)
        tk.Label(c, text="Ganti Password Admin", bg="white", fg=TEXT, font=(FONT, 13, "bold")).pack(anchor="w", padx=20, pady=(14, 6))
        ents = {}
        for lab, key in (("Password lama", "old"), ("Password baru (min. 6 karakter)", "new"), ("Ulangi password baru", "rep")):
            r = tk.Frame(c, bg="white")
            r.pack(fill="x", padx=20, pady=3)
            tk.Label(r, text=lab, width=28, anchor="w", bg="white", fg=MUTED, font=(FONT, 10)).pack(side="left")
            e = tk.Entry(r, width=30, show="*", font=(FONT, 11), relief="solid", bd=1)
            e.pack(side="left")
            ents[key] = e

        def change():
            if not self.store.check_admin_pw(ents["old"].get()):
                return messagebox.showerror("Password", "Password lama salah.")
            n = ents["new"].get()
            if len(n) < 6:
                return messagebox.showwarning("Password", "Password baru minimal 6 karakter.")
            if n != ents["rep"].get():
                return messagebox.showwarning("Password", "Pengulangan password tidak sama.")
            self.store.set_admin_pw(n)
            self.store.save()
            messagebox.showinfo("Password", "Password admin berhasil diganti.")
            self.show_admin(3)
        btn(c, "Simpan Password", change, pady=8).pack(anchor="w", padx=20, pady=(10, 16))

        c2 = card_frame(f)
        c2.pack(fill="x", pady=4)
        tk.Label(c2, text="Folder Foto Produk", bg="white", fg=TEXT, font=(FONT, 13, "bold")).pack(anchor="w", padx=20, pady=(14, 4))
        tk.Label(c2, text=IMG_DIR + "\nNama file = ID produk, contoh: tintin-sovyet.png atau eversac-x.jpg\n"
                 + ("Pillow terpasang: PNG, JPG, WEBP, GIF, BMP didukung." if HAS_PIL
                    else "Pillow belum terpasang: hanya PNG/GIF. Untuk JPG/WEBP jalankan: pip install pillow"),
                 bg="white", fg=MUTED, font=(FONT, 9), justify="left").pack(anchor="w", padx=20)
        btn(c2, "Buka Folder Gambar", self.open_img_folder, bg=ORANGE, pady=7).pack(anchor="w", padx=20, pady=(10, 16))

    def open_img_folder(self):
        os.makedirs(IMG_DIR, exist_ok=True)
        try:
            if os.name == "nt":
                os.startfile(IMG_DIR)
            else:
                webbrowser.open("file://" + IMG_DIR)
        except Exception:
            messagebox.showinfo("Folder Gambar", IMG_DIR)


if __name__ == "__main__":
    App().mainloop()
