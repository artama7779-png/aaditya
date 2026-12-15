Gramedia App (Demo Kuis Praktek) - Tkinter, dengan gambar & menu login

Cara menjalankan:
  python gramedia_app.py

Isi folder:
  gramedia_app.py  -> program utama
  images/          -> gambar sampul buku, banner, ilustrasi login, logo (jangan dihapus / dipindah)
  make_images.py   -> (opsional) membuat ulang gambar, butuh: pip install pillow
  users.json       -> dibuat otomatis, menyimpan akun (sandi di-hash, bukan teks biasa)

Kebutuhan: Python 3.8+ (Tkinter bawaan Python).
Di Linux, jika tkinter belum ada: sudo apt install python3-tk

Alur: Menu Utama (Masuk/Daftar dengan sandi) -> Beranda -> Detail Buku -> Keranjang
      -> Checkout -> Pembayaran -> Pesanan Berhasil

Akun demo : demo@gramedia.com / gramedia123  (atau buat akun lewat tab "Daftar")
Voucher   : GRAMEDIA10 (diskon 10%), ONGKIRGRATIS (gratis ongkir)
