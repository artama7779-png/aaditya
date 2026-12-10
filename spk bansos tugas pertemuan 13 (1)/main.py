import os
import sqlite3
import hashlib
import hmac
import tkinter as tk
from tkinter import ttk, messagebox

# SPK BANSOS - Metode SAW
# Aplikasi desktop mandiri: Login/Register, Dashboard, Data Penerima,
# Kriteria & Bobot, Perhitungan SAW, dan Hasil Ranking.
# Tidak membutuhkan database.py atau saw.py terpisah.
# Opsional: letakkan background.png di folder yang sama untuk gambar latar.

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(APP_DIR, "spk_bansos_modern.db")
BG_PATH = os.path.join(APP_DIR, "background.png")

RED = "#B91C1C"
RED_DARK = "#991B1B"
RED_LIGHT = "#FEE2E2"
NAVY = "#172554"
BLUE = "#2563EB"
BG = "#F3F6FB"
WHITE = "#FFFFFF"
TEXT = "#1F2937"
MUTED = "#64748B"
GREEN = "#15803D"


def db_connect():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    with db_connect() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS users(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fullname TEXT NOT NULL,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL
            )
        """)
        con.execute("""
            CREATE TABLE IF NOT EXISTS applicants(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                nik TEXT NOT NULL UNIQUE,
                address TEXT NOT NULL,
                income REAL NOT NULL DEFAULT 0,
                dependents INTEGER NOT NULL DEFAULT 0,
                house_condition REAL NOT NULL DEFAULT 1,
                job_status REAL NOT NULL DEFAULT 1
            )
        """)
        con.execute("""
            CREATE TABLE IF NOT EXISTS criteria(
                code TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                weight REAL NOT NULL,
                kind TEXT NOT NULL CHECK(kind IN ('benefit','cost'))
            )
        """)
        count = con.execute("SELECT COUNT(*) AS n FROM criteria").fetchone()["n"]
        if count == 0:
            con.executemany(
                "INSERT INTO criteria(code,name,weight,kind) VALUES(?,?,?,?)",
                [
                    ("C1", "Penghasilan", 0.35, "cost"),
                    ("C2", "Jumlah Tanggungan", 0.25, "benefit"),
                    ("C3", "Kondisi Rumah", 0.25, "benefit"),
                    ("C4", "Status Pekerjaan", 0.15, "benefit"),
                ],
            )


def password_hash(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def register_user(fullname, username, password):
    fullname, username = fullname.strip(), username.strip()
    if not fullname or not username or not password:
        return False, "Semua kolom wajib diisi."
    if len(password) < 6:
        return False, "Password minimal 6 karakter."
    try:
        with db_connect() as con:
            con.execute(
                "INSERT INTO users(fullname,username,password_hash) VALUES(?,?,?)",
                (fullname, username, password_hash(password)),
            )
        return True, "Akun berhasil dibuat. Silakan login."
    except sqlite3.IntegrityError:
        return False, "Username sudah digunakan."


def authenticate(username, password):
    with db_connect() as con:
        user = con.execute(
            "SELECT * FROM users WHERE username=?",
            (username.strip(),),
        ).fetchone()
    if user and hmac.compare_digest(user["password_hash"], password_hash(password)):
        return dict(user)
    return None


def get_applicants():
    with db_connect() as con:
        return con.execute("SELECT * FROM applicants ORDER BY id DESC").fetchall()


def get_criteria():
    with db_connect() as con:
        return con.execute("SELECT * FROM criteria ORDER BY code").fetchall()


def calculate_saw():
    applicants = get_applicants()
    criteria = get_criteria()
    if not applicants or not criteria:
        return []

    total_weight = sum(float(c["weight"]) for c in criteria)
    if total_weight <= 0:
        return []

    values = {}
    for a in applicants:
        values[a["id"]] = {
            "C1": float(a["income"]),
            "C2": float(a["dependents"]),
            "C3": float(a["house_condition"]),
            "C4": float(a["job_status"]),
        }

    maxima, minima = {}, {}
    for c in criteria:
        code = c["code"]
        vals = [values[a["id"]][code] for a in applicants]
        maxima[code] = max(vals) if vals else 0
        positive = [v for v in vals if v > 0]
        minima[code] = min(positive) if positive else 0

    results = []
    for a in applicants:
        score = 0.0
        details = {}
        for c in criteria:
            code = c["code"]
            value = values[a["id"]][code]
            if c["kind"] == "benefit":
                denom = maxima[code]
                normalized = value / denom if denom else 0
            else:
                denom = value
                normalized = minima[code] / denom if denom > 0 and minima[code] else 0
            weight = float(c["weight"]) / total_weight
            details[code] = normalized
            score += normalized * weight
        results.append({
            "id": a["id"],
            "name": a["name"],
            "nik": a["nik"],
            "address": a["address"],
            "score": score,
            "details": details,
        })
    results.sort(key=lambda x: x["score"], reverse=True)
    for i, item in enumerate(results, 1):
        item["rank"] = i
    return results


class BansosApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("SPK BANSOS - Metode SAW")
        self.geometry("1200x760")
        self.minsize(980, 650)
        self.configure(bg=BG)
        init_db()
        self.current_user = None
        self.page = None
        self.bg_photo = None
        self.show_auth("login")

    def clear_root(self):
        for widget in self.winfo_children():
            widget.destroy()

    def make_button(self, parent, text, command, color=RED, width=None):
        return tk.Button(
            parent, text=text, command=command,
            bg=color, fg=WHITE, activebackground=RED_DARK,
            activeforeground=WHITE, relief="flat", bd=0,
            cursor="hand2", font=("Segoe UI", 10, "bold"),
            padx=16, pady=10, width=width
        )

    def make_entry(self, parent, label, show=None):
        wrap = tk.Frame(parent, bg=WHITE)
        tk.Label(wrap, text=label, bg=WHITE, fg=MUTED,
                 font=("Segoe UI", 9, "bold")).pack(anchor="w")
        entry = tk.Entry(
            wrap, show=show or "", font=("Segoe UI", 11),
            relief="flat", bg="#F8FAFC", fg=TEXT,
            highlightthickness=1, highlightbackground="#CBD5E1",
            highlightcolor=RED
        )
        entry.pack(fill="x", ipady=10, pady=(5, 0))
        wrap.pack(fill="x", pady=7)
        return entry

    def show_auth(self, mode="login"):
        self.clear_root()
        self.auth_mode = mode
        self.auth_bg = tk.Canvas(self, bg="#DCE7F5", highlightthickness=0)
        self.auth_bg.pack(fill="both", expand=True)

        # Background image optional; layout remains usable without it.
        try:
            from PIL import Image, ImageTk
            if os.path.exists(BG_PATH):
                image = Image.open(BG_PATH)
                self._bg_original = image
                self._bg_label = tk.Label(self.auth_bg, bd=0)
                self._bg_label.place(x=0, y=0, relwidth=1, relheight=1)
                def resize_bg(event):
                    if event.width > 1 and event.height > 1:
                        resized = self._bg_original.resize((event.width, event.height), Image.Resampling.LANCZOS)
                        self.bg_photo = ImageTk.PhotoImage(resized)
                        self._bg_label.configure(image=self.bg_photo)
                self.auth_bg.bind("<Configure>", resize_bg)
        except Exception:
            pass

        # A left-side information panel inspired by the supplied reference.
        info = tk.Frame(self.auth_bg, bg="#7F1D1D", padx=28, pady=28)
        info.place(relx=0.22, rely=0.50, anchor="center", width=360, height=380)
        tk.Label(info, text="✦  SPK BANSOS", bg="#7F1D1D", fg="#FECACA",
                 font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(0, 20))
        tk.Label(info, text="Bantuan tepat,\nmasyarakat sejahtera",
                 bg="#7F1D1D", fg=WHITE, font=("Segoe UI", 24, "bold"),
                 justify="left").pack(anchor="w")
        tk.Label(info, text="Sistem pendukung keputusan untuk membantu "
                 "menentukan prioritas calon penerima bantuan sosial "
                 "menggunakan metode Simple Additive Weighting (SAW).",
                 bg="#7F1D1D", fg="#FEE2E2", wraplength=300,
                 justify="left", font=("Segoe UI", 10)).pack(anchor="w", pady=(18, 20))
        tk.Frame(info, bg="#FCA5A5", height=3, width=65).pack(anchor="w", pady=(0, 16))
        for line in ("✓  Data calon penerima", "✓  Kriteria dan bobot", "✓  Ranking hasil SAW"):
            tk.Label(info, text=line, bg="#7F1D1D", fg=WHITE,
                     font=("Segoe UI", 10)).pack(anchor="w", pady=5)

        card = tk.Frame(self.auth_bg, bg=WHITE, padx=34, pady=28,
                        highlightthickness=1, highlightbackground="#E2E8F0")
        card.place(relx=0.70, rely=0.50, anchor="center", width=440, height=560)
        tk.Frame(card, bg=RED, height=5).pack(fill="x", pady=(0, 18))
        tk.Label(card, text="SPK BANSOS", bg=WHITE, fg=NAVY,
                 font=("Segoe UI", 25, "bold")).pack()
        tk.Label(card, text="Sistem Pendukung Keputusan • Metode SAW",
                 bg=WHITE, fg=MUTED, font=("Segoe UI", 9)).pack(pady=(2, 20))

        is_register = mode == "register"
        tk.Label(card, text="Buat Akun Baru" if is_register else "Masuk ke akun",
                 bg=WHITE, fg=TEXT, font=("Segoe UI", 16, "bold")).pack(anchor="w")
        tk.Label(card, text="Daftarkan akun untuk mengakses sistem" if is_register
                 else "Silakan masuk untuk melanjutkan",
                 bg=WHITE, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(5, 12))

        self.auth_fullname = self.make_entry(card, "Nama Lengkap") if is_register else None
        self.auth_username = self.make_entry(card, "Username")
        self.auth_password = self.make_entry(card, "Password", show="*")
        self.auth_message = tk.Label(card, text="", bg=WHITE, fg=RED,
                                     font=("Segoe UI", 9), wraplength=350)
        self.auth_message.pack(anchor="w", pady=(4, 0))

        self.make_button(card, "REGISTER" if is_register else "LOGIN",
                         self.handle_auth).pack(fill="x", pady=(12, 10))
        tk.Label(card, text="──────────────  atau  ──────────────",
                 bg=WHITE, fg="#94A3B8", font=("Segoe UI", 9)).pack(pady=5)
        switch_text = "←  Sudah punya akun? Login" if is_register else "Belum punya akun? Daftar"
        tk.Button(card, text=switch_text,
                  command=lambda: self.show_auth("login" if is_register else "register"),
                  bg=WHITE, fg=BLUE, activebackground=WHITE,
                  activeforeground=RED, relief="flat", bd=0,
                  cursor="hand2", font=("Segoe UI", 10, "bold")).pack(pady=5)
        tk.Label(card, text="SPK BANSOS  •  METODE SAW",
                 bg=WHITE, fg="#94A3B8", font=("Segoe UI", 8)).pack(side="bottom", pady=(15, 0))

    def handle_auth(self):
        username = self.auth_username.get().strip()
        password = self.auth_password.get()
        if self.auth_mode == "register":
            fullname = self.auth_fullname.get().strip()
            ok, msg = register_user(fullname, username, password)
            self.auth_message.configure(text=msg, fg=GREEN if ok else RED)
            if ok:
                messagebox.showinfo("Registrasi", msg)
                self.show_auth("login")
        else:
            user = authenticate(username, password)
            if not user:
                self.auth_message.configure(text="Username atau password salah.", fg=RED)
                return
            self.current_user = user
            self.show_dashboard()

    def show_dashboard(self):
        self.clear_root()
        shell = tk.Frame(self, bg=BG)
        shell.pack(fill="both", expand=True)

        sidebar = tk.Frame(shell, bg="#7F1D1D", width=235)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        tk.Label(sidebar, text="✦ SPK BANSOS", bg="#7F1D1D", fg=WHITE,
                 font=("Segoe UI", 17, "bold")).pack(anchor="w", padx=20, pady=(25, 4))
        tk.Label(sidebar, text="METODE SAW", bg="#7F1D1D", fg="#FECACA",
                 font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=22, pady=(0, 25))

        nav = [
            ("⌂  Dashboard", self.page_dashboard),
            ("▤  Data Penerima", self.page_applicants),
            ("⚖  Kriteria & Bobot", self.page_criteria),
            ("▥  Hasil Perhitungan", self.page_results),
        ]
        for label, callback in nav:
            tk.Button(sidebar, text=label, command=callback,
                      bg="#7F1D1D", fg=WHITE, activebackground="#991B1B",
                      activeforeground=WHITE, relief="flat", bd=0,
                      anchor="w", padx=22, pady=13,
                      font=("Segoe UI", 10), cursor="hand2").pack(fill="x")
        tk.Frame(sidebar, bg="#B91C1C", height=1).pack(fill="x", padx=18, pady=18)
        tk.Button(sidebar, text="↪  Logout", command=self.logout,
                  bg="#7F1D1D", fg="#FECACA", activebackground="#991B1B",
                  activeforeground=WHITE, relief="flat", bd=0,
                  anchor="w", padx=22, pady=13,
                  font=("Segoe UI", 10, "bold"), cursor="hand2").pack(fill="x", side="bottom", pady=15)

        content = tk.Frame(shell, bg=BG)
        content.pack(side="left", fill="both", expand=True)
        top = tk.Frame(content, bg=WHITE, height=70)
        top.pack(fill="x")
        top.pack_propagate(False)
        tk.Label(top, text="Sistem Pendukung Keputusan Bantuan Sosial",
                 bg=WHITE, fg=NAVY, font=("Segoe UI", 15, "bold")).pack(side="left", padx=25)
        tk.Label(top, text=f"Pengguna: {self.current_user['fullname']}",
                 bg=WHITE, fg=MUTED, font=("Segoe UI", 10)).pack(side="right", padx=25)
        self.page = tk.Frame(content, bg=BG, padx=25, pady=22)
        self.page.pack(fill="both", expand=True)
        self.page_dashboard()

    def logout(self):
        if messagebox.askyesno("Logout", "Keluar dari akun sekarang?"):
            self.current_user = None
            self.show_auth("login")

    def page_title(self, title, subtitle=""):
        for w in self.page.winfo_children():
            w.destroy()
        tk.Label(self.page, text=title, bg=BG, fg=NAVY,
                 font=("Segoe UI", 21, "bold")).pack(anchor="w")
        if subtitle:
            tk.Label(self.page, text=subtitle, bg=BG, fg=MUTED,
                     font=("Segoe UI", 10)).pack(anchor="w", pady=(4, 18))

    def card(self, parent, title, value, accent=RED):
        box = tk.Frame(parent, bg=WHITE, padx=18, pady=16,
                       highlightthickness=1, highlightbackground="#E5EAF2")
        tk.Frame(box, bg=accent, width=4).pack(side="left", fill="y", padx=(0, 14))
        body = tk.Frame(box, bg=WHITE)
        body.pack(side="left", fill="both", expand=True)
        tk.Label(body, text=title, bg=WHITE, fg=MUTED,
                 font=("Segoe UI", 9, "bold")).pack(anchor="w")
        tk.Label(body, text=str(value), bg=WHITE, fg=NAVY,
                 font=("Segoe UI", 22, "bold")).pack(anchor="w", pady=(6, 0))
        return box

    def page_dashboard(self):
        self.page_title("Dashboard", "Ringkasan data dan hasil prioritas penerima bantuan sosial.")
        applicants = get_applicants()
        results = calculate_saw()
        stats = tk.Frame(self.page, bg=BG)
        stats.pack(fill="x", pady=(0, 20))
        for title, value, color in [
            ("Total Calon Penerima", len(applicants), RED),
            ("Jumlah Kriteria", len(get_criteria()), BLUE),
            ("Data Terhitung", len(results), GREEN),
        ]:
            self.card(stats, title, value, color).pack(side="left", fill="x", expand=True, padx=(0, 12))
        panel = tk.Frame(self.page, bg=WHITE, padx=20, pady=18,
                         highlightthickness=1, highlightbackground="#E5EAF2")
        panel.pack(fill="both", expand=True)
        tk.Label(panel, text="Prioritas Penerima Bantuan",
                 bg=WHITE, fg=NAVY, font=("Segoe UI", 14, "bold")).pack(anchor="w", pady=(0, 12))
        tree = self.create_tree(panel, ("rank", "name", "nik", "score"),
                         ("Rank", "Nama Calon Penerima", "NIK", "Nilai SAW"),
                         (70, 250, 170, 130))
        for item in results[:8]:
            tree.insert("", "end", values=(item["rank"], item["name"], item["nik"], f'{item["score"]:.4f}'))
        tk.Label(panel, text="Catatan: hasil SAW merupakan peringkat berdasarkan data dan bobot yang dimasukkan.",
                 bg=WHITE, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(12, 0))

    def create_tree(self, parent, keys, headings, widths):
        wrap = tk.Frame(parent, bg=WHITE)
        wrap.pack(fill="both", expand=True)
        tree = ttk.Treeview(wrap, columns=keys, show="headings", height=12)
        style = ttk.Style()
        style.configure("Treeview", font=("Segoe UI", 10), rowheight=30,
                       background=WHITE, fieldbackground=WHITE)
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))
        for key, heading, width in zip(keys, headings, widths):
            tree.heading(key, text=heading)
            tree.column(key, width=width, anchor="w")
        scroll = ttk.Scrollbar(wrap, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        return tree

    def page_applicants(self):
        self.page_title("Data Calon Penerima", "Tambah, ubah, dan hapus data calon penerima bantuan.")
        form = tk.Frame(self.page, bg=WHITE, padx=16, pady=14,
                        highlightthickness=1, highlightbackground="#E5EAF2")
        form.pack(fill="x", pady=(0, 15))
        entries = {}
        # Pilihan kategori agar pengguna tidak perlu menghafal kode angka SAW.
        dependent_choices = tuple(f"{n} - {'Tidak ada tanggungan' if n == 0 else 'tanggungan'}" for n in range(0, 11))
        house_choices = (
            "1 - Sangat tidak layak", "2 - Tidak layak", "3 - Cukup layak",
            "4 - Layak", "5 - Sangat layak",
        )
        job_choices = (
            "1 - Tidak bekerja", "2 - Pekerja informal", "3 - Pekerja harian",
            "4 - Pekerja kontrak", "5 - Pekerja tetap",
        )
        fields = [
            ("Nama", "name", "entry", None),
            ("NIK", "nik", "entry", None),
            ("Alamat", "address", "entry", None),
            ("Penghasilan per bulan (Rp)", "income", "entry", None),
            ("Jumlah tanggungan", "dependents", "choice", dependent_choices),
            ("Kondisi rumah", "house_condition", "choice", house_choices),
            ("Status pekerjaan", "job_status", "choice", job_choices),
        ]
        for i, (label, key, widget_type, choices) in enumerate(fields):
            r, c = divmod(i, 4)
            cell = tk.Frame(form, bg=WHITE)
            cell.grid(row=r, column=c, sticky="ew", padx=7, pady=6)
            tk.Label(cell, text=label, bg=WHITE, fg=MUTED,
                     font=("Segoe UI", 9, "bold")).pack(anchor="w")
            if widget_type == "choice":
                ent = ttk.Combobox(cell, values=choices, state="readonly",
                                   font=("Segoe UI", 10))
                ent.set(choices[0])
                ent.pack(fill="x", ipady=5, pady=(4, 0))
            else:
                ent = tk.Entry(cell, font=("Segoe UI", 10), relief="flat",
                               bg="#F8FAFC", highlightthickness=1,
                               highlightbackground="#CBD5E1")
                ent.pack(fill="x", ipady=7, pady=(4, 0))
            entries[key] = ent
            form.grid_columnconfigure(c, weight=1)
        selected = {"id": None}
        actions = tk.Frame(form, bg=WHITE)
        actions.grid(row=2, column=0, columnspan=4, sticky="w", padx=7, pady=(8, 0))

        table_frame = tk.Frame(self.page, bg=WHITE, padx=15, pady=15)
        table_frame.pack(fill="both", expand=True)
        tree = self.create_tree(table_frame,
            ("id", "name", "nik", "address", "income", "dependents", "house", "job"),
            ("ID", "Nama", "NIK", "Alamat", "Penghasilan", "Tanggungan", "Rumah", "Pekerjaan"),
            (45, 150, 125, 230, 110, 90, 75, 85))

        def refresh():
            tree.delete(*tree.get_children())
            for a in get_applicants():
                tree.insert("", "end", values=(a["id"], a["name"], a["nik"], a["address"],
                    f'{a["income"]:,.0f}', a["dependents"], a["house_condition"], a["job_status"]))

        def clear():
            selected["id"] = None
            for e in entries.values():
                e.delete(0, "end")

        def save():
            try:
                name = entries["name"].get().strip()
                nik = entries["nik"].get().strip()
                address = entries["address"].get().strip()
                income = float(entries["income"].get().replace(",", "").replace(".", "") or 0)
                # Ambil angka kode dari pilihan berformat "kode - keterangan".
                deps = int(entries["dependents"].get().split(" - ", 1)[0] or 0)
                house = float(entries["house_condition"].get().split(" - ", 1)[0] or 1)
                job = float(entries["job_status"].get().split(" - ", 1)[0] or 1)
                if not name or not nik or not address:
                    raise ValueError("Nama, NIK, dan alamat wajib diisi.")
                if income < 0 or deps < 0 or not 1 <= house <= 5 or not 1 <= job <= 5:
                    raise ValueError("Nilai penghasilan/tanggungan tidak boleh negatif. Skala rumah dan pekerjaan 1-5.")
                with db_connect() as con:
                    if selected["id"]:
                        con.execute("""UPDATE applicants SET name=?,nik=?,address=?,income=?,
                            dependents=?,house_condition=?,job_status=? WHERE id=?""",
                            (name, nik, address, income, deps, house, job, selected["id"]))
                    else:
                        con.execute("""INSERT INTO applicants(name,nik,address,income,dependents,
                            house_condition,job_status) VALUES(?,?,?,?,?,?,?)""",
                            (name, nik, address, income, deps, house, job))
                messagebox.showinfo("Berhasil", "Data calon penerima berhasil disimpan.")
                clear()
                refresh()
            except sqlite3.IntegrityError:
                messagebox.showerror("Data duplikat", "NIK sudah terdaftar.")
            except ValueError as e:
                messagebox.showerror("Input tidak valid", str(e))
            except Exception as e:
                messagebox.showerror("Error", f"Gagal menyimpan data:\n{e}")

        def edit_selected(event=None):
            sel = tree.selection()
            if not sel:
                return
            vals = tree.item(sel[0], "values")
            selected["id"] = int(vals[0])
            with db_connect() as con:
                a = con.execute("SELECT * FROM applicants WHERE id=?", (selected["id"],)).fetchone()
            if a:
                mapping = {
                    "name": a["name"], "nik": a["nik"], "address": a["address"],
                    "income": a["income"], "dependents": a["dependents"],
                    "house_condition": a["house_condition"], "job_status": a["job_status"]
                }
                for key, value in mapping.items():
                    widget = entries[key]
                    if isinstance(widget, ttk.Combobox):
                        numeric = str(int(float(value)))
                        selected_choice = next(
                            (choice for choice in widget["values"]
                             if str(choice).split(" - ", 1)[0] == numeric),
                            widget["values"][0]
                        )
                        widget.set(selected_choice)
                    else:
                        widget.delete(0, "end")
                        widget.insert(0, str(value))

        def delete_selected():
            sel = tree.selection()
            if not sel:
                messagebox.showwarning("Pilih data", "Pilih baris yang ingin dihapus.")
                return
            ident = int(tree.item(sel[0], "values")[0])
            if messagebox.askyesno("Konfirmasi", "Hapus data calon penerima ini?"):
                with db_connect() as con:
                    con.execute("DELETE FROM applicants WHERE id=?", (ident,))
                refresh()
                clear()

        self.make_button(actions, "Simpan", save).pack(side="left", padx=(0, 7))
        self.make_button(actions, "Bersihkan", clear, color="#64748B").pack(side="left", padx=7)
        self.make_button(actions, "Hapus", delete_selected, color="#991B1B").pack(side="left", padx=7)
        tree.bind("<Double-1>", edit_selected)
        refresh()

    def page_criteria(self):
        self.page_title("Kriteria & Bobot", "Atur bobot setiap kriteria. Total bobot akan dinormalisasi saat perhitungan.")
        panel = tk.Frame(self.page, bg=WHITE, padx=20, pady=18)
        panel.pack(fill="both", expand=True)
        tree = self.create_tree(panel, ("code", "name", "weight", "kind"),
            ("Kode", "Kriteria", "Bobot", "Jenis"), (100, 350, 160, 160))
        entries = {}
        for c in get_criteria():
            tree.insert("", "end", values=(c["code"], c["name"], c["weight"], c["kind"]))
        form = tk.Frame(panel, bg=WHITE)
        form.pack(fill="x", pady=(15, 0))
        for label, key in [("Kode", "code"), ("Nama kriteria", "name"), ("Bobot", "weight")]:
            cell = tk.Frame(form, bg=WHITE)
            cell.pack(side="left", fill="x", expand=True, padx=5)
            tk.Label(cell, text=label, bg=WHITE, fg=MUTED).pack(anchor="w")
            ent = tk.Entry(cell, relief="flat", bg="#F8FAFC", highlightthickness=1,
                           highlightbackground="#CBD5E1")
            ent.pack(fill="x", ipady=8)
            entries[key] = ent
        kind_var = tk.StringVar(value="benefit")
        kind_box = tk.Frame(form, bg=WHITE)
        kind_box.pack(side="left", padx=5)
        tk.Label(kind_box, text="Jenis", bg=WHITE, fg=MUTED).pack(anchor="w")
        ttk.Combobox(kind_box, textvariable=kind_var, values=("benefit", "cost"),
                     state="readonly", width=12).pack(ipady=5)

        def save_criterion():
            try:
                code = entries["code"].get().strip().upper()
                name = entries["name"].get().strip()
                weight = float(entries["weight"].get())
                if not code or not name or weight <= 0:
                    raise ValueError("Kode, nama, dan bobot positif wajib diisi.")
                with db_connect() as con:
                    con.execute("""INSERT INTO criteria(code,name,weight,kind) VALUES(?,?,?,?)
                        ON CONFLICT(code) DO UPDATE SET name=excluded.name,
                        weight=excluded.weight,kind=excluded.kind""",
                        (code, name, weight, kind_var.get()))
                messagebox.showinfo("Berhasil", "Kriteria berhasil disimpan.")
                self.page_criteria()
            except Exception as e:
                messagebox.showerror("Input tidak valid", str(e))

        self.make_button(panel, "Simpan / Perbarui Kriteria", save_criterion).pack(anchor="w", pady=12)

    def page_results(self):
        self.page_title("Hasil Perhitungan SAW", "Ranking dihitung dari data penerima dan bobot kriteria saat ini.")
        panel = tk.Frame(self.page, bg=WHITE, padx=18, pady=18)
        panel.pack(fill="both", expand=True)
        results = calculate_saw()
        tree = self.create_tree(panel, ("rank", "name", "nik", "score", "c1", "c2", "c3", "c4"),
            ("Rank", "Nama", "NIK", "Nilai SAW", "C1", "C2", "C3", "C4"),
            (60, 170, 130, 110, 80, 80, 80, 80))
        for item in results:
            d = item["details"]
            tree.insert("", "end", values=(item["rank"], item["name"], item["nik"],
                f'{item["score"]:.4f}', f'{d.get("C1",0):.3f}', f'{d.get("C2",0):.3f}',
                f'{d.get("C3",0):.3f}', f'{d.get("C4",0):.3f}'))
        if not results:
            tk.Label(panel, text="Belum ada data penerima. Tambahkan data terlebih dahulu.",
                     bg=WHITE, fg=MUTED, font=("Segoe UI", 11)).pack(pady=20)

    def run(self):
        self.mainloop()


if __name__ == "__main__":
    app = BansosApp()
    app.run()
