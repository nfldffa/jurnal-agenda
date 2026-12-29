@echo off
REM Jalankan Jurnal Agenda (Badan Komunikasi Pemerintah)
REM Klik dua kali file ini di File Explorer Windows.
REM Aplikasi Streamlit akan berjalan dan browser terbuka otomatis
REM di http://localhost:8501
REM Jangan tutup jendela ini selama aplikasi dipakai.
REM Untuk berhenti: tekan Ctrl+C di jendela ini.
REM File ini harus berada di folder yang sama dengan app.py.

cd /d "%~dp0"

echo ==============================================
echo   Jurnal Agenda - Badan Komunikasi Pemerintah
echo ==============================================
echo(

REM 0. Bila aplikasi sudah berjalan, buka browser saja
netstat -ano | findstr /C:":8501" | findstr "LISTENING" >nul 2>&1
if not errorlevel 1 goto :sudah_jalan

REM 0a. Periksa Python
python --version >nul 2>&1
if errorlevel 1 goto :tanpa_python

REM 1. Pakai virtualenv di folder ini bila ada
if exist "env\Scripts\activate.bat" goto :pakai_env
if exist "venv\Scripts\activate.bat" goto :pakai_venv
if exist ".venv\Scripts\activate.bat" goto :pakai_dotvenv
goto :cek_streamlit

:pakai_env
echo Mengaktifkan virtualenv (env)...
call env\Scripts\activate.bat
goto :cek_streamlit

:pakai_venv
echo Mengaktifkan virtualenv (venv)...
call venv\Scripts\activate.bat
goto :cek_streamlit

:pakai_dotvenv
echo Mengaktifkan virtualenv (.venv)...
call .venv\Scripts\activate.bat
goto :cek_streamlit

:cek_streamlit
python -m streamlit --version >nul 2>&1
if not errorlevel 1 goto :cari_app
echo Streamlit belum terpasang. Menginstal (hanya sekali saja)...
if exist requirements.txt (python -m pip install --upgrade -r requirements.txt) else (python -m pip install --upgrade streamlit pandas)
python -m streamlit --version >nul 2>&1
if errorlevel 1 goto :gagal_instal
goto :cari_app

:tanpa_python
echo Python belum terpasang di komputer ini.
echo Instal dulu dari https://www.python.org/downloads/
echo lalu klik dua kali file ini lagi.
echo(
pause
exit /b 1

:gagal_instal
echo Gagal menginstal Streamlit. Periksa koneksi internet,
echo lalu klik dua kali file ini lagi.
echo(
pause
exit /b 1

:cari_app
set APP=app.py
if exist "%APP%" goto :jalan
for %%f in (app-*.py) do set APP=%%f
if exist "%APP%" goto :jalan
echo File app.py tidak ditemukan di folder ini.
echo Letakkan file ini di folder yang sama dengan app.py,
echo lalu klik dua kali lagi.
echo(
pause
exit /b 1

:jalan
echo Menjalankan %APP% ...
echo Browser akan terbuka otomatis di http://localhost:8501
echo Jangan tutup jendela ini selama aplikasi dipakai.
echo Untuk berhenti, tekan Ctrl+C di jendela ini.
echo(
python -m streamlit run "%APP%" --server.address 127.0.0.1 --server.port 8501
echo(
echo Aplikasi berhenti.
pause
exit /b 0

:sudah_jalan
echo Aplikasi sepertinya sudah berjalan di http://localhost:8501
echo Membuka browser saja (tidak menjalankan lagi).
start "" "http://localhost:8501"
echo(
pause
exit /b 0
