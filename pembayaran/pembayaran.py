"""Contoh jendela Pembayaran kasir dengan Tkinter (tanpa library tambahan)."""
import tkinter as tk
from tkinter import ttk, messagebox
from decimal import Decimal, InvalidOperation
from datetime import datetime

BG = "#f4f4f4"
FONT = ("Segoe UI", 11)
BOLD = ("Segoe UI", 11, "bold")
BANK = ["", "BCA", "BRI", "BNI", "Mandiri"]


def ke_angka(teks):
    """'20.000,00' -> Decimal('20000.00'). Teks tidak valid atau negatif -> None."""
    try:
        angka = Decimal(teks.strip().replace(".", "").replace(",", ".") or "0")
    except InvalidOperation:
        return None
    return angka if angka.is_finite() and angka >= 0 else None


def rupiah(angka):
    """Decimal('17248') -> '17.248,00'"""
    return f"{angka:,.2f}".translate(str.maketrans(",.", ".,"))


class Pembayaran(tk.Tk):
    def __init__(self, total):
        super().__init__()
        self.total = Decimal(total)
        self.title("Pembayaran")
        self.configure(bg=BG, padx=25, pady=20)
        self.resizable(False, False)
        self.input = {}      # nama -> Entry nominal
        self.bank = {}       # nama -> (Combobox bank, Entry nomor kartu)
        self.urutan = []     # urutan pindah fokus
        self.buat_tampilan()
        self.bind("<Next>", lambda e: self.pindah(1))    # Page Down
        self.bind("<Prior>", lambda e: self.pindah(-1))  # Page Up
        self.bind("<Return>", lambda e: self.simpan())
        self.bind("<KP_Enter>", lambda e: self.simpan())
        self.bind("<Escape>", lambda e: self.destroy())
        self.hitung()
        self.input["Tunai"].focus_set()
        self.input["Tunai"].select_range(0, "end")

    def label(self, teks, baris, kolom, font=FONT):
        tk.Label(self, text=teks, font=font, bg=BG).grid(
            row=baris, column=kolom, sticky="e", padx=(0, 8), pady=3)

    def buat_input(self, nama, baris, kolom):
        e = tk.Entry(self, font=FONT, justify="right", width=16)
        e.insert(0, "0,00")
        e.grid(row=baris, column=kolom, sticky="ew", pady=3)
        e.bind("<KeyRelease>", lambda ev: self.hitung())
        e.bind("<FocusOut>", lambda ev: self.rapikan(e))
        self.input[nama] = e
        self.urutan.append(e)

    def tombol_hapus(self, nama, baris, kolom):
        tk.Button(self, text="⊘", width=2, takefocus=0,
                  command=lambda: self.hapus(nama)).grid(
            row=baris, column=kolom, padx=5)

    def buat_tampilan(self):
        self.label("Total :", 0, 0, ("Segoe UI", 20))
        tk.Label(self, text=rupiah(self.total), font=("Segoe UI", 48),
                 bg="white", anchor="e", relief="solid", bd=1, padx=10).grid(
            row=0, column=1, columnspan=5, sticky="ew", pady=(0, 15))

        self.label("Tunai :", 1, 0)
        self.buat_input("Tunai", 1, 1)
        self.tombol_hapus("Tunai", 1, 2)
        self.label("Deposit :", 1, 3)
        self.buat_input("Deposit", 1, 4)
        self.tombol_hapus("Deposit", 1, 5)

        for baris, nama in enumerate(["Kredit", "Kartu Debit", "Kartu Kredit"], 2):
            self.label(f"{nama} :", baris, 0)
            self.buat_input(nama, baris, 1)
            self.tombol_hapus(nama, baris, 5)
            if nama != "Kredit":
                self.label("Bank :", baris, 2)
                pilih = ttk.Combobox(self, values=BANK, state="readonly",
                                     font=FONT, width=10)
                pilih.grid(row=baris, column=3, padx=(0, 5))
                nomor = tk.Entry(self, font=FONT)
                nomor.grid(row=baris, column=4, sticky="ew")
                self.bank[nama] = (pilih, nomor)
                self.urutan += [pilih, nomor]

        self.lbl_bayar = self.baris_hasil("Total Bayar :", 5, "#8c8c8c")
        self.lbl_kembali = self.baris_hasil("Kembali :", 6, "#b4b4b4")

        bawah = tk.Frame(self, bg=BG)
        bawah.grid(row=7, column=0, columnspan=6, sticky="ew", pady=(20, 10))
        for teks, aksi, lebar in [("🖨  Simpan + Cetak", lambda: self.simpan(True), 24),
                                  ("💾  Simpan", self.simpan, 24),
                                  ("↻  Batal", self.destroy, 10)]:
            tk.Button(bawah, text=teks, font=BOLD, width=lebar, command=aksi).pack(
                side="left", expand=True, fill="x", padx=3)

        info = tk.Frame(self, bg=BG)
        info.grid(row=8, column=0, columnspan=6, sticky="w")
        for teks in ["[Page-Up / Page-Down] : Berpindah", "[Enter] : Validasi"]:
            tk.Label(info, text=teks, bg="#cfcfcf", padx=5).pack(side="left", padx=(0, 10))

    def baris_hasil(self, teks, baris, warna):
        self.label(teks, baris, 0, BOLD)
        hasil = tk.Label(self, font=("Segoe UI", 26), bg=warna, anchor="e", padx=10)
        hasil.grid(row=baris, column=1, columnspan=3, sticky="ew",
                   pady=(12 if baris == 5 else 3, 3))
        return hasil

    def pindah(self, arah):
        fokus = self.focus_get()
        i = self.urutan.index(fokus) if fokus in self.urutan else 0
        self.urutan[(i + arah) % len(self.urutan)].focus_set()

    def rapikan(self, entry):
        angka = ke_angka(entry.get())
        if angka is not None:
            entry.delete(0, "end")
            entry.insert(0, rupiah(angka))

    def hapus(self, nama):
        self.input[nama].delete(0, "end")
        self.input[nama].insert(0, "0,00")
        if nama in self.bank:
            pilih, nomor = self.bank[nama]
            pilih.set("")
            nomor.delete(0, "end")
        self.hitung()

    def hitung(self):
        nilai = {n: ke_angka(e.get()) for n, e in self.input.items()}
        if None in nilai.values():
            self.lbl_bayar.config(text="-")
            self.lbl_kembali.config(text="-")
            return None
        bayar = sum(nilai.values())
        self.lbl_bayar.config(text=rupiah(bayar))
        self.lbl_kembali.config(text=rupiah(max(bayar - self.total, Decimal(0))))
        return nilai

    def simpan(self, cetak=False):
        nilai = self.hitung()
        if nilai is None:
            return messagebox.showerror("Gagal", "Isi nominal dengan angka yang benar.")
        bayar = sum(nilai.values())
        if bayar < self.total:
            return messagebox.showwarning("Kurang", f"Kurang {rupiah(self.total - bayar)}")
        if bayar - nilai["Tunai"] > self.total:
            return messagebox.showwarning("Periksa", "Pembayaran non-tunai melebihi total.")
        for nama, (pilih, _) in self.bank.items():
            if nilai[nama] > 0 and not pilih.get():
                return messagebox.showwarning("Periksa", f"Pilih bank untuk {nama}.")

        kembali = rupiah(bayar - self.total)
        if cetak:  # contoh: struk disimpan ke file teks
            with open("struk.txt", "w", encoding="utf-8") as f:
                f.write(f"STRUK PEMBAYARAN\n{datetime.now():%d-%m-%Y %H:%M}\n\n")
                f.write(f"Total       : {rupiah(self.total)}\n")
                for nama, angka in nilai.items():
                    if angka > 0:
                        f.write(f"{nama:<12}: {rupiah(angka)}\n")
                f.write(f"Kembali     : {kembali}\n")
        messagebox.showinfo("Berhasil", f"Pembayaran valid.\nKembali: {kembali}")
        self.destroy()


if __name__ == "__main__":
    app = Pembayaran(total="17248")
    app.input["Tunai"].delete(0, "end")
    app.input["Tunai"].insert(0, "20.000,00")
    app.hitung()
    app.input["Tunai"].select_range(0, "end")
    app.mainloop()
