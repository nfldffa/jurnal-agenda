#!/bin/bash
# Jalankan Jurnal Agenda (Badan Komunikasi Pemerintah)
# ============================================================
# Cara pakai: klik dua kali file ini di Finder (Mac).
# Aplikasi Streamlit akan berjalan dan browser terbuka otomatis
# di http://localhost:8501
# Jangan tutup jendela Terminal ini selama aplikasi dipakai.
# Untuk berhenti: tekan Ctrl+C di jendela ini.
#
# File ini harus berada di folder yang sama dengan app.py
# (beserta data_kegiatan.json, folder uploaded_files, dan
#  folder .streamlit bila ada).
# ============================================================

# Pindah ke folder tempat file ini berada
cd "$(dirname "$0")" || exit 1

echo "=============================================="
echo "  Jurnal Agenda - Badan Komunikasi Pemerintah"
echo "=============================================="
echo ""

# 0. Bila aplikasi sudah berjalan, buka browser saja
if lsof -iTCP:8501 -sTCP:LISTEN -n -P >/dev/null 2>&1; then
    echo "Aplikasi sepertinya sudah berjalan di http://localhost:8501"
    echo "Membuka browser saja (tidak menjalankan lagi)."
    open "http://localhost:8501"
    echo ""
    echo "Tekan Enter untuk menutup."
    read -r
    exit 0
fi

# 1. Periksa Python 3
if ! command -v python3 >/dev/null 2>&1; then
    echo "Python 3 tidak ditemukan di Mac ini."
    echo "Instal dulu dari https://www.python.org/downloads/"
    echo "lalu klik dua kali file ini lagi."
    echo ""
    echo "Tekan Enter untuk menutup."
    read -r
    exit 1
fi

# 2. Pakai virtualenv di folder ini bila ada
if [ -f "env/bin/activate" ]; then
    echo "Mengaktifkan virtualenv (env)..."
    # shellcheck disable=SC1091
    source env/bin/activate
elif [ -f "venv/bin/activate" ]; then
    echo "Mengaktifkan virtualenv (venv)..."
    # shellcheck disable=SC1091
    source venv/bin/activate
elif [ -f ".venv/bin/activate" ]; then
    echo "Mengaktifkan virtualenv (.venv)..."
    # shellcheck disable=SC1091
    source .venv/bin/activate
fi

# 3. Periksa Streamlit; bila belum ada, buatkan virtualenv sendiri
if ! python3 -m streamlit --version >/dev/null 2>&1; then
    echo "Streamlit belum terpasang. Menyiapkan lingkungan sendiri..."
    echo "(Hanya sekali saja saat pertama kali; agak lama, mohon tunggu.)"
    if [ ! -d "venv" ]; then
        python3 -m venv venv || {
            echo "Gagal membuat virtualenv."
            echo "Coba instal Python dari https://www.python.org/downloads/"
            echo "lalu klik dua kali file ini lagi."
            echo ""
            echo "Tekan Enter untuk menutup."
            read -r
            exit 1
        }
    fi
    # shellcheck disable=SC1091
    source venv/bin/activate
    python3 -m pip install --upgrade pip && { [ -f requirements.txt ] && python3 -m pip install --upgrade -r requirements.txt || python3 -m pip install --upgrade streamlit pandas; } || {
        echo "Gagal menginstal Streamlit. Periksa koneksi internet,"
        echo "lalu klik dua kali file ini lagi."
        echo ""
        echo "Tekan Enter untuk menutup."
        read -r
        exit 1
    }
fi

# 4. Tentukan file aplikasi (app.py, atau app-*.py bila app.py tidak ada)
APP="app.py"
if [ ! -f "$APP" ]; then
    APP=$(ls app-*.py 2>/dev/null | head -n 1)
fi
if [ -z "$APP" ] || [ ! -f "$APP" ]; then
    echo "File app.py tidak ditemukan di folder ini."
    echo "Letakkan file ini di folder yang sama dengan app.py,"
    echo "lalu klik dua kali lagi."
    echo ""
    echo "Tekan Enter untuk menutup."
    read -r
    exit 1
fi

echo "Menjalankan $APP ..."
echo "Browser akan terbuka otomatis di http://localhost:8501"
echo "Jangan tutup jendela ini selama aplikasi dipakai."
echo "Untuk berhenti, tekan Ctrl+C di jendela ini."
echo ""

python3 -m streamlit run "$APP" --server.address 127.0.0.1 --server.port 8501

echo ""
echo "Aplikasi berhenti."
echo "Tekan Enter untuk menutup."
read -r
