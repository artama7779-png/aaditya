"""
Contoh Program Toko Buku Online ala Gramedia.com (Tkinter) - dengan gambar & menu login
Alur: Menu Utama (Masuk/Daftar dengan sandi) -> Beranda -> Cari/Filter -> Detail Buku
      -> Keranjang -> Checkout -> Pembayaran -> Pesanan Berhasil
Jalankan: python gramedia_app.py   (folder images/ harus berada di samping file ini)

Akun demo  : demo@gramedia.com / gramedia123
Voucher    : GRAMEDIA10 (diskon 10%), ONGKIRGRATIS (gratis ongkir)
"""
import hashlib
import json
import os
import random
import re
import secrets
import tkinter as tk
from tkinter import messagebox

BASE = os.path.dirname(os.path.abspath(__file__))
IMG_DIR = os.path.join(BASE, "images")
USERS_FILE = os.path.join(BASE, "users.json")

# ---------- Tema (nuansa biru Gramedia) ----------
BLUE = "#0060AF"
DARK_BLUE = "#004A87"
ORANGE = "#F58220"
LIGHT = "#F3F6FA"
WHITE = "#FFFFFF"
GRAY = "#6B7280"
RED = "#E53935"
GREEN = "#2E9E5B"
BORDER = "#DDE3EA"
FONT = "Segoe UI"


def rp(n):
    return "Rp" + f"{int(n):,}".replace(",", ".")


# ---------- Data produk ----------
PRODUCTS = [
    dict(id=1, title="Atomic Habits", author="James Clear", cat="Self Improvement", price=108000, disc=15,
         rating=4.8, publisher="Gramedia Pustaka Utama", pages=352, color="#F2B134",
         desc="Cara mudah dan terbukti untuk membentuk kebiasaan baik dan meninggalkan kebiasaan buruk."),
    dict(id=2, title="Laut Bercerita", author="Leila S. Chudori", cat="Novel", price=100000, disc=10,
         rating=4.9, publisher="KPG", pages=379, color="#1B6CA8",
         desc="Novel tentang persahabatan, cinta, kehilangan, dan keluarga pada masa Orde Baru."),
    dict(id=3, title="Filosofi Teras", author="Henry Manampiring", cat="Self Improvement", price=98000, disc=20,
         rating=4.7, publisher="Kompas", pages=346, color="#2E9E5B",
         desc="Filsafat Yunani-Romawi kuno untuk mental tangguh masa kini."),
    dict(id=4, title="Bumi", author="Tere Liye", cat="Novel", price=99000, disc=25,
         rating=4.6, publisher="Gramedia Pustaka Utama", pages=440, color="#7B4FA3",
         desc="Petualangan Raib, Seli, dan Ali di dunia paralel."),
    dict(id=5, title="Sapiens", author="Yuval Noah Harari", cat="Sejarah", price=139000, disc=10,
         rating=4.8, publisher="KPG", pages=544, color="#C0392B",
         desc="Riwayat singkat umat manusia dari zaman batu hingga era modern."),
    dict(id=6, title="Python Crash Course", author="Eric Matthes", cat="Komputer", price=285000, disc=12,
         rating=4.7, publisher="No Starch Press", pages=544, color="#306998",
         desc="Pengenalan Python berbasis proyek untuk pemula."),
    dict(id=7, title="Clean Code", author="Robert C. Martin", cat="Komputer", price=320000, disc=8,
         rating=4.8, publisher="Prentice Hall", pages=464, color="#34495E",
         desc="Panduan menulis kode yang bersih, mudah dibaca, dan dirawat."),
    dict(id=8, title="Dilan 1990", author="Pidi Baiq", cat="Novel", price=79000, disc=30,
         rating=4.5, publisher="Pastel Books", pages=332, color="#E67E22",
         desc="Kisah cinta remaja SMA di Bandung tahun 1990."),
    dict(id=9, title="Detective Conan Vol. 100", author="Gosho Aoyama", cat="Komik", price=35000, disc=5,
         rating=4.9, publisher="Elex Media", pages=192, color="#2980B9",
         desc="Petualangan detektif cilik Conan Edogawa memecahkan kasus misterius."),
    dict(id=10, title="One Piece Vol. 105", author="Eiichiro Oda", cat="Komik", price=38000, disc=5,
         rating=4.9, publisher="Elex Media", pages=208, color="#D35400",
         desc="Perjalanan Luffy dan Bajak Laut Topi Jerami menuju One Piece."),
    dict(id=11, title="Rich Dad Poor Dad", author="Robert T. Kiyosaki", cat="Bisnis", price=95000, disc=18,
         rating=4.6, publisher="Gramedia Pustaka Utama", pages=272, color="#8E44AD",
         desc="Pelajaran tentang uang yang tidak diajarkan orang tua kelas menengah."),
    dict(id=12, title="Hujan", author="Tere Liye", cat="Novel", price=89000, disc=22,
         rating=4.7, publisher="Gramedia Pustaka Utama", pages=320, color="#16A085",
         desc="Kisah Lail dan Esok di masa depan setelah bencana besar."),
]
CATEGORIES = ["Semua", "Novel", "Self Improvement", "Komputer", "Komik", "Bisnis", "Sejarah"]
SHIPPING = {"Reguler (3-5 hari)": 15000, "Express (1-2 hari)": 30000, "Same Day (hari ini)": 45000}
PAYMENTS = ["Transfer Bank BCA", "Transfer Bank Mandiri", "GoPay", "OVO", "QRIS", "Indomaret"]


def final_price(p):
    return int(p["price"] * (100 - p["disc"]) / 100)


# ---------- Penyimpanan akun (sandi di-hash, tidak disimpan polos) ----------
def hash_pw(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 120_000).hex()


def load_users():
    try:
        with open(USERS_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        users = {}
        salt = secrets.token_hex(8)
        users["demo@gramedia.com"] = dict(name="Demo", salt=salt, hash=hash_pw("gramedia123", salt))
        save_users(users)
        return users


def save_users(users):
    try:
        with open(USERS_FILE, "w", encoding="utf-8") as f:
            json.dump(users, f, indent=2)
    except OSError:
        pass


class ScrollFrame(tk.Frame):
    """Area konten yang bisa di-scroll."""

    def __init__(self, master, bg=LIGHT):
        super().__init__(master, bg=bg)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0)
        sb = tk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.inner = tk.Frame(self.canvas, bg=bg)
        self.win = self.canvas.create_window((0, 0), window=self.inner, anchor="n")
        self.canvas.configure(yscrollcommand=sb.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.inner.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", self._resize)
        self.canvas.bind_all("<MouseWheel>", lambda e: self.canvas.yview_scroll(int(-e.delta / 120) or -1, "units"))
        self.canvas.bind_all("<Button-4>", lambda e: self.canvas.yview_scroll(-1, "units"))
        self.canvas.bind_all("<Button-5>", lambda e: self.canvas.yview_scroll(1, "units"))

    def _resize(self, e):
        self.canvas.coords(self.win, e.width // 2, 0)
        self.canvas.itemconfigure(self.win, width=min(e.width, 1100))

    def clear(self):
        for w in self.inner.winfo_children():
            w.destroy()
        self.canvas.yview_moveto(0)


class GramediaApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Gramedia.com - Toko Buku Online (Demo)")
        self.geometry("1150x760")
        self.minsize(960, 640)
        self.configure(bg=LIGHT)

        self.users = load_users()
        self.imgs = {}          # cache gambar (wajib disimpan agar tidak hilang oleh garbage collector)
        self.cart = {}          # id -> qty
        self.user = None        # {"email":..., "name":...}
        self.category = "Semua"
        self.keyword = ""
        self.voucher = None
        self.last_total = 0

        self.auth_frame = None
        self.main_frame = None
        self.show_auth()

    # ================= Gambar =================
    def img(self, name):
        """Muat gambar PNG dari folder images/. Return None jika tidak ada."""
        if name not in self.imgs:
            path = os.path.join(IMG_DIR, name)
            try:
                self.imgs[name] = tk.PhotoImage(file=path)
            except tk.TclError:
                self.imgs[name] = None
        return self.imgs[name]

    def cover(self, parent, p, size="card"):
        """Sampul buku: pakai gambar; jika file gambar hilang, tampilkan blok warna."""
        im = self.img(f"cover{p['id']}_{size}.png")
        if im:
            return tk.Label(parent, image=im, bd=0, bg=parent["bg"])
        w, h = {"card": (180, 240), "detail": (270, 360), "thumb": (60, 80)}[size]
        c = tk.Canvas(parent, width=w, height=h, bg=p["color"], highlightthickness=0)
        c.create_text(w / 2, h / 2, text=p["title"], fill=WHITE, width=w - 20, font=(FONT, 10, "bold"))
        return c

    # ================= MENU UTAMA: Masuk / Daftar =================
    def show_auth(self):
        if self.main_frame:
            self.main_frame.destroy()
            self.main_frame = None
        self.user, self.cart, self.voucher = None, {}, None
        self.auth_frame = tk.Frame(self, bg=LIGHT)
        self.auth_frame.pack(fill="both", expand=True)

        card = tk.Frame(self.auth_frame, bg=WHITE, highlightbackground=BORDER, highlightthickness=1)
        card.place(relx=0.5, rely=0.5, anchor="center")
        art = self.img("login_art.png")
        if art:
            tk.Label(card, image=art, bd=0).pack(side="left")

        form = tk.Frame(card, bg=WHITE)
        form.pack(side="left", padx=40, pady=30)
        self.auth_mode = tk.StringVar(value="login")
        self.auth_form = form

        tk.Label(form, text="Selamat Datang", bg=WHITE, fg=BLUE, font=(FONT, 22, "bold")).pack(anchor="w")
        tk.Label(form, text="Masukkan sandi untuk mengakses toko buku", bg=WHITE, fg=GRAY,
                 font=(FONT, 10)).pack(anchor="w", pady=(0, 12))

        tabs = tk.Frame(form, bg=WHITE)
        tabs.pack(fill="x")
        self.tab_login = tk.Button(tabs, text="Masuk", relief="flat", font=(FONT, 11, "bold"), cursor="hand2",
                                   command=lambda: self.set_auth_mode("login"))
        self.tab_reg = tk.Button(tabs, text="Daftar", relief="flat", font=(FONT, 11, "bold"), cursor="hand2",
                                 command=lambda: self.set_auth_mode("register"))
        self.tab_login.pack(side="left", expand=True, fill="x")
        self.tab_reg.pack(side="left", expand=True, fill="x")

        self.fields = tk.Frame(form, bg=WHITE)
        self.fields.pack(fill="x", pady=8)
        self.set_auth_mode("login")

    def set_auth_mode(self, mode):
        self.auth_mode.set(mode)
        on, off = dict(bg=BLUE, fg=WHITE), dict(bg="#E8EEF5", fg=GRAY)
        self.tab_login.config(**(on if mode == "login" else off))
        self.tab_reg.config(**(on if mode == "register" else off))
        for w in self.fields.winfo_children():
            w.destroy()

        self.v_name, self.v_email = tk.StringVar(), tk.StringVar()
        self.v_pw, self.v_pw2 = tk.StringVar(), tk.StringVar()
        self.v_show = tk.BooleanVar(value=False)
        self.entries = []

        def field(label, var, secret=False):
            tk.Label(self.fields, text=label, bg=WHITE, anchor="w", font=(FONT, 10)).pack(fill="x", pady=(10, 2))
            e = tk.Entry(self.fields, textvariable=var, width=34, font=(FONT, 11), show="•" if secret else "",
                         relief="solid", bd=1)
            e.pack(fill="x", ipady=6)
            e.bind("<Return>", lambda ev: self.submit_auth())
            if secret:
                self.entries.append(e)
            return e

        first = None
        if mode == "register":
            first = field("Nama Lengkap", self.v_name)
        e2 = field("Email", self.v_email)
        first = first or e2
        field("Kata Sandi", self.v_pw, True)
        if mode == "register":
            field("Ulangi Kata Sandi", self.v_pw2, True)

        tk.Checkbutton(self.fields, text="Tampilkan sandi", variable=self.v_show, bg=WHITE, activebackground=WHITE,
                       command=self.toggle_show).pack(anchor="w", pady=(8, 0))
        self.err = tk.Label(self.fields, text="", bg=WHITE, fg=RED, font=(FONT, 9), wraplength=300, justify="left")
        self.err.pack(anchor="w", pady=(4, 0))
        tk.Button(self.fields, text="Masuk" if mode == "login" else "Buat Akun & Masuk", bg=ORANGE, fg=WHITE,
                  relief="flat", font=(FONT, 12, "bold"), pady=8, cursor="hand2",
                  command=self.submit_auth).pack(fill="x", pady=(10, 6))
        if mode == "login":
            tk.Label(self.fields, text="Akun demo: demo@gramedia.com  |  sandi: gramedia123", bg=WHITE, fg=GRAY,
                     font=(FONT, 9)).pack(pady=(4, 0))
        first.focus_set()

    def toggle_show(self):
        for e in self.entries:
            e.config(show="" if self.v_show.get() else "•")

    def submit_auth(self):
        email, pw = self.v_email.get().strip().lower(), self.v_pw.get()
        if not re.match(r"^[\w.+-]+@[\w-]+\.[\w.]+$", email):
            return self.err.config(text="Format email tidak valid.")
        if self.auth_mode.get() == "login":
            u = self.users.get(email)
            if not u or hash_pw(pw, u["salt"]) != u["hash"]:
                return self.err.config(text="Email atau kata sandi salah.")
            self.enter_store(email, u["name"])
        else:
            name = self.v_name.get().strip()
            if not name:
                return self.err.config(text="Nama wajib diisi.")
            if len(pw) < 6:
                return self.err.config(text="Kata sandi minimal 6 karakter.")
            if pw != self.v_pw2.get():
                return self.err.config(text="Ulangi kata sandi tidak sama.")
            if email in self.users:
                return self.err.config(text="Email sudah terdaftar. Silakan masuk.")
            salt = secrets.token_hex(8)
            self.users[email] = dict(name=name, salt=salt, hash=hash_pw(pw, salt))
            save_users(self.users)
            self.enter_store(email, name)

    def enter_store(self, email, name):
        self.user = dict(email=email, name=name)
        self.auth_frame.destroy()
        self.auth_frame = None
        self.main_frame = tk.Frame(self, bg=LIGHT)
        self.main_frame.pack(fill="both", expand=True)
        self.build_header()
        self.body = ScrollFrame(self.main_frame)
        self.body.pack(fill="both", expand=True)
        self.build_footer()
        self.category, self.keyword = "Semua", ""
        self.show_home()

    # ================= Header (navbar Gramedia) =================
    def build_header(self):
        m = self.main_frame
        top = tk.Frame(m, bg=DARK_BLUE)
        top.pack(fill="x")
        tk.Label(top, text="Gratis ongkir min. belanja Rp150.000 | Download aplikasi Gramedia", bg=DARK_BLUE,
                 fg=WHITE, font=(FONT, 9)).pack(side="left", padx=15, pady=3)

        head = tk.Frame(m, bg=BLUE)
        head.pack(fill="x")
        logo_img = self.img("logo.png")
        logo = tk.Label(head, image=logo_img, bg=BLUE, cursor="hand2") if logo_img else \
            tk.Label(head, text="Gramedia", bg=BLUE, fg=WHITE, font=(FONT, 20, "bold"), cursor="hand2")
        logo.pack(side="left", padx=(15, 20), pady=8)
        logo.bind("<Button-1>", lambda e: self.reset_home())

        self.search_var = tk.StringVar()
        box = tk.Frame(head, bg=WHITE)
        box.pack(side="left", fill="x", expand=True, pady=10)
        ent = tk.Entry(box, textvariable=self.search_var, relief="flat", font=(FONT, 11), bg=WHITE)
        ent.pack(side="left", fill="x", expand=True, padx=10, ipady=6)
        ent.bind("<Return>", lambda e: self.do_search())
        tk.Button(box, text="Cari", bg=ORANGE, fg=WHITE, relief="flat", font=(FONT, 10, "bold"),
                  padx=16, command=self.do_search, cursor="hand2").pack(side="right", fill="y")

        right = tk.Frame(head, bg=BLUE)
        right.pack(side="right", padx=15)
        self.cart_btn = tk.Button(right, text="🛒 Keranjang (0)", bg=BLUE, fg=WHITE, relief="flat",
                                  font=(FONT, 10, "bold"), cursor="hand2", command=self.show_cart,
                                  activebackground=DARK_BLUE, activeforeground=WHITE)
        self.cart_btn.pack(side="left", padx=5)
        self.user_btn = tk.Button(right, text="", bg=WHITE, fg=BLUE, relief="flat",
                                  font=(FONT, 10, "bold"), cursor="hand2", command=self.on_user_click, padx=10)
        self.user_btn.pack(side="left", padx=5)

        nav = tk.Frame(m, bg=WHITE, highlightbackground=BORDER, highlightthickness=1)
        nav.pack(fill="x")
        for c in CATEGORIES:
            tk.Button(nav, text=c if c != "Semua" else "Semua Kategori", bg=WHITE, fg="#333", relief="flat",
                      font=(FONT, 10), cursor="hand2", activeforeground=BLUE,
                      command=lambda c=c: self.pick_category(c)).pack(side="left", padx=8, pady=4)

    def build_footer(self):
        f = tk.Frame(self.main_frame, bg=DARK_BLUE)
        f.pack(fill="x", side="bottom")
        tk.Label(f, text="© 2026 Gramedia (demo kuis praktek) • Tentang Kami • Bantuan • Syarat & Ketentuan",
                 bg=DARK_BLUE, fg=WHITE, font=(FONT, 9)).pack(pady=6)

    def refresh_header(self):
        self.cart_btn.config(text=f"🛒 Keranjang ({sum(self.cart.values())})")
        self.user_btn.config(text=f"👤 {self.user['name']}  ▾ Keluar")

    # ================= Navigasi =================
    def reset_home(self):
        self.category, self.keyword = "Semua", ""
        self.search_var.set("")
        self.show_home()

    def pick_category(self, c):
        self.category, self.keyword = c, ""
        self.search_var.set("")
        self.show_home()

    def do_search(self):
        self.keyword = self.search_var.get().strip().lower()
        self.category = "Semua"
        self.show_home()

    def on_user_click(self):
        if messagebox.askyesno("Akun", f"Masuk sebagai {self.user['email']}.\nKeluar dari akun?"):
            self.show_auth()

    def heading(self, text, sub=None):
        tk.Label(self.body.inner, text=text, bg=LIGHT, fg="#222", font=(FONT, 16, "bold"),
                 anchor="w").pack(fill="x", padx=20, pady=(18, 2))
        if sub:
            tk.Label(self.body.inner, text=sub, bg=LIGHT, fg=GRAY, font=(FONT, 10),
                     anchor="w").pack(fill="x", padx=20)

    # ================= Beranda =================
    def show_home(self):
        self.refresh_header()
        self.body.clear()
        root = self.body.inner

        if not self.keyword and self.category == "Semua":
            ban = self.img("banner.png")
            if ban:
                tk.Label(root, image=ban, bd=0).pack(padx=20, pady=(15, 0))
            else:
                b = tk.Canvas(root, height=150, bg=ORANGE, highlightthickness=0)
                b.pack(fill="x", padx=20, pady=(15, 0))
                b.create_text(30, 60, anchor="w", text="Festival Buku Akhir Tahun", fill=WHITE,
                              font=(FONT, 24, "bold"))

        items = [p for p in PRODUCTS
                 if (self.category == "Semua" or p["cat"] == self.category)
                 and (not self.keyword or self.keyword in p["title"].lower() or self.keyword in p["author"].lower())]

        if self.keyword:
            self.heading(f'Hasil pencarian "{self.keyword}"', f"{len(items)} produk ditemukan")
        else:
            self.heading("Buku Pilihan" if self.category == "Semua" else self.category, f"{len(items)} produk")

        grid = tk.Frame(root, bg=LIGHT)
        grid.pack(padx=15, pady=10)
        if not items:
            tk.Label(grid, text="Produk tidak ditemukan. Coba kata kunci lain.", bg=LIGHT, fg=GRAY,
                     font=(FONT, 12)).pack(pady=40)
        for i, p in enumerate(items):
            self.card(grid, p).grid(row=i // 4, column=i % 4, padx=8, pady=8, sticky="n")

    def card(self, parent, p):
        f = tk.Frame(parent, bg=WHITE, highlightbackground=BORDER, highlightthickness=1, cursor="hand2", width=200)
        cv = self.cover(f, p, "card")
        cv.pack(padx=9, pady=9)
        tk.Label(f, text=p["title"], bg=WHITE, font=(FONT, 10, "bold"), wraplength=180, anchor="w",
                 justify="left").pack(fill="x", padx=10)
        tk.Label(f, text=p["author"], bg=WHITE, fg=GRAY, font=(FONT, 9), anchor="w").pack(fill="x", padx=10)
        row = tk.Frame(f, bg=WHITE)
        row.pack(fill="x", padx=10, pady=(4, 0))
        tk.Label(row, text=f"-{p['disc']}%", bg=RED, fg=WHITE, font=(FONT, 8, "bold"), padx=3).pack(side="left")
        tk.Label(row, text=rp(p["price"]), bg=WHITE, fg=GRAY, font=(FONT, 9, "overstrike")).pack(side="left", padx=5)
        tk.Label(f, text=rp(final_price(p)), bg=WHITE, fg=BLUE, font=(FONT, 12, "bold"),
                 anchor="w").pack(fill="x", padx=10)
        tk.Label(f, text=f"★ {p['rating']}", bg=WHITE, fg=ORANGE, font=(FONT, 9), anchor="w").pack(fill="x", padx=10)
        tk.Button(f, text="+ Keranjang", bg=BLUE, fg=WHITE, relief="flat", font=(FONT, 9, "bold"),
                  cursor="hand2", command=lambda: self.add_to_cart(p["id"], 1)).pack(fill="x", padx=10, pady=8)
        for w in (f, cv):
            w.bind("<Button-1>", lambda e, p=p: self.show_detail(p))
        return f

    def add_to_cart(self, pid, qty):
        self.cart[pid] = self.cart.get(pid, 0) + qty
        self.refresh_header()
        messagebox.showinfo("Keranjang", "Produk berhasil ditambahkan ke keranjang.")

    # ================= Detail Produk =================
    def show_detail(self, p):
        self.refresh_header()
        self.body.clear()
        root = self.body.inner
        tk.Button(root, text="← Kembali", bg=LIGHT, fg=BLUE, relief="flat", font=(FONT, 10),
                  cursor="hand2", command=self.show_home).pack(anchor="w", padx=20, pady=(15, 0))

        box = tk.Frame(root, bg=WHITE, highlightbackground=BORDER, highlightthickness=1)
        box.pack(fill="x", padx=20, pady=10)
        self.cover(box, p, "detail").pack(side="left", padx=25, pady=25, anchor="n")

        info = tk.Frame(box, bg=WHITE)
        info.pack(side="left", fill="both", expand=True, padx=10, pady=25)
        tk.Label(info, text=p["title"], bg=WHITE, font=(FONT, 20, "bold"), anchor="w").pack(fill="x")
        tk.Label(info, text=f"Oleh {p['author']}  •  ★ {p['rating']}", bg=WHITE, fg=GRAY,
                 font=(FONT, 10), anchor="w").pack(fill="x", pady=(2, 10))
        row = tk.Frame(info, bg=WHITE)
        row.pack(fill="x")
        tk.Label(row, text=rp(final_price(p)), bg=WHITE, fg=BLUE, font=(FONT, 22, "bold")).pack(side="left")
        tk.Label(row, text=f" -{p['disc']}% ", bg=RED, fg=WHITE, font=(FONT, 9, "bold")).pack(side="left", padx=8)
        tk.Label(row, text=rp(p["price"]), bg=WHITE, fg=GRAY, font=(FONT, 11, "overstrike")).pack(side="left")

        spec = tk.Frame(info, bg=WHITE)
        spec.pack(fill="x", pady=12)
        for k, v in [("Kategori", p["cat"]), ("Penerbit", p["publisher"]), ("Halaman", p["pages"])]:
            r = tk.Frame(spec, bg=WHITE)
            r.pack(fill="x")
            tk.Label(r, text=k, width=10, anchor="w", bg=WHITE, fg=GRAY, font=(FONT, 10)).pack(side="left")
            tk.Label(r, text=str(v), bg=WHITE, font=(FONT, 10, "bold")).pack(side="left")
        tk.Label(info, text=p["desc"], bg=WHITE, wraplength=480, justify="left", font=(FONT, 11),
                 anchor="w").pack(fill="x", pady=8)

        qrow = tk.Frame(info, bg=WHITE)
        qrow.pack(fill="x", pady=8)
        tk.Label(qrow, text="Jumlah", bg=WHITE, font=(FONT, 10)).pack(side="left")
        qty = tk.IntVar(value=1)
        tk.Spinbox(qrow, from_=1, to=99, textvariable=qty, width=5, font=(FONT, 11)).pack(side="left", padx=10)

        btns = tk.Frame(info, bg=WHITE)
        btns.pack(fill="x", pady=10)
        tk.Button(btns, text="+ Keranjang", bg=WHITE, fg=BLUE, relief="solid", bd=1, font=(FONT, 11, "bold"),
                  padx=20, pady=6, cursor="hand2",
                  command=lambda: self.add_to_cart(p["id"], self.safe_qty(qty))).pack(side="left", padx=(0, 10))
        tk.Button(btns, text="Beli Sekarang", bg=ORANGE, fg=WHITE, relief="flat", font=(FONT, 11, "bold"),
                  padx=20, pady=7, cursor="hand2",
                  command=lambda: self.buy_now(p["id"], self.safe_qty(qty))).pack(side="left")

    @staticmethod
    def safe_qty(var):
        try:
            return max(1, int(var.get()))
        except (tk.TclError, ValueError):
            return 1

    def buy_now(self, pid, qty):
        self.cart[pid] = self.cart.get(pid, 0) + qty
        self.show_cart()

    # ================= Keranjang =================
    @staticmethod
    def find(pid):
        return next(p for p in PRODUCTS if p["id"] == pid)

    def subtotal(self):
        return sum(final_price(self.find(pid)) * q for pid, q in self.cart.items())

    def show_cart(self):
        self.refresh_header()
        self.body.clear()
        root = self.body.inner
        self.heading("Keranjang Belanja", f"{sum(self.cart.values())} barang")

        if not self.cart:
            tk.Label(root, text="Keranjang kamu masih kosong.", bg=LIGHT, fg=GRAY, font=(FONT, 12)).pack(pady=40)
            tk.Button(root, text="Mulai Belanja", bg=BLUE, fg=WHITE, relief="flat", font=(FONT, 11, "bold"),
                      padx=20, pady=6, command=self.show_home).pack()
            return

        wrap = tk.Frame(root, bg=LIGHT)
        wrap.pack(fill="x", padx=20, pady=10)
        left = tk.Frame(wrap, bg=LIGHT)
        left.pack(side="left", fill="both", expand=True)
        for pid, q in list(self.cart.items()):
            p = self.find(pid)
            r = tk.Frame(left, bg=WHITE, highlightbackground=BORDER, highlightthickness=1)
            r.pack(fill="x", pady=5)
            self.cover(r, p, "thumb").pack(side="left", padx=10, pady=10)
            mid = tk.Frame(r, bg=WHITE)
            mid.pack(side="left", fill="x", expand=True)
            tk.Label(mid, text=p["title"], bg=WHITE, font=(FONT, 11, "bold"), anchor="w").pack(fill="x")
            tk.Label(mid, text=p["author"], bg=WHITE, fg=GRAY, anchor="w").pack(fill="x")
            tk.Label(mid, text=rp(final_price(p)), bg=WHITE, fg=BLUE, font=(FONT, 11, "bold"),
                     anchor="w").pack(fill="x")
            ctl = tk.Frame(r, bg=WHITE)
            ctl.pack(side="right", padx=15)
            tk.Button(ctl, text="−", width=3, command=lambda i=pid: self.change_qty(i, -1)).pack(side="left")
            tk.Label(ctl, text=str(q), width=4, bg=WHITE, font=(FONT, 11)).pack(side="left")
            tk.Button(ctl, text="+", width=3, command=lambda i=pid: self.change_qty(i, 1)).pack(side="left")
            tk.Button(ctl, text="Hapus", fg=RED, relief="flat", bg=WHITE, cursor="hand2",
                      command=lambda i=pid: self.change_qty(i, -999)).pack(side="left", padx=8)

        self.summary_box(wrap, "Lanjut ke Checkout", self.show_checkout)

    def change_qty(self, pid, d):
        self.cart[pid] = self.cart.get(pid, 0) + d
        if self.cart[pid] <= 0:
            del self.cart[pid]
        self.show_cart()

    def summary_box(self, parent, btn_text, cmd, shipping=0):
        s = tk.Frame(parent, bg=WHITE, highlightbackground=BORDER, highlightthickness=1)
        s.pack(side="right", anchor="n", padx=(15, 0), ipadx=10, ipady=5)
        tk.Label(s, text="Ringkasan Belanja", bg=WHITE, font=(FONT, 12, "bold")).pack(anchor="w", padx=12, pady=8)
        sub = self.subtotal()
        disc = int(sub * 0.10) if self.voucher == "GRAMEDIA10" else 0
        free = self.voucher == "ONGKIRGRATIS" or (sub >= 150000 and shipping == SHIPPING["Reguler (3-5 hari)"])
        ship = 0 if free else shipping
        total = sub - disc + ship
        rows = [("Subtotal", rp(sub))]
        if disc:
            rows.append(("Diskon voucher", "-" + rp(disc)))
        if shipping:
            rows.append(("Ongkos kirim", "GRATIS" if ship == 0 else rp(ship)))
        for k, v in rows:
            r = tk.Frame(s, bg=WHITE)
            r.pack(fill="x", padx=12, pady=1)
            tk.Label(r, text=k, bg=WHITE, fg=GRAY, width=16, anchor="w").pack(side="left")
            tk.Label(r, text=v, bg=WHITE, anchor="e", width=14).pack(side="right")
        tk.Frame(s, height=1, bg=BORDER).pack(fill="x", padx=12, pady=6)
        r = tk.Frame(s, bg=WHITE)
        r.pack(fill="x", padx=12)
        tk.Label(r, text="Total", bg=WHITE, font=(FONT, 11, "bold"), width=12, anchor="w").pack(side="left")
        tk.Label(r, text=rp(total), bg=WHITE, fg=BLUE, font=(FONT, 13, "bold")).pack(side="right")
        tk.Button(s, text=btn_text, bg=ORANGE, fg=WHITE, relief="flat", font=(FONT, 11, "bold"), pady=7,
                  cursor="hand2", command=cmd).pack(fill="x", padx=12, pady=12)
        self.last_total = total

    # ================= Checkout =================
    def show_checkout(self):
        if not self.cart:
            return self.show_cart()
        self.refresh_header()
        self.body.clear()
        root = self.body.inner
        self.heading("Checkout", "Lengkapi alamat, pengiriman, dan metode pembayaran")

        wrap = tk.Frame(root, bg=LIGHT)
        wrap.pack(fill="x", padx=20, pady=10)
        form = tk.Frame(wrap, bg=LIGHT)
        form.pack(side="left", fill="both", expand=True)

        a = self.section(form, "1. Alamat Pengiriman")
        self.f_name = tk.StringVar(value=self.user["name"])
        self.f_phone, self.f_addr, self.f_city = tk.StringVar(), tk.StringVar(), tk.StringVar(value="Medan")
        for lbl, var in [("Nama Penerima", self.f_name), ("No. Telepon", self.f_phone),
                         ("Alamat Lengkap", self.f_addr), ("Kota", self.f_city)]:
            r = tk.Frame(a, bg=WHITE)
            r.pack(fill="x", padx=12, pady=3)
            tk.Label(r, text=lbl, width=16, anchor="w", bg=WHITE).pack(side="left")
            tk.Entry(r, textvariable=var, font=(FONT, 10)).pack(side="left", fill="x", expand=True, ipady=3)

        s = self.section(form, "2. Metode Pengiriman")
        self.f_ship = tk.StringVar(value=list(SHIPPING)[0])
        for k, v in SHIPPING.items():
            tk.Radiobutton(s, text=f"{k} - {rp(v)}", variable=self.f_ship, value=k, bg=WHITE, anchor="w",
                           activebackground=WHITE, command=self.refresh_summary).pack(fill="x", padx=12)

        pm = self.section(form, "3. Metode Pembayaran")
        self.f_pay = tk.StringVar(value=PAYMENTS[0])
        for m in PAYMENTS:
            tk.Radiobutton(pm, text=m, variable=self.f_pay, value=m, bg=WHITE, anchor="w",
                           activebackground=WHITE).pack(fill="x", padx=12)

        v = self.section(form, "4. Kode Voucher")
        vr = tk.Frame(v, bg=WHITE)
        vr.pack(fill="x", padx=12, pady=4)
        self.f_voucher = tk.StringVar(value=self.voucher or "")
        tk.Entry(vr, textvariable=self.f_voucher, font=(FONT, 10)).pack(side="left", ipady=3)
        tk.Button(vr, text="Pakai", bg=BLUE, fg=WHITE, relief="flat", padx=12,
                  command=self.apply_voucher).pack(side="left", padx=8)

        self.sum_holder = tk.Frame(wrap, bg=LIGHT)
        self.sum_holder.pack(side="right", anchor="n")
        self.refresh_summary()

    def refresh_summary(self):
        for w in self.sum_holder.winfo_children():
            w.destroy()
        self.summary_box(self.sum_holder, "Bayar Sekarang", self.place_order, shipping=SHIPPING[self.f_ship.get()])

    def section(self, parent, title):
        f = tk.Frame(parent, bg=WHITE, highlightbackground=BORDER, highlightthickness=1)
        f.pack(fill="x", pady=6)
        tk.Label(f, text=title, bg=WHITE, font=(FONT, 11, "bold"), anchor="w").pack(fill="x", padx=12, pady=(8, 4))
        return f

    def apply_voucher(self):
        code = self.f_voucher.get().strip().upper()
        if code in ("GRAMEDIA10", "ONGKIRGRATIS"):
            self.voucher = code
            messagebox.showinfo("Voucher", f"Voucher {code} berhasil dipakai.")
        else:
            self.voucher = None
            if code:
                messagebox.showwarning("Voucher", "Kode voucher tidak valid.")
        self.refresh_summary()

    def place_order(self):
        if not self.f_name.get().strip() or not self.f_addr.get().strip():
            return messagebox.showwarning("Checkout", "Nama dan alamat wajib diisi.")
        if not re.match(r"^(\+62|62|0)8\d{7,12}$", self.f_phone.get().strip()):
            return messagebox.showwarning("Checkout", "Nomor telepon tidak valid (contoh: 081234567890).")
        order = dict(
            no="GM" + str(random.randint(10**9, 10**10 - 1)),
            total=self.last_total, pay=self.f_pay.get(), ship=self.f_ship.get(),
            name=self.f_name.get(), addr=f"{self.f_addr.get()}, {self.f_city.get()}",
            items=[(self.find(i)["title"], q) for i, q in self.cart.items()],
        )
        self.cart.clear()
        self.voucher = None
        self.show_success(order)

    # ================= Pesanan Berhasil =================
    def show_success(self, o):
        self.refresh_header()
        self.body.clear()
        box = tk.Frame(self.body.inner, bg=WHITE, highlightbackground=BORDER, highlightthickness=1)
        box.pack(pady=30, ipadx=40, ipady=15)
        tk.Label(box, text="✔", bg=WHITE, fg=GREEN, font=(FONT, 40, "bold")).pack(pady=(10, 0))
        tk.Label(box, text="Pesanan Berhasil Dibuat!", bg=WHITE, font=(FONT, 18, "bold")).pack()
        tk.Label(box, text=f"No. Pesanan: {o['no']}", bg=WHITE, fg=BLUE, font=(FONT, 12, "bold")).pack(pady=5)

        va = "".join(random.choice("0123456789") for _ in range(14))
        inst = {"QRIS": "Scan kode QR yang dikirim ke email kamu.",
                "Indomaret": f"Tunjukkan kode bayar {va[:10]} ke kasir Indomaret."}.get(
            o["pay"], f"Nomor pembayaran ({o['pay']}): {va}")
        lines = [f"Total Pembayaran: {rp(o['total'])}", inst, "Bayar sebelum 24 jam agar pesanan tidak dibatalkan.", "",
                 f"Penerima : {o['name']}", f"Alamat   : {o['addr']}", f"Kurir    : {o['ship']}", "", "Barang:"]
        lines += [f"  • {t} x{q}" for t, q in o["items"]]
        tk.Label(box, text="\n".join(lines), bg=WHITE, justify="left", font=(FONT, 10)).pack(padx=30, pady=10)
        tk.Button(box, text="Lanjut Belanja", bg=BLUE, fg=WHITE, relief="flat", font=(FONT, 11, "bold"),
                  padx=25, pady=6, command=self.reset_home, cursor="hand2").pack(pady=10)


if __name__ == "__main__":
    GramediaApp().mainloop()
