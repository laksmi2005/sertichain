# SertiChain — Sistem Pencatatan dan Verifikasi Sertifikat Digital Berbasis Blockchain

SertiChain adalah aplikasi web berbasis **Python (Flask)** yang mengimplementasikan struktur **Blockchain dari nol** (tanpa library blockchain pihak ketiga) menggunakan algoritma hashing **SHA-256** bawaan Python (`hashlib`), konsensus **Proof-of-Work** sederhana, validasi integritas tiga lapis (*Hash Check*, *PoW Target Check*, dan *Linkage Check*), serta penyimpanan persisten **JSON**.

---

## Struktur Folder Project

```text
SertiChain/
├── app.py                     # Server web Flask & routing halaman
├── blockchain.py              # Class Block & Blockchain (SHA-256, PoW, validasi 3 lapis, JSON)
├── benchmark_sertichain.py    # Skrip uji keamanan (re-hash parsial/tanpa PoW) & benchmark
├── blockchain_data.json       # File penyimpanan rantai blok (otomatis dibuat jika belum ada)
├── requirements.txt           # Daftar dependensi (Flask)
├── README.md                  # Panduan instalasi, pengujian, dan demonstrasi
├── static/
│   └── style.css              # Stylesheet kustom pendamping Tailwind CSS
└── templates/
    ├── base.html              # Template dasar & header navigasi SertiChain
    ├── index.html             # Halaman buku besar blok & tombol Validasi Rantai
    ├── issue.html             # Halaman penerbitan sertifikat baru
    └── tamper.html            # Halaman simulasi serangan (manipulasi data tanpa re-hash)
```

---

## Cara Menjalankan di Windows

### 1. Clone repository & masuk ke folder project
```powershell
git clone https://github.com/laksmi2005/sertichain.git
cd sertichain
```

### 2. Pastikan Python sudah terpasang
```powershell
python --version
```
*(Direkomendasikan Python 3.9 atau yang lebih baru.)*

### 3. (Opsional) Buat dan aktifkan Virtual Environment
```powershell
python -m venv venv
venv\Scripts\activate
```

### 4. Install dependencies
```powershell
pip install -r requirements.txt
```

### 5. Jalankan server Flask
```powershell
python app.py
```

Server akan berjalan di:
```text
http://127.0.0.1:5050
```
Buka alamat `http://127.0.0.1:5050` di browser Anda.

> **Catatan port pada Windows:** Port default menggunakan `5050` untuk menghindari benturan reservasi port `5000` oleh Hyper-V/WinNAT. Jika ingin mengganti port atau mengaktifkan mode debug:
> ```powershell
> $env:PORT="8080"; $env:FLASK_DEBUG="true"; python app.py
> ```

---

## Skenario Demo & Pengujian

### Demo Antarmuka Web
1. **Inisialisasi Genesis Block**: Saat `blockchain_data.json` belum ada, sistem otomatis membuat **Blok #0 (Genesis Block)**.
2. **Terbitkan Sertifikat (`/issue`)**: Buka menu **Terbitkan Sertifikat**, isi data penerima, lalu simpan untuk menambang blok baru dengan `previous_hash` yang tertaut ke blok sebelumnya.
3. **Validasi Kondisi Normal (`/validate`)**: Tekan tombol **Validasi Rantai** di halaman utama untuk memeriksa keutuhan rantai hingga tampil status **`VALID`**.
4. **Simulasi Serangan (`/tamper`)**: Buka menu **Simulasi Serangan**, pilih salah satu blok (misalnya **Blok #1**), ubah nama penerima, lalu klik **Ubah Data Secara Paksa** (tanpa *re-hash*).
5. **Deteksi Manipulasi**: Kembali ke halaman utama lalu klik **Validasi Rantai**. Sistem menampilkan status **`TIDAK VALID, terdeteksi perubahan pada blok nomor 1`** dan menandai blok yang dimodifikasi.

### Pengujian & Benchmark Algoritmik
Untuk menguji skenario *re-hash* parsial, *re-hash* tanpa Proof-of-Work, *Avalanche Effect* SHA-256, performa PoW (*difficulty* 1–4), dan skalabilitas `is_chain_valid()` (10–500 blok):
```powershell
python benchmark_sertichain.py
```
