"""Kasir UMKM Angkringan Kopi. Jalankan: python kasir_angkringan.py (Python 3.8+)"""
import base64, csv, hashlib, hmac, os, sqlite3, webbrowser
import tkinter as tk
from datetime import datetime, timedelta
from html import escape
from pathlib import Path
from tkinter import ttk, messagebox, filedialog

BLUE, DARK, SOFT, WHITE = "#0000ff", "#00006b", "#eef0ff", "#ffffff"
TEXT, MUTED, RED = "#16163a", "#6b6b8a", "#d92d3a"
BASE = Path(__file__).resolve().parent
F = "Segoe UI"
ORANGE, GREEN, PINK, PURPLE, CYAN = "#ff7a00", "#00a86b", "#e6296f", "#7b2ff7", "#0091c7"
COLORS = [BLUE, ORANGE, GREEN, PINK, PURPLE, CYAN]
CATEGORY = {"Kopi": "#8a4b20", "Minuman": CYAN, "Makanan": GREEN, "Sate": PINK, "Camilan": ORANGE}


def rp(n):
    return "Rp " + f"{int(n):,}".replace(",", ".")


class Database:
    def __init__(self):
        self.con = sqlite3.connect(BASE / "angkringan.db")
        self.con.executescript("""
        CREATE TABLE IF NOT EXISTS users(username TEXT PRIMARY KEY, name TEXT, salt BLOB, hash BLOB, role TEXT);
        CREATE TABLE IF NOT EXISTS products(code TEXT PRIMARY KEY, name TEXT, category TEXT,
            price INTEGER, stock INTEGER, active INTEGER DEFAULT 1);
        CREATE TABLE IF NOT EXISTS sales(inv TEXT PRIMARY KEY, time TEXT, cashier TEXT, method TEXT,
            subtotal INTEGER, discount INTEGER, total INTEGER, paid INTEGER);
        CREATE TABLE IF NOT EXISTS items(inv TEXT, code TEXT, name TEXT, price INTEGER, qty INTEGER);
        CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
        """)
        self.con.executescript("""
        CREATE TABLE IF NOT EXISTS expenses(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL, category TEXT NOT NULL, description TEXT,
            amount INTEGER NOT NULL, cashier TEXT
        );
        CREATE TABLE IF NOT EXISTS purchases(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL, code TEXT NOT NULL, product TEXT NOT NULL,
            qty INTEGER NOT NULL, cost INTEGER NOT NULL, supplier TEXT
        );
        CREATE TABLE IF NOT EXISTS customers(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL, phone TEXT, address TEXT
        );
        """)
        if not self.all("SELECT 1 FROM products"):
            menu = [("Kopi Hitam", "Kopi", 5000), ("Kopi Susu", "Kopi", 8000), ("Kopi Joss", "Kopi", 7000),
                    ("Es Teh Manis", "Minuman", 4000), ("Wedang Jahe", "Minuman", 6000),
                    ("Nasi Kucing", "Makanan", 3000), ("Sate Usus", "Sate", 2500),
                    ("Sate Telur Puyuh", "Sate", 4000), ("Gorengan", "Camilan", 1500)]
            with self.con:
                for i, (n, c, p) in enumerate(menu, 1):
                    self.con.execute("INSERT INTO products VALUES(?,?,?,?,?,1)", (f"899{i:04d}", n, c, p, 50))
        # Menu tambahan dimasukkan tanpa menimpa harga, stok, atau transaksi lama.
        tambahan = [
            ("8990010", "Es Kopi Susu", "Kopi", 10000, 50),
            ("8990011", "Mie Goreng Jawa", "Makanan", 12000, 40),
            ("8990012", "Tempe Mendoan", "Camilan", 2500, 50),
            ("8990013", "Tahu Isi", "Camilan", 2500, 50),
            ("8990014", "Pisang Goreng", "Camilan", 3000, 50),
            ("8990015", "Susu Jahe", "Minuman", 8000, 40),
        ]
        with self.con:
            self.con.executemany(
                "INSERT OR IGNORE INTO products(code,name,category,price,stock,active) VALUES(?,?,?,?,?,1)",
                tambahan)

    def all(self, sql, args=()):
        return self.con.execute(sql, args).fetchall()

    def run(self, sql, args=()):
        with self.con:
            self.con.execute(sql, args)

    def setting(self, key, default=""):
        row = self.all("SELECT value FROM settings WHERE key=?", (key,))
        return row[0][0] if row else default


class Auth:
    def __init__(self, db):
        self.db = db

    def _hash(self, password, salt):
        return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200_000)

    def register(self, name, user, password):
        if not name or len(user) < 3 or len(password) < 6:
            raise ValueError("Isi nama, username minimal 3 huruf, password minimal 6 karakter.")
        if self.db.all("SELECT 1 FROM users WHERE username=?", (user,)):
            raise ValueError("Username sudah dipakai.")
        role = "kasir" if self.db.all("SELECT 1 FROM users") else "admin"
        salt = os.urandom(16)
        self.db.run("INSERT INTO users VALUES(?,?,?,?,?)", (user, name, salt, self._hash(password, salt), role))

    def login(self, user, password):
        row = self.db.all("SELECT name,salt,hash,role FROM users WHERE username=?", (user,))
        if row and hmac.compare_digest(self._hash(password, row[0][1]), row[0][2]):
            return {"name": row[0][0], "role": row[0][3]}


class Barcode:
    """Code 39 (angka), bisa dibaca scanner barcode umum."""
    P = dict(zip("0123456789*", ("nnnwwnwnn wnnwnnnnw nnwwnnnnw wnwwnnnnn nnnwwnnnw wnnwwnnnn "
                                 "nnwwwnnnn nnnwnnwnw wnnwnnwnn nnwwnnwnn nwnnwnwnn").split()))

    @classmethod
    def svg(cls, code, height=50):
        x, bars = 10, ""
        for ch in f"*{code}*":
            for i, w in enumerate(cls.P[ch]):
                width = 3 if w == "w" else 1
                if i % 2 == 0:
                    bars += f'<rect x="{x}" width="{width}" height="{height}"/>'
                x += width
            x += 1
        return (f'<svg viewBox="0 0 {x+10} {height}" width="100%" height="{height}" '
                f'preserveAspectRatio="none">{bars}</svg><div>{code}</div>')


class Receipt:
    def __init__(self, db):
        self.db = db

    def _open(self, filename, body, width):
        folder = BASE / "resi"
        folder.mkdir(exist_ok=True)
        path = folder / filename
        path.write_text(f"""<!doctype html><meta charset="utf-8"><style>
body{{font:12px monospace;width:{width};margin:auto;text-align:center}}
table{{width:100%;border-collapse:collapse}}td{{text-align:left;padding:2px 0}}td+td{{text-align:right}}
hr{{border:0;border-top:1px dashed #000}}</style>{body}<script>onload=()=>print()</script>""",
                        encoding="utf-8")
        webbrowser.open(path.as_uri())

    def sale(self, inv):
        _, time, cashier, method, sub, disc, total, paid = self.db.all("SELECT * FROM sales WHERE inv=?", (inv,))[0]
        logo = self.db.setting("logo")
        img = ""
        if logo and Path(logo).is_file():
            data = base64.b64encode(Path(logo).read_bytes()).decode()
            img = f'<img src="data:image/png;base64,{data}" width="80">'
        rows = "".join(f"<tr><td>{escape(n)}<br>{q} x {rp(p)}</td><td>{rp(p*q)}</td></tr>"
                       for n, p, q in self.db.all("SELECT name,price,qty FROM items WHERE inv=?", (inv,)))
        sums = "".join(f"<tr><td>{a}</td><td>{rp(b)}</td></tr>" for a, b in
                       [("Subtotal", sub), ("Diskon", disc), ("Total", total), ("Bayar", paid), ("Kembali", paid - total)])
        s = lambda k, d="": escape(self.db.setting(k, d))
        self._open(f"{inv}.html", f"""{img}<h2>{s('store', 'Angkringan Kopi')}</h2>
<div>{s('address')}<br>{s('phone')}</div><hr><div>{time}<br>Kasir: {escape(cashier)} ({method})</div><hr>
<table>{rows}</table><hr><table>{sums}</table><hr>{Barcode.svg(inv)}
<p>{s('footer', 'Matur nuwun, sampai jumpa lagi!')}</p>""", "58mm")

    def label(self, code, name, price):
        one = f"<div style='padding:8px;border:1px dashed'>{escape(name)}<br>{rp(price)}{Barcode.svg(code)}</div>"
        self._open(f"label_{code}.html", one * 8, "70mm")


def mix(a, b, t):
    return "#" + "".join(f"{int(int(a[i:i+2], 16) * (1 - t) + int(b[i:i+2], 16) * t):02x}" for i in (1, 3, 5))


def rounded(c, x1, y1, x2, y2, color, r=18):
    pts = [x1+r, y1, x1+r, y1, x2-r, y1, x2-r, y1, x2, y1, x2, y1+r, x2, y1+r, x2, y2-r, x2, y2-r, x2, y2,
           x2-r, y2, x2-r, y2, x1+r, y2, x1+r, y2, x1, y2, x1, y2-r, x1, y2-r, x1, y1+r, x1, y1+r, x1, y1]
    return c.create_polygon(pts, smooth=True, fill=color, outline="")


def gradient(c, width, height, a, b):
    for x in range(0, width, 4):
        c.create_rectangle(x, 0, x + 4, height, fill=mix(a, b, x / max(width, 1)), width=0)


def button(parent, text, command, bg=BLUE, fg=WHITE, **kw):
    b = tk.Label(parent, text=text, bg=bg, fg=fg, font=(F, 10, "bold"), padx=14, pady=9, cursor="hand2", **kw)
    b.bind("<Button-1>", lambda e: command())

    def enter(e):
        b.base = b["bg"]
        b.hover = mix(b.base, "#8c8cff", 0.3)
        b.config(bg=b.hover)

    def leave(e):
        if b["bg"] == getattr(b, "hover", None):
            b.config(bg=b.base)
    b.bind("<Enter>", enter)
    b.bind("<Leave>", leave)
    return b


def field(parent, label, value="", show=""):
    tk.Label(parent, text=label, bg=parent["bg"], fg=MUTED, font=(F, 9)).pack(anchor="w", pady=(8, 2))
    e = tk.Entry(parent, font=(F, 11), show=show, relief="flat", bg=SOFT, fg=TEXT, insertbackground=BLUE,
                 highlightthickness=1, highlightcolor=BLUE, highlightbackground=SOFT)
    e.insert(0, value)
    e.pack(fill="x", ipady=6)
    return e


def table(parent, columns):
    t = ttk.Treeview(parent, columns=columns, show="headings", height=6)
    for c in columns:
        t.heading(c, text=c)
        t.column(c, width=90, anchor="w")
    t.pack(fill="both", expand=True, pady=8)
    t.tag_configure("odd", background=SOFT)

    def stripe(*_):
        for i, row in enumerate(t.get_children()):
            t.item(row, tags=("odd",) if i % 2 else ())
    t.bind("<Expose>", stripe, add="+")
    return t


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.db = Database()
        self.auth, self.receipt = Auth(self.db), Receipt(self.db)
        self.user, self.cart = None, {}
        self.title("Kasir Angkringan Kopi")
        self.geometry("1200x720")
        self.minsize(1050, 650)
        try:
            self.state("zoomed")
        except tk.TclError:
            pass
        st = ttk.Style(self)
        st.theme_use("clam")
        st.configure("Treeview", rowheight=28, font=(F, 10), borderwidth=0)
        st.configure("Treeview.Heading", background=BLUE, foreground=WHITE, font=(F, 10, "bold"), relief="flat")
        st.map("Treeview", background=[("selected", BLUE)], foreground=[("selected", WHITE)])
        self.show_auth()

    def clear(self, widget):
        for child in widget.winfo_children():
            child.destroy()

    def logo(self, parent, size=80):
        path = self.db.setting("logo")
        if path and Path(path).is_file():
            try:
                img = tk.PhotoImage(file=path)
                img = img.subsample(max(1, -(-max(img.width(), img.height()) // size)))
                lbl = tk.Label(parent, image=img, bg=parent["bg"])
                lbl.image = img
                return lbl
            except tk.TclError:
                pass
        c = tk.Canvas(parent, width=size, height=size, bg=parent["bg"], highlightthickness=0)
        c.create_oval(2, 2, 98, 98, fill=WHITE, outline=BLUE, width=3)
        c.create_arc(55, 45, 80, 70, start=-90, extent=180, style="arc", outline=BLUE, width=5)
        c.create_polygon(25, 42, 66, 42, 60, 76, 31, 76, fill=BLUE)
        for x in (35, 46, 57):
            c.create_line(x, 36, x - 5, 28, x, 18, smooth=True, fill=BLUE, width=3)
        c.scale("all", 0, 0, size / 100, size / 100)
        return c

    def product_card(self, parent, name, price, stock, kind, command):
        color = CATEGORY.get(kind, PURPLE)
        photo_map = {
            "Kopi Susu": "kopi_susu.png", "Es Kopi Susu": "kopi_susu.png",
            "Kopi Hitam": "kopi_hitam.png", "Kopi Joss": "kopi_hitam.png",
            "Nasi Kucing": "nasi_kucing.png", "Sate Usus": "sate_usus.png",
            "Sate Telur Puyuh": "sate_telur_puyuh.png", "Gorengan": "gorengan.png",
            "Tempe Mendoan": "gorengan.png", "Tahu Isi": "gorengan.png",
            "Pisang Goreng": "gorengan.png", "Mie Goreng Jawa": "mie_goreng_jawa.png",
            "Wedang Jahe": "wedang_jahe.png", "Susu Jahe": "wedang_jahe.png",
        }
        c = tk.Canvas(parent, width=140, height=184, bg=WHITE, highlightthickness=0, cursor="hand2")
        rounded(c, 4, 5, 137, 181, "#d9dbf0")
        back = rounded(c, 1, 1, 133, 177, mix(color, WHITE, 0.88))
        photo_file = BASE / "produk" / photo_map.get(name, "")
        photo = None
        if photo_file.is_file():
            try:
                if not hasattr(self, "_product_images"):
                    self._product_images = {}
                photo = self._product_images.get(str(photo_file))
                if photo is None:
                    photo = tk.PhotoImage(file=str(photo_file))
                    self._product_images[str(photo_file)] = photo
                c.create_image(67, 65, image=photo)
            except tk.TclError:
                photo = None
        if photo is None:
            icon = {"Kopi": "☕", "Minuman": "🥤", "Makanan": "🍚", "Sate": "🍢", "Camilan": "🍘"}.get(kind, "🍽")
            c.create_text(67, 55, text=icon, fill=color, font=(F, 27))
        c.create_text(67, 132, text=name[:20], fill=TEXT, font=(F, 9, "bold"))
        c.create_text(67, 151, text=rp(price), fill=color, font=(F, 11, "bold"))
        c.create_text(67, 167, text=f"Stok {stock}", fill=MUTED, font=(F, 8))
        c.bind("<Button-1>", lambda e: command())
        c.bind("<Enter>", lambda e: c.itemconfig(back, fill=mix(color, WHITE, 0.7)))
        c.bind("<Leave>", lambda e: c.itemconfig(back, fill=mix(color, WHITE, 0.88)))
        return c

    # ---------- Login & Register ----------
    def show_auth(self, register=False):
        self.clear(self)
        self.unbind("<Return>")
        left = tk.Canvas(self, bg=BLUE, highlightthickness=0)

        def decorate(e):
            left.delete("all")
            for x, y, r, color in [(0, 0, 170, PURPLE), (e.width, e.height, 210, PINK),
                                   (e.width, 40, 80, CYAN), (30, e.height - 40, 100, "#3a3aff")]:
                left.create_oval(x - r, y - r, x + r, y + r, fill=color, width=0)
        left.bind("<Configure>", decorate)
        left.place(relwidth=0.45, relheight=1)
        hero = tk.Frame(left, bg=BLUE)
        hero.place(relx=0.5, rely=0.5, anchor="center")
        self.logo(hero, 140).pack()
        tk.Label(hero, text=self.db.setting("store", "Angkringan Kopi"), bg=BLUE, fg=WHITE,
                 font=(F, 26, "bold")).pack(pady=12)
        tk.Label(hero, text="Seduh hangat, catat cepat.", bg=BLUE, fg=SOFT, font=(F, 12)).pack()
        right = tk.Frame(self, bg=WHITE)
        right.place(relx=0.45, relwidth=0.55, relheight=1)
        box = tk.Frame(right, bg=WHITE)
        box.place(relx=0.5, rely=0.5, anchor="center", width=340)
        tk.Label(box, text="Buat akun" if register else "Masuk ke kasir", bg=WHITE, fg=TEXT,
                 font=(F, 22, "bold")).pack(anchor="w")
        name = field(box, "Nama lengkap") if register else None
        user = field(box, "Username")
        pw = field(box, "Password", show="•")

        def submit(event=None):
            u, p = user.get().strip().lower(), pw.get()
            if register:
                try:
                    self.auth.register(name.get().strip(), u, p)
                except ValueError as err:
                    return messagebox.showwarning("Daftar gagal", str(err))
                messagebox.showinfo("Berhasil", "Akun dibuat. Silakan masuk.")
                return self.show_auth()
            self.user = self.auth.login(u, p)
            if not self.user:
                return messagebox.showerror("Gagal masuk", "Username atau password salah.")
            self.show_main()

        button(box, "Daftar" if register else "Masuk", submit).pack(fill="x", pady=(18, 8))
        button(box, "Sudah punya akun? Masuk" if register else "Belum punya akun? Daftar",
               lambda: self.show_auth(not register), WHITE, BLUE).pack()
        self.bind("<Return>", submit)
        (name or user).focus()

    # ---------- Kerangka utama ----------
    def show_main(self):
        self.clear(self)
        self.unbind("<Return>")
        side = tk.Frame(self, bg=DARK, width=210)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        self.logo(side, 80).pack(pady=(20, 6))
        tk.Label(side, text=f"{self.user['name']}\n{self.user['role'].title()}", bg=DARK, fg=WHITE,
                 font=(F, 10)).pack(pady=(0, 16))
        self.nav = {}
        pages = [
            ("Dashboard", self.page_dashboard),
            ("Kasir", self.page_cashier),
            ("Riwayat", self.page_history),
            ("Keuangan", self.page_finance),
            ("Pengeluaran", self.page_expenses),
            ("Stok Masuk", self.page_purchases),
            ("Pelanggan", self.page_customers),
        ]
        if self.user["role"] == "admin":
            pages += [("Produk", self.page_products), ("Pengaturan", self.page_settings)]
        for title, page in pages:
            self.nav[title] = button(side, title, lambda t=title, p=page: self.open_page(t, p), DARK, anchor="w")
            icons = {
                "Dashboard": "🏠", "Kasir": "🛒", "Riwayat": "🧾",
                "Keuangan": "💰", "Pengeluaran": "💸", "Stok Masuk": "📦",
                "Pelanggan": "👥", "Produk": "☕", "Pengaturan": "⚙"
            }
            self.nav[title].config(text=f"{icons[title]}   {title}", pady=12)
            self.nav[title].pack(fill="x", padx=12, pady=3)
            tk.Frame(self.nav[title], bg=COLORS[len(self.nav) % 6], width=5).place(x=0, rely=0.2, relheight=0.6)
        button(side, "Keluar", self.logout, DARK).pack(side="bottom", fill="x", padx=12, pady=16)
        self.body = tk.Frame(self, bg=WHITE, padx=24, pady=18)
        self.body.pack(side="left", fill="both", expand=True)
        self.open_page("Dashboard", self.page_dashboard)

    def open_page(self, title, page):
        for name, b in self.nav.items():
            b.config(bg=BLUE if name == title else DARK)
        self.clear(self.body)
        head = tk.Canvas(self.body, height=66, bg=WHITE, highlightthickness=0)
        head.pack(fill="x", pady=(0, 12))

        def paint(event):
            head.delete("all")
            gradient(head, event.width, 66, BLUE, PURPLE)
            head.create_oval(event.width - 230, -50, event.width - 110, 70, fill=mix(PURPLE, PINK, 0.4), width=0)
            head.create_text(20, 24, text=title, anchor="w", fill=WHITE, font=(F, 18, "bold"))
            head.create_text(20, 50, text=f"Halo, {self.user['name']}. Sugeng rawuh!", anchor="w",
                             fill=WHITE, font=(F, 9))
            head.create_text(event.width - 18, 33, text=datetime.now().strftime("📅 %d/%m/%Y"), anchor="e",
                             fill=WHITE, font=(F, 11, "bold"))
        head.bind("<Configure>", paint)
        page()

    def logout(self):
        if messagebox.askyesno("Keluar", "Keluar dari akun ini?"):
            self.user, self.cart = None, {}
            self.show_auth()

    # ---------- Dashboard ----------
    def page_dashboard(self):
        today = datetime.now().strftime("%Y-%m-%d")
        count, income = self.db.all("SELECT COUNT(*),COALESCE(SUM(total),0) FROM sales WHERE time LIKE ?", (today + "%",))[0]
        low = self.db.all("SELECT name,stock FROM products WHERE active=1 AND stock<=10 ORDER BY stock")
        menus = self.db.all("SELECT COUNT(*) FROM products WHERE active=1")[0][0]

        hero = tk.Canvas(self.body, height=112, bg=WHITE, highlightthickness=0)
        hero.pack(fill="x")
        data = [("💰", "Omzet hari ini", rp(income), BLUE, PURPLE), ("🧾", "Transaksi", count, "#007a55", GREEN),
                ("☕", "Jumlah menu", menus, PURPLE, PINK), ("📦", "Stok menipis", len(low), "#e0480b", ORANGE)]

        def cards(event):
            hero.delete("all")
            w = (event.width - 36) / 4
            for i, (icon, label, value, c1, c2) in enumerate(data):
                x = i * (w + 12)
                rounded(hero, x + 3, 8, x + w, 110, "#d9dbf0")
                rounded(hero, x, 2, x + w - 3, 104, c1)
                hero.create_oval(x + w - 82, 16, x + w - 14, 84, fill=c2, width=0)
                hero.create_text(x + w - 48, 50, text=icon, fill=WHITE, font=(F, 24))
                hero.create_text(x + 16, 30, text=label, anchor="w", fill=WHITE, font=(F, 10))
                hero.create_text(x + 16, 68, text=value, anchor="w", fill=WHITE, font=(F, 18, "bold"))
        hero.bind("<Configure>", cards)

        charts = tk.Frame(self.body, bg=WHITE)
        charts.pack(fill="x", pady=10)
        pie = tk.Canvas(charts, width=300, height=200, bg="#fff6ec", highlightthickness=0)
        pie.pack(side="right", padx=(10, 0))
        bar = tk.Canvas(charts, width=100, height=200, bg=SOFT, highlightthickness=0)
        bar.pack(side="left", fill="x", expand=True)

        days = [datetime.now() - timedelta(days=i) for i in range(6, -1, -1)]
        values = [self.db.all("SELECT COALESCE(SUM(total),0) FROM sales WHERE time LIKE ?",
                              (d.strftime("%Y-%m-%d") + "%",))[0][0] for d in days]
        top = max(values) or 1

        def draw(event):
            bar.delete("all")
            bar.create_text(12, 15, text="Omzet 7 hari terakhir", anchor="w", fill=DARK, font=(F, 11, "bold"))
            step = (event.width - 20) / 7
            for i, (d, v) in enumerate(zip(days, values)):
                x, y = 10 + i * step + step / 2, 170 - 115 * v / top
                bar.create_rectangle(x - step * 0.3, y - 4, x + step * 0.3, 170, fill=(COLORS + [BLUE])[i], width=0)
                bar.create_text(x, y - 14, text=rp(v), fill=TEXT, font=(F, 8))
                bar.create_text(x, 185, text=d.strftime("%d/%m"), fill=TEXT, font=(F, 9))
        bar.bind("<Configure>", draw)

        pie.create_text(12, 15, text="Terjual per kategori", anchor="w", fill=DARK, font=(F, 11, "bold"))
        sold = self.db.all("SELECT p.category,SUM(i.qty) FROM items i JOIN products p ON p.code=i.code "
                           "GROUP BY p.category ORDER BY SUM(i.qty) DESC")
        total, start = sum(q for _, q in sold), 90
        if not total:
            pie.create_text(150, 110, text="Belum ada penjualan.\nMulai dari tombol Transaksi baru.",
                            justify="center", fill=MUTED, font=(F, 10))
        for i, (name, qty) in enumerate(sold[:6]):
            color = CATEGORY.get(name, PURPLE)
            extent = min(359.9, 360 * qty / total)
            pie.create_arc(15, 40, 145, 170, start=start, extent=extent, fill=color, outline=WHITE)
            start += extent
            pie.create_rectangle(165, 48 + i * 22, 177, 60 + i * 22, fill=color, width=0)
            pie.create_text(185, 54 + i * 22, text=f"{name} ({qty})", anchor="w", fill=TEXT, font=(F, 9))

        lower = tk.Frame(self.body, bg=WHITE)
        lower.pack(fill="both", expand=True)
        best = self.db.all("SELECT name,SUM(qty) FROM items GROUP BY code ORDER BY SUM(qty) DESC LIMIT 5")
        for cols, rows in [(("Menu terlaris", "Terjual"), best), (("Stok menipis", "Sisa"), low)]:
            frame = tk.Frame(lower, bg=WHITE)
            frame.pack(side="left", fill="both", expand=True, padx=(0, 10))
            t = table(frame, cols)
            for row in rows:
                t.insert("", "end", values=row)

    # ---------- Kasir ----------
    def page_cashier(self):
        right = tk.Frame(self.body, bg=SOFT, width=380, padx=14, pady=8)
        right.pack(side="right", fill="y", padx=(16, 0))
        right.pack_propagate(False)
        left = tk.Frame(self.body, bg=WHITE)
        left.pack(side="left", fill="both", expand=True)
        search = field(left, "Scan barcode (lalu Enter) atau ketik nama menu")
        grid = tk.Frame(left, bg=WHITE)
        grid.pack(fill="both", expand=True, pady=10)

        # panel bawah dipasang dulu agar tidak terpotong
        bottom = tk.Frame(right, bg=SOFT)
        bottom.pack(side="bottom", fill="x")
        cart = table(right, ("Menu", "Qty", "Jumlah"))
        discount = field(bottom, "Diskon (%)", "0")
        method = ttk.Combobox(bottom, values=["Tunai", "QRIS", "Transfer"], state="readonly")
        method.set("Tunai")
        method.pack(fill="x", pady=(8, 0))
        paid = field(bottom, "Uang diterima (khusus tunai)")
        total_label = tk.Label(bottom, bg=SOFT, fg=BLUE, font=(F, 20, "bold"))
        total_label.pack(pady=6)

        def amounts():
            sub = sum(self.products[c][1] * q for c, q in self.cart.items())
            try:
                pct = min(100, max(0, float(discount.get() or 0)))
            except ValueError:
                pct = 0
            disc = int(sub * pct / 100)
            return sub, disc, sub - disc

        def refresh(event=None):
            cart.delete(*cart.get_children())
            for c, q in self.cart.items():
                n, p, _ = self.products[c]
                cart.insert("", "end", iid=c, values=(n, q, rp(p * q)))
            total_label.config(text=rp(amounts()[2]))

        def change(code, step):
            qty = self.cart.get(code, 0) + step
            if qty > self.products[code][2]:
                return messagebox.showwarning("Stok", "Stok tidak cukup.")
            if qty > 0:
                self.cart[code] = qty
            else:
                self.cart.pop(code, None)
            refresh()

        def selected(step):
            for code in cart.selection():
                change(code, step)
                if code in self.cart:
                    cart.selection_set(code)

        def show_menu(event=None):
            self.clear(grid)
            kinds = dict(self.db.all("SELECT code,category FROM products"))
            key = search.get().lower()
            found = [c for c, v in self.products.items() if key in v[0].lower() or key in c]
            self.update_idletasks()
            cols = max(2, grid.winfo_width() // 148)
            for i, code in enumerate(found[:20]):
                n, p, s = self.products[code]
                self.product_card(grid, n, p, s, kinds[code], lambda c=code: change(c, 1)).grid(
                    row=i // cols, column=i % cols, padx=3, pady=3)

        def scan(event):
            code = search.get().strip()
            if code in self.products:
                search.delete(0, "end")
                change(code, 1)
                show_menu()
            elif code.isdigit():
                messagebox.showwarning("Barcode", "Barcode tidak ditemukan.")

        def load():
            self.products = {r[0]: r[1:] for r in self.db.all(
                "SELECT code,name,price,stock FROM products WHERE active=1 ORDER BY category,name")}
            self.cart = {c: min(q, self.products[c][2]) for c, q in self.cart.items()
                         if c in self.products and self.products[c][2] > 0}
            show_menu()
            refresh()

        def pay():
            if not self.cart:
                return messagebox.showwarning("Keranjang", "Keranjang masih kosong.")
            sub, disc, total = amounts()
            try:
                money = int(paid.get().replace(".", "")) if method.get() == "Tunai" else total
            except ValueError:
                return messagebox.showwarning("Pembayaran", "Isi uang diterima dengan angka.")
            if money < total:
                return messagebox.showwarning("Pembayaran", f"Uang kurang {rp(total - money)}")
            now = datetime.now()
            inv = now.strftime("%y%m%d%H%M%S%f")[:14]
            with self.db.con:  # semua tersimpan atau batal
                self.db.con.execute("INSERT INTO sales VALUES(?,?,?,?,?,?,?,?)", (
                    inv, now.strftime("%Y-%m-%d %H:%M:%S"), self.user["name"], method.get(), sub, disc, total, money))
                for c, q in self.cart.items():
                    n, p, _ = self.products[c]
                    self.db.con.execute("INSERT INTO items VALUES(?,?,?,?,?)", (inv, c, n, p, q))
                    self.db.con.execute("UPDATE products SET stock=stock-? WHERE code=?", (q, c))
            self.cart = {}
            for e in (paid, discount):
                e.delete(0, "end")
            discount.insert(0, "0")
            load()
            messagebox.showinfo("Lunas", f"Kembalian: {rp(money - total)}")
            self.receipt.sale(inv)

        row = tk.Frame(bottom, bg=SOFT)
        row.pack(fill="x")
        for text, step in [("+ 1", 1), ("- 1", -1), ("Hapus", -10**6)]:
            button(row, text, lambda s=step: selected(s), WHITE, BLUE).pack(side="left", expand=True, fill="x", padx=2)
        button(bottom, "Bayar dan cetak resi", pay).pack(fill="x", pady=8)
        search.bind("<KeyRelease>", show_menu)
        search.bind("<Return>", scan)
        discount.bind("<KeyRelease>", refresh)
        load()
        search.focus()

    # ---------- Riwayat ----------
    def page_history(self):
        t = table(self.body, ("No. resi", "Waktu", "Kasir", "Metode", "Total"))

        def load(key=""):
            t.delete(*t.get_children())
            for inv, time, who, how, total in self.db.all(
                    "SELECT inv,time,cashier,method,total FROM sales WHERE inv LIKE ? OR time LIKE ? ORDER BY time DESC",
                    (f"%{key}%", f"%{key}%")):
                t.insert("", "end", iid=inv, values=(inv, time, who, how, rp(total)))

        def reprint():
            if t.selection():
                self.receipt.sale(t.selection()[0])

        def export():
            path = filedialog.asksaveasfilename(defaultextension=".csv", initialfile="laporan_penjualan.csv")
            if path:
                with open(path, "w", newline="", encoding="utf-8-sig") as f:
                    w = csv.writer(f)
                    w.writerow(["Resi", "Waktu", "Kasir", "Metode", "Subtotal", "Diskon", "Total", "Bayar"])
                    w.writerows(self.db.all("SELECT * FROM sales ORDER BY time"))
                messagebox.showinfo("Laporan", "Laporan tersimpan.")

        search = field(self.body, "Cari: scan barcode resi atau ketik tanggal (2026-12-08)")
        search.bind("<KeyRelease>", lambda e: load(search.get().strip()))
        button(self.body, "Cetak ulang resi", reprint).pack(side="left", pady=10)
        button(self.body, "Ekspor laporan CSV", export, SOFT, BLUE).pack(side="left", padx=8)
        load()

    # ---------- Produk ----------
    def page_products(self):
        form = tk.Frame(self.body, bg=WHITE, width=280)
        form.pack(side="right", fill="y", padx=(16, 0))
        form.pack_propagate(False)
        entries = [field(form, x) for x in ("Kode barcode (angka)", "Nama menu", "Kategori", "Harga", "Stok")]
        t = table(self.body, ("Kode", "Nama", "Kategori", "Harga", "Stok"))

        def load():
            t.delete(*t.get_children())
            for r in self.db.all("SELECT code,name,category,price,stock FROM products WHERE active=1 ORDER BY name"):
                t.insert("", "end", iid=r[0], values=r)

        def pick(event):
            if t.selection():
                row = self.db.all("SELECT code,name,category,price,stock FROM products WHERE code=?", (t.selection()[0],))[0]
                for e, v in zip(entries, row):
                    e.delete(0, "end")
                    e.insert(0, v)

        def values():
            code, name, cat, price, stock = (e.get().strip() for e in entries)
            if not (code and set(code) <= set("0123456789") and name and price.isdecimal() and stock.isdecimal()):
                messagebox.showwarning("Produk", "Kode, harga, stok harus angka. Nama wajib diisi.")
                return None
            return code, name, cat, int(price), int(stock)

        def save():
            v = values()
            if v:
                self.db.run("INSERT OR REPLACE INTO products VALUES(?,?,?,?,?,1)", v)
                load()

        def delete():
            if t.selection() and messagebox.askyesno("Hapus", "Hapus menu terpilih?"):
                self.db.run("UPDATE products SET active=0 WHERE code=?", (t.selection()[0],))
                load()

        def label():
            v = values()
            if v:
                self.receipt.label(v[0], v[1], v[3])

        button(form, "Simpan menu", save).pack(fill="x", pady=(16, 6))
        button(form, "Cetak label barcode", label, SOFT, BLUE).pack(fill="x", pady=3)
        button(form, "Hapus menu", delete, SOFT, RED).pack(fill="x", pady=3)
        t.bind("<<TreeviewSelect>>", pick)
        load()

    # ---------- Pengaturan ----------
    def page_settings(self):
        box = tk.Frame(self.body, bg=WHITE)
        box.pack(anchor="w", fill="x")
        keys = [("store", "Nama usaha", "Angkringan Kopi"), ("address", "Alamat", ""), ("phone", "No. HP", ""),
                ("footer", "Pesan di bawah resi", "Matur nuwun, sampai jumpa lagi!"),
                ("logo", "File logo (PNG)", "")]
        entries = {k: field(box, label, self.db.setting(k, d)) for k, label, d in keys}

        def choose():
            path = filedialog.askopenfilename(filetypes=[("PNG", "*.png")])
            if path:
                entries["logo"].delete(0, "end")
                entries["logo"].insert(0, path)

        def save():
            for k, e in entries.items():
                self.db.run("INSERT OR REPLACE INTO settings VALUES(?,?)", (k, e.get().strip()))
            messagebox.showinfo("Pengaturan", "Pengaturan disimpan.")
            self.show_main()

        button(box, "Pilih logo", choose, SOFT, BLUE).pack(side="left", pady=14)
        button(box, "Simpan pengaturan", save).pack(side="left", padx=8)


    # ---------- Keuangan ----------
    def page_finance(self):
        today = datetime.now().strftime("%Y-%m-%d")
        month = datetime.now().strftime("%Y-%m")
        sales_today = self.db.all(
            "SELECT COALESCE(SUM(total),0), COUNT(*) FROM sales WHERE time LIKE ?",
            (today + "%",))[0]
        expense_today = self.db.all(
            "SELECT COALESCE(SUM(amount),0) FROM expenses WHERE date LIKE ?",
            (today + "%",))[0][0]
        sales_month = self.db.all(
            "SELECT COALESCE(SUM(total),0) FROM sales WHERE time LIKE ?",
            (month + "%",))[0][0]
        expense_month = self.db.all(
            "SELECT COALESCE(SUM(amount),0) FROM expenses WHERE date LIKE ?",
            (month + "%",))[0][0]

        summary = tk.Frame(self.body, bg=WHITE)
        summary.pack(fill="x", pady=8)
        cards = [
            ("Omzet hari ini", rp(sales_today[0]), BLUE),
            ("Pengeluaran hari ini", rp(expense_today), RED),
            ("Laba bersih hari ini*", rp(sales_today[0] - expense_today), GREEN),
            ("Transaksi hari ini", str(sales_today[1]), PURPLE),
        ]
        for title, value, color in cards:
            box = tk.Frame(summary, bg=color, padx=14, pady=12)
            box.pack(side="left", fill="both", expand=True, padx=4)
            tk.Label(box, text=title, bg=color, fg=WHITE, font=(F, 9)).pack(anchor="w")
            tk.Label(box, text=value, bg=color, fg=WHITE, font=(F, 15, "bold")).pack(anchor="w", pady=5)

        tk.Label(self.body, text=f"Ringkasan bulan {month}", bg=WHITE, fg=TEXT,
                 font=(F, 13, "bold")).pack(anchor="w", pady=(16, 4))
        month_box = tk.Frame(self.body, bg=SOFT, padx=14, pady=12)
        month_box.pack(fill="x")
        tk.Label(month_box, text=f"Total penjualan: {rp(sales_month)}     "
                 f"Total pengeluaran: {rp(expense_month)}     "
                 f"Selisih: {rp(sales_month-expense_month)}",
                 bg=SOFT, fg=TEXT, font=(F, 11, "bold")).pack(anchor="w")
        tk.Label(self.body, text="Metode pembayaran bulan ini", bg=WHITE, fg=TEXT,
                 font=(F, 11, "bold")).pack(anchor="w", pady=(14, 4))
        t = table(self.body, ("Metode", "Jumlah transaksi", "Total"))
        for method, count, total in self.db.all(
            "SELECT method,COUNT(*),COALESCE(SUM(total),0) FROM sales "
            "WHERE time LIKE ? GROUP BY method ORDER BY total DESC", (month + "%",)):
            t.insert("", "end", values=(method, count, rp(total)))
        tk.Label(self.body, text="*Selisih omzet dan pengeluaran tercatat, bukan laba akuntansi "
                 "(belum menghitung HPP, pajak, dan biaya lain yang belum dimasukkan).",
                 bg=WHITE, fg=MUTED, font=(F, 8)).pack(anchor="w", pady=8)

    # ---------- Pengeluaran ----------
    def page_expenses(self):
        form = tk.Frame(self.body, bg=SOFT, padx=12, pady=10)
        form.pack(side="right", fill="y", padx=(12, 0))
        tk.Label(form, text="Catat pengeluaran", bg=SOFT, fg=TEXT,
                 font=(F, 12, "bold")).pack(anchor="w")
        category = ttk.Combobox(form, values=[
            "Bahan baku", "Listrik/Air", "Sewa", "Gaji", "Transportasi",
            "Peralatan", "Kebersihan", "Lainnya"], state="readonly")
        category.set("Bahan baku")
        category.pack(fill="x", pady=(12, 4))
        desc = field(form, "Keterangan")
        amount = field(form, "Nominal (angka)")
        t = table(self.body, ("ID", "Tanggal", "Kategori", "Keterangan", "Nominal"))

        def load():
            t.delete(*t.get_children())
            for row in self.db.all(
                "SELECT id,date,category,description,amount FROM expenses ORDER BY date DESC,id DESC"):
                t.insert("", "end", iid=str(row[0]),
                         values=(row[0], row[1], row[2], row[3] or "-", rp(row[4])))

        def save():
            val = amount.get().strip().replace(".", "").replace(",", "")
            if not val.isdigit() or int(val) <= 0:
                return messagebox.showwarning("Pengeluaran", "Nominal harus angka lebih dari 0.")
            self.db.run("INSERT INTO expenses(date,category,description,amount,cashier) VALUES(?,?,?,?,?)",
                        (datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                         category.get(), desc.get().strip(), int(val), self.user["name"]))
            desc.delete(0, "end")
            amount.delete(0, "end")
            load()

        def delete():
            if not t.selection():
                return messagebox.showwarning("Pengeluaran", "Pilih data yang akan dihapus.")
            if messagebox.askyesno("Konfirmasi", "Hapus catatan pengeluaran terpilih?"):
                self.db.run("DELETE FROM expenses WHERE id=?", (int(t.selection()[0]),))
                load()

        button(form, "Simpan pengeluaran", save).pack(fill="x", pady=(12, 5))
        button(form, "Hapus catatan", delete, WHITE, RED).pack(fill="x")
        load()

    # ---------- Stok masuk / pembelian ----------
    def page_purchases(self):
        form = tk.Frame(self.body, bg=SOFT, padx=12, pady=10)
        form.pack(side="right", fill="y", padx=(12, 0))
        tk.Label(form, text="Tambah stok barang", bg=SOFT, fg=TEXT,
                 font=(F, 12, "bold")).pack(anchor="w")
        products = self.db.all("SELECT code,name FROM products WHERE active=1 ORDER BY name")
        product_map = {f"{code} - {name}": (code, name) for code, name in products}
        product = ttk.Combobox(form, values=list(product_map), state="readonly", width=28)
        if products:
            product.current(0)
        product.pack(fill="x", pady=(12, 4))
        qty = field(form, "Jumlah stok masuk")
        cost = field(form, "Total biaya pembelian (Rp)")
        supplier = field(form, "Nama pemasok")
        t = table(self.body, ("Tanggal", "Kode", "Produk", "Qty", "Biaya", "Pemasok"))

        def load():
            t.delete(*t.get_children())
            for row in self.db.all(
                "SELECT date,code,product,qty,cost,supplier FROM purchases ORDER BY date DESC,id DESC LIMIT 300"):
                t.insert("", "end", values=(row[0], row[1], row[2], row[3], rp(row[4]), row[5] or "-"))

        def save():
            if not product.get() or product.get() not in product_map:
                return messagebox.showwarning("Stok masuk", "Pilih produk.")
            q, c = qty.get().strip(), cost.get().strip().replace(".", "").replace(",", "")
            if not q.isdigit() or int(q) <= 0 or not c.isdigit() or int(c) < 0:
                return messagebox.showwarning("Stok masuk", "Jumlah harus lebih dari 0 dan biaya harus angka.")
            code, name = product_map[product.get()]
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            with self.db.con:
                self.db.con.execute(
                    "INSERT INTO purchases(date,code,product,qty,cost,supplier) VALUES(?,?,?,?,?,?)",
                    (now, code, name, int(q), int(c), supplier.get().strip()))
                self.db.con.execute("UPDATE products SET stock=stock+? WHERE code=?", (int(q), code))
            qty.delete(0, "end")
            cost.delete(0, "end")
            supplier.delete(0, "end")
            load()
            messagebox.showinfo("Stok masuk", f"Stok {name} bertambah {q}.")

        button(form, "Simpan stok masuk", save).pack(fill="x", pady=12)
        load()

    # ---------- Data pelanggan ----------
    def page_customers(self):
        form = tk.Frame(self.body, bg=SOFT, padx=12, pady=10)
        form.pack(side="right", fill="y", padx=(12, 0))
        tk.Label(form, text="Data pelanggan", bg=SOFT, fg=TEXT,
                 font=(F, 12, "bold")).pack(anchor="w")
        name = field(form, "Nama pelanggan")
        phone = field(form, "Nomor HP")
        address = field(form, "Alamat")
        t = table(self.body, ("ID", "Nama", "Nomor HP", "Alamat"))

        def load():
            t.delete(*t.get_children())
            for row in self.db.all("SELECT id,name,phone,address FROM customers ORDER BY name"):
                t.insert("", "end", iid=str(row[0]), values=row)

        def save():
            n = name.get().strip()
            if not n:
                return messagebox.showwarning("Pelanggan", "Nama pelanggan wajib diisi.")
            self.db.run("INSERT INTO customers(name,phone,address) VALUES(?,?,?)",
                        (n, phone.get().strip(), address.get().strip()))
            for e in (name, phone, address):
                e.delete(0, "end")
            load()

        def delete():
            if not t.selection():
                return messagebox.showwarning("Pelanggan", "Pilih pelanggan.")
            if messagebox.askyesno("Konfirmasi", "Hapus pelanggan terpilih?"):
                self.db.run("DELETE FROM customers WHERE id=?", (int(t.selection()[0]),))
                load()

        button(form, "Tambah pelanggan", save).pack(fill="x", pady=(12, 5))
        button(form, "Hapus pelanggan", delete, WHITE, RED).pack(fill="x")
        load()


if __name__ == "__main__":
    App().mainloop()
