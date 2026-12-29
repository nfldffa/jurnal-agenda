# Jurnal Agenda Kepala Bakom

Aplikasi web lokal yang dipakai **asisten Kepala Badan Komunikasi Pemerintah (Kepala Bakom)** untuk mencatat dan mengelola agenda kegiatan Kepala Bakom. Aplikasi berjalan sepenuhnya di laptop/PC pengguna (localhost): seluruh data agenda, file lampiran, dan backup tersimpan di folder proyek pada komputer itu sendiri, tanpa cloud dan tanpa server eksternal.

**Author:** Naufal Daffa Erlangga
**Copyright:** © 2026 Naufal Daffa Erlangga

## Tampilan Aplikasi

![Dashboard kalender agenda](docs/dashboard.jpg)

![Menu Input Agenda](docs/input-agenda.jpg)

![Menu Semua Record](docs/semua-record.jpg)

![Panel Backup & Restore](docs/backup-restore.jpg)

## Latar Belakang

Agenda pimpinan beserta dokumen pendukungnya sebelumnya tersebar di berbagai file dan sulit ditelusuri kembali per tanggal maupun per bulan. Aplikasi ini menyatukannya dalam satu jurnal digital: agenda dicatat lewat kalender, dokumen pendukung dilampirkan langsung pada agendanya, dan rekap kegiatan dapat diunduh sebagai paket rapi per hari atau per bulan untuk keperluan laporan.

## Kenapa Dijalankan di Localhost

Website ini **sengaja dijalankan secara lokal (localhost)** di laptop/PC, bukan di-hosting ke internet. Alasannya, aplikasi ini dibuat khusus untuk kebutuhan pencatatan agenda **Kepala Badan Komunikasi Pemerintah (Kepala Bakom)**, dan yang mengoperasikannya adalah **asisten Kepala Bakom** — mencatat agenda kegiatan pimpinan beserta notulen dan file pendukungnya dari laptop/PC asisten. Data agenda pimpinan bersifat internal, sehingga tidak boleh terekspos ke jaringan publik.

Dengan berjalan di localhost:

- **Data tetap di perangkat pengguna.** Seluruh agenda, catatan, dan file lampiran tersimpan di folder aplikasi pada laptop/PC itu sendiri, tidak dikirim ke server mana pun.
- **Tidak bisa diakses dari luar.** Aplikasi hanya terikat ke alamat `127.0.0.1`, sehingga hanya orang yang memegang perangkat tersebut yang bisa membukanya.
- **Tetap bisa dipakai tanpa internet.** Setelah terpasang, aplikasi berjalan sepenuhnya secara offline.
- **Tanpa biaya hosting dan tanpa akun.** Cukup klik launcher, aplikasi langsung terbuka di browser.

Konsekuensinya, keamanan data mengikuti keamanan perangkatnya. Karena itu aplikasi dilengkapi backup otomatis harian dan restore, dan disarankan menyalin file backup ke media lain secara berkala.

## Fitur Utama

- **Dashboard kalender interaktif** — klik tanggal untuk melihat, menambah, dan mengedit agenda hari itu; dilengkapi kartu statistik total agenda, bulan ini, minggu ini, dan file terlampir.
- **Input Agenda** — form modern dengan tanggal, judul, catatan, dan lampiran file semua format (maks 5 MB per file, bisa lebih dari satu); draf tidak hilang saat validasi gagal, dan file bernama sama tidak saling menimpa.
- **Semua Record** — pencarian, pengurutan A–Z/Z–A, serta lihat dan edit seluruh catatan agenda dalam satu halaman.
- **Unduh Kegiatan bulanan** — satu file ZIP berisi dua folder: `File Lampiran <Bulan> <Tahun>` (lampiran format asli) dan `Kegiatan <Bulan> <Tahun>` (PDF deskripsi seluruh kegiatan sebulan).
- **Unduh harian langsung tanpa ZIP** — tombol **Unduh File Lampiran** mengunduh lampiran format asli, tombol **Unduh Kegiatan** mengunduh PDF deskripsi tanggal tersebut.
- **Backup & restore otomatis** — backup ZIP dibuat otomatis setiap hari dan setiap data berubah (retensi 14 hari); restore manual tervalidasi dengan backup pengaman sebelum pemulihan; bila data utama rusak atau hilang, aplikasi memulihkan otomatis dari backup valid terbaru.
- **Tema terang/gelap** — aksen biru pada tema terang dan gold pada tema gelap, font Plus Jakarta Sans tertanam sehingga tetap tampil benar tanpa internet.
- **Launcher sekali klik** — file `.bat` untuk Windows dan `.command` untuk macOS menyiapkan environment lalu menjalankan aplikasi.

## Teknologi

| Bagian | Teknologi |
|---|---|
| Aplikasi | Python + Streamlit (`app.py`, ±4.400 baris) |
| Basis data | File JSON lokal (`data_kegiatan.json`, dibuat otomatis, tidak disertakan di repo) |
| Lampiran | Folder lokal `uploaded_files/` |
| PDF | Dibuat langsung oleh aplikasi, tanpa library tambahan |
| Pengujian | Playwright untuk regresi antarmuka |

## Cara Instalasi

### Prasyarat

- **Python 3.10 atau lebih baru** terpasang di komputer. Unduh dari [python.org](https://www.python.org/downloads/); di Windows centang opsi **Add Python to PATH** saat instalasi.
- **Koneksi internet pada pemasangan pertama**, untuk mengunduh Streamlit dan dependensinya. Setelah terpasang, aplikasi dapat berjalan offline.

### Cara 1 — Launcher sekali klik (disarankan)

1. Unduh/clone repositori ini, lalu buka foldernya.
2. **Windows:** klik dua kali `Agenda Kepala Bakom.bat`.
   **macOS:** klik dua kali `Agenda Kepala Bakom.command`. Bila macOS menolak karena file dari internet, klik kanan file tersebut lalu pilih **Open**; bila tetap terbuka sebagai teks, jalankan sekali di Terminal: `chmod +x "Agenda Kepala Bakom.command"`.
3. Pada jalan pertama, launcher otomatis membuat virtual environment (`env/`), menginstal dependensi dari `requirements.txt`, lalu menjalankan aplikasi. Proses ini bisa memakan beberapa menit.
4. Browser terbuka otomatis ke `http://127.0.0.1:8501`. Bila tidak terbuka, buka alamat itu manual.
5. Untuk berhenti, tutup jendela terminal launcher atau tekan `Ctrl+C` di jendela tersebut.
6. Pada jalan berikutnya cukup klik dua kali launcher lagi; instalasi tidak diulang. Bila aplikasi sudah berjalan, launcher langsung membuka browser ke aplikasi yang sama.

### Cara 2 — Manual lewat terminal

```bash
# 1. Masuk ke folder proyek
cd jurnal-agenda-kepala-bakom

# 2. Buat dan aktifkan virtual environment
python -m venv env
# Windows:
env\Scripts\activate
# macOS/Linux:
source env/bin/activate

# 3. Instal dependensi
pip install -r requirements.txt

# 4. Jalankan aplikasi (hanya localhost)
streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

Lalu buka `http://127.0.0.1:8501` di browser.

### Pemakaian pertama

1. Folder data (`uploaded_files/`, `backups/`) dan file `data_kegiatan.json` dibuat otomatis saat aplikasi pertama berjalan; tidak perlu dibuat manual.
2. Catat agenda lewat menu **Input Agenda**, atau klik tanggal pada kalender Dashboard.
3. Unduh rekap lewat tombol **Unduh Kegiatan** di Dashboard (bulanan) atau di dialog tanggal (harian).
4. Panel **Backup & Restore** di sidebar menyediakan unduh backup manual dan pemulihan data dari file ZIP backup.

## Penyimpanan Data & Keamanan

```
Website Kegiatan Kepala Bakom/
├─ app.py                  # aplikasi
├─ data_kegiatan.json      # seluruh catatan agenda
├─ data_kegiatan.json.bak  # salinan pengaman data
├─ uploaded_files/         # semua file lampiran
└─ backups/                # backup ZIP harian (14 hari terakhir)
```

- Aplikasi hanya terikat ke `127.0.0.1` (localhost) karena tidak memakai login; jangan mengubah alamat bind ke jaringan kantor.
- Backup otomatis berada di disk yang sama dengan data. Untuk keamanan ekstra, salin berkala file ZIP di folder `backups/` ke flashdisk atau hard disk eksternal.
- Repositori ini hanya berisi kode sumber; data agenda dan lampiran asli tidak disertakan.

## Struktur Repositori

```
app.py                      # seluruh aplikasi Streamlit
requirements.txt            # dependensi Python
logo_bakom.svg              # logo instansi
Agenda Kepala Bakom.bat     # launcher Windows
Agenda Kepala Bakom.command # launcher macOS
README.md                   # dokumentasi ini
```

## Catatan Portfolio

Proyek ini dikembangkan selama magang/PKL di Sekretariat Badan Komunikasi Pemerintah RI untuk mendigitalkan pencatatan agenda pimpinan beserta dokumen pendukungnya.
