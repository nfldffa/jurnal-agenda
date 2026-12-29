__author__ = 'Naufal Daffa Erlangga'
__copyright__ = 'Copyright (c) 2026 Naufal Daffa Erlangga'

import streamlit as st
import pandas as pd
import json
import os
import base64
import html
from datetime import datetime, date
import calendar
import io
import zipfile
import mimetypes
import hashlib
import re
import shutil
import tempfile
import threading
import time


# ── Load logo (cari file SVG/PNG di folder yang sama dengan app.py) ──────────
def load_logo_b64():
    candidates = [
        (os.path.join(os.path.dirname(__file__), "logo_bakom.svg"), "image/svg+xml"),
        ("logo_bakom.svg", "image/svg+xml"),
        (os.path.join(os.path.dirname(__file__), "assets", "logo_bakom.svg"), "image/svg+xml"),
        (os.path.join(os.path.dirname(__file__), "logo_bakom.png"), "image/png"),
        ("logo_bakom.png", "image/png"),
    ]
    for path, mime in candidates:
        if os.path.exists(path):
            with open(path, "rb") as f:
                return base64.b64encode(f.read()).decode(), mime
    return "", ""


LOGO_B64, LOGO_MIME = load_logo_b64()
LOGO_PATH = next(
    (p for p in [
        os.path.join(os.path.dirname(__file__), "logo_bakom.svg"),
        "logo_bakom.svg",
        os.path.join(os.path.dirname(__file__), "logo_bakom.png"),
        "logo_bakom.png",
    ] if os.path.exists(p)),
    None,
)

st.set_page_config(
    page_title="Jurnal Agenda - Badan Komunikasi Pemerintah",
    page_icon=LOGO_PATH,
    layout="wide",
    initial_sidebar_state="expanded",
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "data_kegiatan.json")
DATA_BACKUP_FILE = os.path.join(BASE_DIR, "data_kegiatan.json.bak")
BACKUP_DIR = os.path.join(BASE_DIR, "backups")
BACKUP_RETENTION_DAYS = 14
os.makedirs(BACKUP_DIR, exist_ok=True)
UPLOAD_DIR = os.path.join(BASE_DIR, "uploaded_files")
os.makedirs(UPLOAD_DIR, exist_ok=True)
STATIC_DIR = os.path.join(BASE_DIR, "static")
os.makedirs(STATIC_DIR, exist_ok=True)
MAX_FILE_MB = 5
MAX_FILE_BYTES = MAX_FILE_MB * 1024 * 1024
MAX_UPLOAD_FILES = 20
MAX_UPLOAD_TOTAL_BYTES = 25 * 1024 * 1024
DATA_LOCK = threading.RLock()


# Nama hari/bulan Indonesia (hardcode, tidak bergantung locale sistem)
NAMA_HARI_ID = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
NAMA_BULAN_ID = ["", "Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember"]
NAMA_BULAN_SINGKAT_ID = ["", "Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def fmt_tgl_id(d, singkat=False):
    bln = NAMA_BULAN_SINGKAT_ID[d.month] if singkat else NAMA_BULAN_ID[d.month]
    if singkat:
        return f"{d.day:02d} {bln} {d.year}"
    return f"{NAMA_HARI_ID[d.weekday()]}, {d.day:02d} {bln} {d.year}"


# Font formal Plus Jakarta Sans tertanam agar tetap tampil tanpa internet
FONT_LATIN_B64 = (
    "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"
)
FONT_LATIN_EXT_B64 = (
    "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"
)
FONT_CSS = (
    "@font-face{font-family:'Plus Jakarta Sans';font-style:normal;font-weight:200 800;font-display:swap;"
    f"src:url(data:font/woff2;base64,{FONT_LATIN_B64}) format('woff2');"
    "unicode-range:U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD;}"
    "@font-face{font-family:'Plus Jakarta Sans';font-style:normal;font-weight:200 800;font-display:swap;"
    f"src:url(data:font/woff2;base64,{FONT_LATIN_EXT_B64}) format('woff2');"
    "unicode-range:U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,U+0308,U+0329,U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C4,U+2113,U+2C60-2C7F,U+A720-A7FF;}"
)

# ── Global CSS (Light = Biru #3B82F6 & Putih, Dark = Gold #D5B56E & Navy) ────
st.markdown("""
<style>
/*FONT_CSS*/
:root,
html[data-theme="light"],
html[data-theme="light"] body,
html[data-theme="light"] .stApp,
html[data-theme="light"] [data-theme] {
  color-scheme: light !important;
  --primary-color: #3B82F6 !important;
  --background-color: #F3F6FA !important;
  --secondary-background-color: #FFFFFF !important;
  --text-color: #0B192C !important;
  --theme-accent: #2563EB;
  --theme-accent-hover: #1D4ED8;
  --theme-accent-fg: #FFFFFF;
  --focus-ring: rgba(37, 99, 235, 0.45);
  --input-bg: #FFFFFF;
  --input-border: #CBD5E1;
  --sb-track: #E6EDF6;
  --sb-thumb: #9FB8D8;
  --nav-accent: #2563EB;
  --nav-accent-fg: #FFFFFF;
  --nav-bg: #EFF6FF;
  --nav-s: #BFDBFE;
  --bg: #F3F6FA;
  --surface: #FFFFFF;
  --surface-alt: #F1F5F9;
  --border: #DCE4EE;
  --border-s: #CBD5E1;
  --txt1: #0B192C;
  --txt2: #334155;
  --txt3: #52657D;
  --accent-bg: #EFF6FF;
  --accent-s: #BFDBFE;
  --success: #059669;
  --success-bg: #ECFDF5;
  --danger: #B91C1C;
  --danger-bg: #FEF2F2;
  --danger-s: #FECACA;
  --warn: #D97706;
  --warn-bg: #FFFBEB;
  --r: 9px;
  --rl: 12px;
  --sh: 0 1px 3px rgba(11,25,44,.06), 0 1px 2px rgba(11,25,44,.04);
  --sh-card: 0 4px 14px rgba(11,25,44,.06);
  --tr: all .18s cubic-bezier(.4,0,.2,1);
}

html[data-theme="dark"],
html[data-theme="dark"] body,
html[data-theme="dark"] .stApp,
html[data-theme="dark"] [data-theme] {
  color-scheme: dark !important;
  --primary-color: #D5B56E !important;
  --background-color: #071120 !important;
  --secondary-background-color: #0E203B !important;
  --text-color: #F1F5F9 !important;
  --theme-accent: #D5B56E;
  --theme-accent-hover: #E3C87F;
  --theme-accent-fg: #071120;
  --focus-ring: rgba(213, 181, 110, 0.24);
  --input-bg: #0A172B;
  --input-border: #2E528A;
  --sb-track: #0A1930;
  --sb-thumb: #7A6535;
  --nav-accent: #D5B56E;
  --nav-accent-fg: #071120;
  --nav-bg: #2B2309;
  --nav-s: #6B5A1E;
  --bg: #071120;
  --surface: #0E203B;
  --surface-alt: #152D52;
  --border: #1F3B66;
  --border-s: #2E528A;
  --txt1: #F1F5F9;
  --txt2: #CBD5E1;
  --txt3: #8FA3C4;
  --accent-bg: #2B2309;
  --accent-s: #6B5A1E;
  --success: #10B981;
  --success-bg: #06281E;
  --danger: #F87171;
  --danger-bg: #2D0F14;
  --danger-s: #7F1D1D;
  --warn: #D97706;
  --warn-bg: #271A02;
  --sh: 0 2px 6px rgba(0,0,0,.24);
  --sh-card: 0 6px 18px rgba(0,0,0,.32);
}

::selection, input::selection, textarea::selection {
  background-color: var(--theme-accent) !important;
  color: var(--theme-accent-fg) !important;
}

/* ── SCROLLBAR ───────────────────────────────────────────────────────────── */
html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"],
[data-testid="stSidebar"], [data-testid="stSidebarContent"],
[data-testid="stSidebarUserContent"] {
  scrollbar-width: thin !important;
  scrollbar-color: var(--sb-thumb) var(--sb-track) !important;
}
::-webkit-scrollbar {
  width: 9px !important;
  height: 9px !important;
}
::-webkit-scrollbar-track {
  background: var(--sb-track) !important;
}
::-webkit-scrollbar-thumb {
  background-color: var(--sb-thumb) !important;
  border-radius: 8px !important;
  border: 2px solid transparent !important;
  background-clip: content-box !important;
}
::-webkit-scrollbar-thumb:hover {
  background-color: var(--theme-accent) !important;
  border-width: 1px !important;
}
::-webkit-scrollbar-button {
  display: none !important;
  width: 0 !important;
  height: 0 !important;
}
::-webkit-scrollbar-corner {
  background: transparent !important;
}

[data-testid="stMainBlockContainer"] {
  padding-top: 2rem !important;
}
body, button, input, textarea, select, option, label,
body *:not(svg):not(path):not([data-testid="stIconMaterial"]):not(.material-symbols-rounded):not(.material-symbols-outlined) {
  font-family: 'Plus Jakarta Sans', system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif !important;
}
html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
  font-family: 'Plus Jakarta Sans', system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif !important;
  background-color: var(--bg) !important;
  color: var(--txt1) !important;
  transition: background-color .2s ease, color .2s ease;
}

/* Sembunyikan iframe controller & menu deploy kanan (JANGAN sembunyikan stToolbar) */
div[data-testid="stElementContainer"]:has(iframe[height="1"]),
div[data-testid="stElementContainer"]:has(iframe[height="0"]),
iframe[height="1"], iframe[height="0"],
[data-testid="stToolbarActions"],
[data-testid="stAppDeployButton"],
[data-testid="stDeployButton"], .stDeployButton,
[data-testid="stMainMenu"], #MainMenu, footer,
[data-testid="stDecoration"], [data-testid="stStatusWidget"] {
  display: none !important;
  visibility: hidden !important;
  height: 0 !important;
}

header[data-testid="stHeader"],
[data-testid="stToolbar"] {
  background: transparent !important;
  pointer-events: none !important;
  border-bottom: none !important;
  box-shadow: none !important;
  z-index: 999990 !important;
}

/* ── TOMBOL CLOSE / OPEN SIDEBAR BAWAAN STREAMLIT ────────────────────────── */
[data-testid="stSidebarHeader"],
[data-testid="stSidebarCollapseButton"],
[data-testid="stSidebarCollapsedControl"],
[data-testid="collapsedControl"],
[data-testid="stExpandSidebarButton"] {
  pointer-events: auto !important;
  opacity: 1 !important;
  visibility: visible !important;
  z-index: 999995 !important;
}

[data-testid="stSidebarCollapsedControl"],
[data-testid="collapsedControl"],
[data-testid="stExpandSidebarButton"] {
  position: fixed !important;
  top: 14px !important;
  left: 16px !important;
}

[data-testid="stSidebarCollapseButton"] button,
[data-testid="stSidebarCollapsedControl"] button,
[data-testid="collapsedControl"] button,
button[data-testid="stExpandSidebarButton"],
[data-testid="stExpandSidebarButton"] button,
section[data-testid="stSidebar"] button[data-testid="stBaseButton-headerNoPadding"],
header[data-testid="stHeader"] button[data-testid="stBaseButton-headerNoPadding"] {
  width: 32px !important;
  height: 32px !important;
  min-width: 32px !important;
  min-height: 32px !important;
  padding: 0 !important;
  display: inline-flex !important;
  align-items: center !important;
  justify-content: center !important;
  color: var(--txt2) !important;
  background-color: transparent !important;
  border: 1px solid transparent !important;
  border-radius: 8px !important;
  pointer-events: auto !important;
  opacity: 1 !important;
  visibility: visible !important;
  box-shadow: none !important;
  transition: var(--tr) !important;
}

[data-testid="stSidebarCollapsedControl"] button,
[data-testid="collapsedControl"] button,
button[data-testid="stExpandSidebarButton"],
[data-testid="stExpandSidebarButton"] button,
header[data-testid="stHeader"] button[data-testid="stBaseButton-headerNoPadding"] {
  background-color: var(--surface) !important;
  border-color: var(--border) !important;
  box-shadow: 0 2px 8px rgba(0,0,0,0.10) !important;
}

[data-testid="stSidebarCollapseButton"] button:hover,
[data-testid="stSidebarCollapsedControl"] button:hover,
[data-testid="collapsedControl"] button:hover,
button[data-testid="stExpandSidebarButton"]:hover,
[data-testid="stExpandSidebarButton"] button:hover,
section[data-testid="stSidebar"] button[data-testid="stBaseButton-headerNoPadding"]:hover,
header[data-testid="stHeader"] button[data-testid="stBaseButton-headerNoPadding"]:hover {
  background-color: var(--surface-alt) !important;
  color: var(--nav-accent) !important;
  border-color: var(--border) !important;
  transform: none !important;
}

[data-testid="stSidebarCollapseButton"] button svg,
[data-testid="stSidebarCollapsedControl"] button svg,
[data-testid="collapsedControl"] button svg,
button[data-testid="stExpandSidebarButton"] svg,
[data-testid="stExpandSidebarButton"] button svg,
section[data-testid="stSidebar"] button[data-testid="stBaseButton-headerNoPadding"] svg,
header[data-testid="stHeader"] button[data-testid="stBaseButton-headerNoPadding"] svg,
[data-testid="stSidebarCollapseButton"] button [data-testid="stIconMaterial"],
[data-testid="stSidebarCollapsedControl"] button [data-testid="stIconMaterial"],
[data-testid="collapsedControl"] button [data-testid="stIconMaterial"],
button[data-testid="stExpandSidebarButton"] [data-testid="stIconMaterial"],
[data-testid="stExpandSidebarButton"] button [data-testid="stIconMaterial"] {
  color: inherit !important;
  fill: currentColor !important;
  stroke: currentColor !important;
  opacity: 1 !important;
}

/* ── SIDEBAR & MENU NAVIGASI ─────────────────────────────────────────────── */
[data-testid="stSidebar"],
[data-testid="stSidebar"] > div:first-child,
[data-testid="stSidebarContent"],
[data-testid="stSidebarUserContent"] {
  background-color: var(--surface) !important;
  color: var(--txt1) !important;
}
[data-testid="stSidebar"] {
  border-right: 1px solid var(--border) !important;
}
[data-testid="stSidebar"] > div:first-child,
[data-testid="stSidebarContent"],
[data-testid="stSidebarUserContent"] {
  padding-top: 0.35rem !important;
}
[data-testid="stSidebar"] .stRadio > label {
  display: none !important;
}

[data-testid="stSidebar"] .stRadio div[role="radiogroup"] {
  gap: 6px !important;
}
[data-testid="stSidebar"] .stRadio label[data-baseweb="radio"],
[data-testid="stSidebar"] .stRadio label[data-testid="stRadioOption"] {
  font-size: 14px !important;
  font-weight: 600 !important;
  padding: 10px 14px !important;
  border-radius: var(--r) !important;
  border: 1px solid transparent !important;
  background-color: transparent !important;
  transition: var(--tr) !important;
}
[data-testid="stSidebar"] .stRadio label[data-baseweb="radio"] p,
[data-testid="stSidebar"] .stRadio label[data-baseweb="radio"] span,
[data-testid="stSidebar"] .stRadio label[data-baseweb="radio"] div:last-child,
[data-testid="stSidebar"] .stRadio label[data-testid="stRadioOption"] p,
[data-testid="stSidebar"] .stRadio label[data-testid="stRadioOption"] span {
  color: var(--txt1) !important;
}
[data-testid="stSidebar"] .stRadio label[data-baseweb="radio"]:hover,
[data-testid="stSidebar"] .stRadio label[data-testid="stRadioOption"]:hover {
  background-color: var(--surface-alt) !important;
}
[data-testid="stSidebar"] .stRadio label[data-baseweb="radio"]:has(input:checked),
[data-testid="stSidebar"] .stRadio label[data-testid="stRadioOption"][data-selected="true"] {
  background-color: var(--nav-bg) !important;
  border-color: var(--nav-s) !important;
  box-shadow: inset 3px 0 0 var(--nav-accent) !important;
}
[data-testid="stSidebar"] .stRadio label[data-baseweb="radio"]:has(input:checked) p,
[data-testid="stSidebar"] .stRadio label[data-baseweb="radio"]:has(input:checked) span,
[data-testid="stSidebar"] .stRadio label[data-baseweb="radio"]:has(input:checked) div:last-child,
[data-testid="stSidebar"] .stRadio label[data-testid="stRadioOption"][data-selected="true"] p,
[data-testid="stSidebar"] .stRadio label[data-testid="stRadioOption"][data-selected="true"] span {
  color: var(--nav-accent) !important;
  font-weight: 700 !important;
}

/* Lingkaran bullet radio */
[data-testid="stSidebar"] .stRadio label[data-testid="stRadioOption"] > div > div:first-child,
label[data-baseweb="radio"] > div:first-child {
  background-color: transparent !important;
  border: 2px solid var(--nav-accent) !important;
  box-shadow: none !important;
}
[data-testid="stSidebar"] .stRadio label[data-testid="stRadioOption"] > div > div:first-child > div,
label[data-baseweb="radio"] > div:first-child > div {
  background-color: transparent !important;
}
[data-testid="stSidebar"] .stRadio label[data-testid="stRadioOption"][data-selected="true"] > div > div:first-child,
label[data-baseweb="radio"]:has(input:checked) > div:first-child {
  background-color: var(--nav-accent) !important;
  border-color: var(--nav-accent) !important;
}
[data-testid="stSidebar"] .stRadio label[data-testid="stRadioOption"][data-selected="true"] > div > div:first-child > div,
label[data-baseweb="radio"]:has(input:checked) > div:first-child > div {
  background-color: var(--nav-accent-fg) !important;
}

/* ── INPUT, TEXTAREA, DATE INPUT & SELECTBOX (SINGLE CRISP BORDER & ANTI-AUTOFILL) ── */
[data-testid="stTextInputRootElement"],
[data-testid="stTextAreaRootElement"],
[data-testid="stTextInput"] > div > div[data-baseweb="input"],
[data-testid="stTextArea"] > div > div[data-baseweb="textarea"],
[data-testid="stDateInput"] [data-baseweb="input"],
[data-testid="stDateInputField"],
[data-testid="stDateInput"] .react-aria-DateField,
[data-testid="stSelectbox"] [data-baseweb="select"] > div,
[data-testid="stSelectbox"] .react-aria-ComboBox > div[role="group"] {
  background-color: var(--input-bg) !important;
  color: var(--txt1) !important;
  border: 1.5px solid var(--input-border) !important;
  border-radius: var(--r) !important;
  box-shadow: none !important;
  outline: none !important;
  transition: border-color .16s ease, box-shadow .16s ease !important;
}

[data-testid="stTextInputRootElement"] div,
[data-testid="stTextAreaRootElement"] div,
[data-testid="stTextInput"] [data-baseweb="input"],
[data-testid="stTextInput"] [data-baseweb="input"] div,
[data-testid="stTextInput"] [data-baseweb="base-input"],
[data-testid="stTextArea"] [data-baseweb="textarea"],
[data-testid="stTextArea"] [data-baseweb="textarea"] div,
[data-testid="stTextArea"] [data-baseweb="base-input"],
[data-testid="stDateInput"] [data-baseweb="base-input"],
[data-testid="stDateInput"] [data-baseweb="input"] > div,
[data-testid="stSelectbox"] [data-baseweb="select"] > div > div {
  background-color: var(--input-bg) !important;
  border: none !important;
  outline: none !important;
  box-shadow: none !important;
}

[data-testid="InputInstructions"],
[data-testid="InputInstructions"] > div,
[data-testid="InputInstructions"] span {
  background-color: transparent !important;
  border: none !important;
  outline: none !important;
  box-shadow: none !important;
  color: var(--txt3) !important;
  font-size: 11px !important;
  padding-top: 3px !important;
}

[data-testid="stTextInputRootElement"],
[data-testid="stTextInput"] > div > div[data-baseweb="input"],
[data-testid="stDateInputField"],
[data-testid="stDateInput"] [data-baseweb="input"],
[data-testid="stSelectbox"] [data-baseweb="select"] > div,
[data-testid="stSelectbox"] .react-aria-ComboBox > div[role="group"] {
  min-height: 42px !important;
}

[data-testid="stTextAreaRootElement"],
[data-testid="stTextArea"] > div > div[data-baseweb="textarea"] {
  min-height: 110px !important;
  padding: 2px !important;
}

[data-testid="stTextInputRootElement"]:hover,
[data-testid="stTextAreaRootElement"]:hover,
[data-testid="stTextInput"] > div > div[data-baseweb="input"]:hover,
[data-testid="stTextArea"] > div > div[data-baseweb="textarea"]:hover,
[data-testid="stDateInput"] [data-baseweb="input"]:hover,
[data-testid="stDateInputField"]:hover,
[data-testid="stSelectbox"] [data-baseweb="select"] > div:hover,
[data-testid="stSelectbox"] .react-aria-ComboBox > div[role="group"]:hover {
  border-color: var(--theme-accent) !important;
}

[data-testid="stTextInputRootElement"]:focus-within,
[data-testid="stTextAreaRootElement"]:focus-within,
[data-testid="stTextInput"] > div > div[data-baseweb="input"]:focus-within,
[data-testid="stTextArea"] > div > div[data-baseweb="textarea"]:focus-within,
[data-testid="stDateInput"] [data-baseweb="input"]:focus-within,
[data-testid="stDateInputField"]:focus-within,
[data-testid="stSelectbox"] [data-baseweb="select"]:focus-within > div,
[data-testid="stSelectbox"] [data-baseweb="select"] > div[aria-expanded="true"],
[data-testid="stSelectbox"] .react-aria-ComboBox > div[role="group"]:focus-within {
  border-color: var(--theme-accent) !important;
  box-shadow: 0 0 0 3px var(--focus-ring) !important;
  outline: none !important;
}

[data-testid="stTextInput"] input,
[data-testid="stDateInput"] input {
  background-color: var(--input-bg) !important;
  color: var(--txt1) !important;
  -webkit-text-fill-color: var(--txt1) !important;
  caret-color: var(--theme-accent) !important;
  border: none !important;
  outline: none !important;
  box-shadow: 0 0 0 1000px var(--input-bg) inset !important;
  -webkit-box-shadow: 0 0 0 1000px var(--input-bg) inset !important;
  border-radius: calc(var(--r) - 2px) !important;
  padding: 8px 12px !important;
  font-size: 13.5px !important;
}

[data-testid="stTextArea"] textarea {
  background-color: var(--input-bg) !important;
  color: var(--txt1) !important;
  -webkit-text-fill-color: var(--txt1) !important;
  caret-color: var(--theme-accent) !important;
  border: none !important;
  outline: none !important;
  box-shadow: 0 0 0 1000px var(--input-bg) inset !important;
  -webkit-box-shadow: 0 0 0 1000px var(--input-bg) inset !important;
  border-radius: calc(var(--r) - 2px) !important;
  padding: 10px 12px !important;
  font-size: 13.5px !important;
  line-height: 1.6 !important;
  resize: vertical !important;
}

input:-webkit-autofill,
input:-webkit-autofill:hover,
input:-webkit-autofill:focus,
input:-webkit-autofill:active,
textarea:-webkit-autofill,
textarea:-webkit-autofill:hover,
textarea:-webkit-autofill:focus,
textarea:-webkit-autofill:active {
  -webkit-box-shadow: 0 0 0 1000px var(--input-bg) inset !important;
  box-shadow: 0 0 0 1000px var(--input-bg) inset !important;
  -webkit-text-fill-color: var(--txt1) !important;
  caret-color: var(--theme-accent) !important;
  transition: background-color 99999s ease-in-out 0s !important;
}

[data-testid="stTextInput"] input::placeholder,
[data-testid="stTextArea"] textarea::placeholder {
  color: var(--txt3) !important;
  -webkit-text-fill-color: var(--txt3) !important;
  opacity: 1 !important;
}

.stDateInput svg {
  fill: var(--txt2) !important;
  color: var(--txt2) !important;
}

.stTextInput label, .stTextArea label, .stSelectbox label,
.stDateInput label, .stFileUploader label, [data-testid="stWidgetLabel"] p {
  color: var(--txt2) !important;
  font-size: 13px !important;
  font-weight: 600 !important;
  margin-bottom: 4px !important;
}

/* ── SELECTBOX & POPOVER MENU ────────────────────────────────────────────── */
[data-baseweb="select"] span,
[data-baseweb="select"] div {
  color: var(--txt1) !important;
}
[data-baseweb="select"] svg {
  fill: var(--txt2) !important;
}
[data-testid="stSelectbox"] input[role="combobox"] {
  background-color: transparent !important;
  color: var(--txt1) !important;
  caret-color: var(--theme-accent) !important;
  -webkit-text-fill-color: var(--txt1) !important;
}
[data-testid="stSelectbox"] button {
  color: var(--txt2) !important;
}
[data-testid="stSelectbox"] button svg {
  fill: var(--txt2) !important;
}

/* ── DATE INPUT & KALENDER POPUP ─────────────────────────────────────────── */
/* Field tanggal satu garis: kontainer luar saja yang punya border */
[data-testid="stDateInput"] .react-aria-DateField {
  background-color: transparent !important;
  border: none !important;
  border-radius: 0 !important;
  box-shadow: none !important;
  outline: none !important;
}
[data-testid="stDateInput"] [role="spinbutton"],
[data-testid="stDateInput"] [data-type="literal"] {
  color: var(--txt1) !important;
  -webkit-text-fill-color: var(--txt1) !important;
}
[data-testid="stDateInput"] button {
  color: var(--txt2) !important;
}
[data-testid="stDateInput"] button svg {
  fill: var(--txt2) !important;
}
[data-testid="stDateInputCalendar"] {
  background-color: var(--surface) !important;
  color: var(--txt1) !important;
  border: 1px solid var(--border) !important;
  border-radius: var(--rl) !important;
  box-shadow: var(--sh) !important;
}
[data-testid="stDateInputCalendar"] header button {
  color: var(--txt1) !important;
  background-color: transparent !important;
}
[data-testid="stDateInputCalendar"] header button:hover {
  background-color: var(--surface-alt) !important;
}
[data-testid="stDateInputCalendar"] header button svg {
  fill: var(--txt1) !important;
}
[data-testid="stDateInputCalendar"] table[role="grid"] {
  background-color: var(--surface) !important;
  color: var(--txt1) !important;
}
[data-testid="stDateInputCalendar"] table[role="grid"] th {
  color: var(--txt2) !important;
}
[data-testid="stDateInputCalendar"] table[role="grid"] td div[role="button"] {
  color: var(--txt1) !important;
  background-color: transparent !important;
}
[data-testid="stDateInputCalendar"] table[role="grid"] td div[role="button"]:hover {
  background-color: var(--surface-alt) !important;
}
[data-testid="stDateInputCalendar"] table[role="grid"] td[aria-selected="true"] div[role="button"] {
  background-color: var(--theme-accent) !important;
  color: var(--theme-accent-fg) !important;
}
[data-testid="stDateInputCalendar"] table[role="grid"] td[aria-disabled="true"] div[role="button"] {
  color: var(--txt3) !important;
  opacity: .55 !important;
}
[data-testid="stDateInputCalendar"] [role="listbox"],
[role="listbox"] {
  background-color: var(--surface) !important;
  color: var(--txt1) !important;
  border: 1px solid var(--border) !important;
}
[data-testid="stDateInputCalendar"] [role="option"],
[role="listbox"] [role="option"] {
  color: var(--txt1) !important;
  background-color: var(--surface) !important;
}
[data-testid="stDateInputCalendar"] [role="option"][aria-selected="true"],
[role="listbox"] [role="option"][aria-selected="true"] {
  color: var(--theme-accent) !important;
  background-color: var(--accent-bg) !important;
}

[data-baseweb="popover"],
[data-baseweb="popover"] > div,
[data-baseweb="popover"] > div > div,
[data-baseweb="menu"],
[role="listbox"] {
  background-color: var(--surface) !important;
  color: var(--txt1) !important;
  border-color: var(--border) !important;
}
[data-baseweb="popover"] {
  border: 1px solid var(--border) !important;
  border-radius: var(--r) !important;
  box-shadow: 0 10px 28px rgba(0, 0, 0, 0.16) !important;
}
[role="option"] {
  background-color: var(--surface) !important;
  color: var(--txt1) !important;
}
[role="option"]:hover,
[role="option"][aria-selected="true"] {
  background-color: var(--surface-alt) !important;
  color: var(--theme-accent) !important;
  font-weight: 600 !important;
}

/* ── KALENDER DATEPICKER POPUP BASEWEB ───────────────────────────────────── */
[data-baseweb="calendar"],
[data-baseweb="calendar"] > div,
[data-baseweb="calendar"] div,
[data-baseweb="calendar"] [role="grid"],
[data-baseweb="calendar"] [role="row"] {
  background-color: var(--surface) !important;
  color: var(--txt1) !important;
}
[data-baseweb="calendar"] button {
  background-color: transparent !important;
  color: var(--txt1) !important;
}
[data-baseweb="calendar"] button svg {
  fill: var(--txt1) !important;
  color: var(--txt1) !important;
}
[data-baseweb="calendar"] button:hover {
  background-color: var(--surface-alt) !important;
  color: var(--theme-accent) !important;
}
[data-baseweb="calendar"] [role="columnheader"] {
  background-color: transparent !important;
  color: var(--txt3) !important;
  font-weight: 700 !important;
}
[data-baseweb="calendar"] [role="gridcell"] {
  background-color: transparent !important;
  color: var(--txt1) !important;
}
[data-baseweb="calendar"] [role="gridcell"]::before,
[data-baseweb="calendar"] [role="gridcell"]::after {
  background-color: transparent !important;
  border-color: transparent !important;
}
[data-baseweb="calendar"] [role="gridcell"]:hover {
  background-color: var(--surface-alt) !important;
  color: var(--theme-accent) !important;
  border-radius: 50% !important;
}
[data-baseweb="calendar"] [role="gridcell"][aria-selected="true"],
[data-baseweb="calendar"] [role="gridcell"][aria-selected="true"] > div,
[data-baseweb="calendar"] [role="gridcell"][aria-selected="true"] button {
  background-color: var(--theme-accent) !important;
  color: var(--theme-accent-fg) !important;
  border-radius: 50% !important;
  font-weight: 700 !important;
}
[data-baseweb="calendar"] [role="gridcell"][aria-selected="true"]::before,
[data-baseweb="calendar"] [role="gridcell"][aria-selected="true"]::after {
  background-color: var(--theme-accent) !important;
  border-color: var(--theme-accent) !important;
}

/* Tabs Lihat & Edit */
[data-baseweb="tab-list"] {
  background-color: transparent !important;
  border-bottom: 1px solid var(--border) !important;
}
button[data-baseweb="tab"], button[role="tab"] {
  background-color: transparent !important;
  color: var(--txt2) !important;
}
button[data-baseweb="tab"]:hover, button[role="tab"]:hover,
button[data-baseweb="tab"][aria-selected="true"],
button[role="tab"][aria-selected="true"] {
  color: var(--theme-accent) !important;
}
[data-baseweb="tab-highlight"] {
  background-color: var(--theme-accent) !important;
}

/* ── TOMBOL KONSISTEN, TERPUSAT & VARIAN (PRIMARY / SECONDARY / DANGER) ──── */
.stButton, .stFormSubmitButton {
  display: flex !important;
  justify-content: center !important;
  align-items: center !important;
}

.stButton > button,
.stFormSubmitButton > button,
[data-testid="stDialog"] .stButton > button,
[data-testid="stDialog"] .stFormSubmitButton > button {
  background-color: var(--theme-accent) !important;
  color: var(--theme-accent-fg) !important;
  border: 1px solid var(--theme-accent) !important;
  border-radius: 8px !important;
  font-weight: 600 !important;
  font-size: 13px !important;
  line-height: 1.2 !important;
  padding: 7px 16px !important;
  min-height: 36px !important;
  display: inline-flex !important;
  align-items: center !important;
  justify-content: center !important;
  transition: var(--tr) !important;
  box-shadow: var(--sh) !important;
}

.stButton > button p,
.stButton > button span,
.stButton > button div,
.stButton > button svg,
.stFormSubmitButton > button p,
.stFormSubmitButton > button span,
.stFormSubmitButton > button div,
.stFormSubmitButton > button svg,
[data-testid="stDialog"] .stButton > button p,
[data-testid="stDialog"] .stButton > button span,
[data-testid="stDialog"] .stButton > button div,
[data-testid="stDialog"] .stButton > button svg,
[data-testid="stDialog"] .stFormSubmitButton > button p,
[data-testid="stDialog"] .stFormSubmitButton > button span,
[data-testid="stDialog"] .stFormSubmitButton > button div,
[data-testid="stDialog"] .stFormSubmitButton > button svg {
  color: var(--theme-accent-fg) !important;
  fill: none !important;
  stroke: currentColor !important;
  font-size: 13px !important;
}

.stButton > button:hover,
.stFormSubmitButton > button:hover,
[data-testid="stDialog"] .stButton > button:hover,
[data-testid="stDialog"] .stFormSubmitButton > button:hover {
  background-color: var(--theme-accent-hover) !important;
  border-color: var(--theme-accent-hover) !important;
  transform: translateY(-1px) !important;
}

/* Tombol di dalam Card / Modal / Expander lebih ringkas */
[data-testid="stDialog"] .stButton > button,
[data-testid="stDialog"] .stFormSubmitButton > button,
[data-testid="stExpanderDetails"] .stButton > button,
[data-testid="stExpanderDetails"] .stFormSubmitButton > button {
  padding: 6px 14px !important;
  min-height: 32px !important;
  font-size: 12.5px !important;
  border-radius: 7px !important;
}
[data-testid="stDialog"] .stButton > button p,
[data-testid="stDialog"] .stButton > button span,
[data-testid="stDialog"] .stFormSubmitButton > button p,
[data-testid="stDialog"] .stFormSubmitButton > button span,
[data-testid="stExpanderDetails"] .stButton > button p,
[data-testid="stExpanderDetails"] .stButton > button span,
[data-testid="stExpanderDetails"] .stFormSubmitButton > button p,
[data-testid="stExpanderDetails"] .stFormSubmitButton > button span {
  font-size: 12.5px !important;
}

/* Varian Tombol Sekunder (Batal / Tutup / Edit / Kembali) */
button[data-btn-variant="secondary"],
[data-testid="stDialog"] button[data-btn-variant="secondary"] {
  background-color: var(--surface-alt) !important;
  color: var(--txt1) !important;
  border: 1px solid var(--border-s) !important;
  box-shadow: none !important;
}
button[data-btn-variant="secondary"] p,
button[data-btn-variant="secondary"] span,
button[data-btn-variant="secondary"] div,
button[data-btn-variant="secondary"] svg,
[data-testid="stDialog"] button[data-btn-variant="secondary"] p,
[data-testid="stDialog"] button[data-btn-variant="secondary"] span,
[data-testid="stDialog"] button[data-btn-variant="secondary"] div,
[data-testid="stDialog"] button[data-btn-variant="secondary"] svg {
  color: var(--txt1) !important;
}
button[data-btn-variant="secondary"]:hover,
[data-testid="stDialog"] button[data-btn-variant="secondary"]:hover {
  background-color: var(--border) !important;
  border-color: var(--txt3) !important;
}

/* Tombol unduh (download) ikut variabel tema, bukan base config Streamlit */
[data-testid="stDownloadButton"] button {
  background-color: var(--surface) !important;
  color: var(--txt1) !important;
  border: 1px solid var(--border-s) !important;
  box-shadow: none !important;
}
[data-testid="stDownloadButton"] button p,
[data-testid="stDownloadButton"] button span,
[data-testid="stDownloadButton"] button div,
[data-testid="stDownloadButton"] button svg {
  color: var(--txt1) !important;
}
[data-testid="stDownloadButton"] button:hover {
  background-color: var(--surface-alt) !important;
  border-color: var(--theme-accent) !important;
}
[data-testid="stDownloadButton"] button:disabled {
  background-color: var(--surface-alt) !important;
  color: var(--txt3) !important;
  border: 1px solid var(--border) !important;
}
[data-testid="stDownloadButton"] button:disabled p,
[data-testid="stDownloadButton"] button:disabled span,
[data-testid="stDownloadButton"] button:disabled div {
  color: var(--txt3) !important;
}

/* Tab Lihat/Edit ikut variabel tema, bukan tema bawaan Streamlit */
[data-testid="stTabs"] [role="tablist"] {
  border-bottom: 1px solid var(--border) !important;
}
[data-testid="stTabs"] [data-testid="stTab"] {
  background-color: transparent !important;
  color: var(--txt2) !important;
}
[data-testid="stTabs"] [data-testid="stTab"] p,
[data-testid="stTabs"] [data-testid="stTab"] span,
[data-testid="stTabs"] [data-testid="stTab"] svg {
  color: inherit !important;
}
[data-testid="stTabs"] [data-testid="stTab"]:hover {
  background-color: var(--surface-alt) !important;
  color: var(--theme-accent) !important;
}
[data-testid="stTabs"] [data-testid="stTab"][aria-selected="true"] {
  color: var(--theme-accent) !important;
}
[data-testid="stTabs"] .react-aria-SelectionIndicator {
  background-color: var(--theme-accent) !important;
}
/* Varian Tombol Hapus (Danger lembut, solid merah saat hover) */
button[data-btn-variant="danger"],
[data-testid="stDialog"] button[data-btn-variant="danger"] {
  background-color: var(--danger-bg) !important;
  color: var(--danger) !important;
  border: 1px solid var(--danger-s) !important;
  box-shadow: none !important;
}
button[data-btn-variant="danger"] p,
button[data-btn-variant="danger"] span,
button[data-btn-variant="danger"] div,
button[data-btn-variant="danger"] svg,
[data-testid="stDialog"] button[data-btn-variant="danger"] p,
[data-testid="stDialog"] button[data-btn-variant="danger"] span,
[data-testid="stDialog"] button[data-btn-variant="danger"] div,
[data-testid="stDialog"] button[data-btn-variant="danger"] svg {
  color: var(--danger) !important;
}
button[data-btn-variant="danger"]:hover,
[data-testid="stDialog"] button[data-btn-variant="danger"]:hover {
  background-color: var(--danger) !important;
  border-color: var(--danger) !important;
  color: #FFFFFF !important;
}
button[data-btn-variant="danger"]:hover p,
button[data-btn-variant="danger"]:hover span,
button[data-btn-variant="danger"]:hover div,
button[data-btn-variant="danger"]:hover svg,
[data-testid="stDialog"] button[data-btn-variant="danger"]:hover p,
[data-testid="stDialog"] button[data-btn-variant="danger"]:hover span,
[data-testid="stDialog"] button[data-btn-variant="danger"]:hover div,
[data-testid="stDialog"] button[data-btn-variant="danger"]:hover svg {
  color: #FFFFFF !important;
}

/* Varian Tombol Konfirmasi Hapus (Solid Merah) */
button[data-btn-variant="danger-solid"],
[data-testid="stDialog"] button[data-btn-variant="danger-solid"] {
  background-color: var(--danger) !important;
  color: #FFFFFF !important;
  border: 1px solid var(--danger) !important;
}
button[data-btn-variant="danger-solid"] p,
button[data-btn-variant="danger-solid"] span,
button[data-btn-variant="danger-solid"] div,
button[data-btn-variant="danger-solid"] svg,
[data-testid="stDialog"] button[data-btn-variant="danger-solid"] p,
[data-testid="stDialog"] button[data-btn-variant="danger-solid"] span,
[data-testid="stDialog"] button[data-btn-variant="danger-solid"] div,
[data-testid="stDialog"] button[data-btn-variant="danger-solid"] svg {
  color: #FFFFFF !important;
}
button[data-btn-variant="danger-solid"]:hover,
[data-testid="stDialog"] button[data-btn-variant="danger-solid"]:hover {
  background-color: #B91C1C !important;
  border-color: #B91C1C !important;
}

#jk-native-theme-btn:hover {
  background-color: var(--theme-accent-hover) !important;
  color: var(--nav-accent-fg) !important;
  border-color: var(--theme-accent-hover) !important;
}

/* Tombol Link Dokumen */
[data-testid="stLinkButton"] {
  display: flex !important;
  justify-content: center !important;
}
[data-testid="stLinkButton"] a,
a[data-testid="stBaseLinkButton-secondary"],
a[data-testid="stBaseLinkButton-primary"] {
  background-color: var(--surface) !important;
  color: var(--txt1) !important;
  border: 1px solid var(--border-s) !important;
  border-radius: 7px !important;
  font-weight: 600 !important;
  font-size: 12px !important;
  padding: 5px 11px !important;
  min-height: 30px !important;
  text-decoration: none !important;
  box-shadow: none !important;
  overflow: hidden !important;
  text-overflow: ellipsis !important;
  white-space: nowrap !important;
}
[data-testid="stLinkButton"] a:hover,
a[data-testid="stBaseLinkButton-secondary"]:hover,
a[data-testid="stBaseLinkButton-primary"]:hover {
  border-color: var(--theme-accent) !important;
  color: var(--theme-accent) !important;
  background-color: var(--accent-bg) !important;
}
[data-testid="stLinkButton"] a * {
  color: inherit !important;
}

/* ── FILE UPLOADER (SINGLE CLEAN DASHED DROPZONE) ────────────────────────── */
[data-testid="stFileUploader"] {
  background-color: transparent !important;
  border: none !important;
  padding: 0 !important;
}
[data-testid="stFileUploaderDropzone"] {
  background-color: var(--input-bg) !important;
  color: var(--txt1) !important;
  border: 1.5px dashed var(--input-border) !important;
  border-radius: var(--r) !important;
  padding: 12px 14px !important;
  transition: border-color .16s ease, background-color .16s ease !important;
}
[data-testid="stFileUploaderDropzone"]:hover {
  border-color: var(--theme-accent) !important;
  background-color: var(--surface-alt) !important;
}
[data-testid="stFileUploaderDropzoneInstructions"] { display: none !important; }
[data-testid="stFileUploaderDropzone"] span,
[data-testid="stFileUploaderDropzone"] small,
[data-testid="stFileUploaderDropzone"] div { color: var(--txt2) !important; }
[data-testid="stFileUploaderDropzone"] button {
  background-color: var(--surface-alt) !important;
  color: var(--txt1) !important;
  border: 1px solid var(--border-s) !important;
  border-radius: 7px !important;
  font-size: 12.5px !important;
  font-weight: 600 !important;
  transition: var(--tr) !important;
}
[data-testid="stFileUploaderDropzone"] button:hover {
  border-color: var(--theme-accent) !important;
  color: var(--theme-accent) !important;
}
[data-testid="stFileUploaderFile"],
[data-testid="stFileUploaderFile"] * {
  background-color: var(--surface-alt) !important;
  color: var(--txt1) !important;
}
[data-testid="stFileUploaderFile"] {
  border: 1px solid var(--border) !important;
  border-radius: 8px !important;
  margin-top: 6px !important;
}

/* ── FORM & CARD TAMBAH AGENDA CEPAT ─────────────────────────────────────── */
[data-testid="stForm"] {
  background-color: var(--surface) !important;
  border: 1px solid var(--border) !important;
  border-radius: 14px !important;
  padding: 22px 24px !important;
  box-shadow: var(--sh) !important;
}


/* Input Agenda modern: panel detail/lampiran dan footer aksi */
div[data-testid="stElementContainer"]:has(.jk-input-form) { display: none !important; }
div[data-testid="stForm"]:has(.jk-input-form) {
  padding: 28px !important;
  border-radius: 18px !important;
  border-top: 3px solid var(--theme-accent) !important;
  box-shadow: var(--sh-card) !important;
}
div[data-testid="stForm"]:has(.jk-input-form) [data-testid="stVerticalBlock"] { gap: .9rem !important; }
.jk-input-section { display: flex; align-items: center; gap: 11px; margin-bottom: 4px; }
.jk-input-section-num {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 30px;
  height: 30px;
  flex-shrink: 0;
  color: var(--theme-accent);
  background-color: var(--accent-bg);
  border: 1px solid var(--accent-s);
  border-radius: 9px;
  font-size: 12px;
  font-weight: 800;
}
.jk-input-section-title { color: var(--txt1); font-size: 15px; font-weight: 750; line-height: 1.25; }
.jk-input-section-desc { color: var(--txt3); font-size: 12px; line-height: 1.45; margin-top: 2px; }
div[data-testid="stForm"]:has(.jk-input-form) [data-testid="stHorizontalBlock"]:has(.jk-input-detail) {
  align-items: stretch !important;
}
div[data-testid="stForm"]:has(.jk-input-form) [data-testid="stColumn"]:has(.jk-input-detail),
div[data-testid="stForm"]:has(.jk-input-form) [data-testid="stColumn"]:has(.jk-input-upload) {
  height: 100%;
  min-height: 302px;
  box-sizing: border-box;
  padding: 20px;
  background-color: var(--surface-alt);
  border: 1px solid var(--border);
  border-radius: 15px;
}
div[data-testid="stForm"]:has(.jk-input-form) [data-testid="stColumn"]:has(.jk-input-detail) > div,
div[data-testid="stForm"]:has(.jk-input-form) [data-testid="stColumn"]:has(.jk-input-upload) > div {
  height: 100%;
}
div[data-testid="stForm"]:has(.jk-input-form) [data-testid="stColumn"]:has(.jk-input-upload) [data-testid="stVerticalBlock"] {
  height: 100%;
}
div[data-testid="stForm"]:has(.jk-input-form) [data-testid="stColumn"]:has(.jk-input-upload) [data-testid="stFileUploader"] {
  flex: 1 1 auto;
  display: flex;
  flex-direction: column;
}
div[data-testid="stForm"]:has(.jk-input-form) [data-testid="stColumn"]:has(.jk-input-upload) [data-testid="stFileUploaderDropzone"] {
  flex: 1 1 auto;
  min-height: 168px !important;
}
div[data-testid="stForm"]:has(.jk-input-form) label p {
  font-size: 12px !important;
  font-weight: 700 !important;
  letter-spacing: .02em;
  text-transform: uppercase;
}
div[data-testid="stForm"]:has(.jk-input-form) [data-testid="stTextInputRootElement"],
div[data-testid="stForm"]:has(.jk-input-form) [data-testid="stDateInputField"],
div[data-testid="stForm"]:has(.jk-input-form) [data-testid="stDateInput"] [data-baseweb="input"] {
  min-height: 47px !important;
  border-radius: 12px !important;
}
div[data-testid="stForm"]:has(.jk-input-form) [data-testid="stTextAreaRootElement"] {
  border-radius: 13px !important;
}
div[data-testid="stForm"]:has(.jk-input-form) [data-testid="stFileUploaderDropzone"] {
  display: flex !important;
  align-items: center !important;
  justify-content: center !important;
  min-height: 132px !important;
  padding: 20px !important;
  background-color: var(--surface) !important;
  border: 1.5px dashed var(--accent-s) !important;
  border-radius: 14px !important;
}
div[data-testid="stForm"]:has(.jk-input-form) [data-testid="stFileUploaderDropzone"]:hover {
  background-color: var(--accent-bg) !important;
  border-color: var(--theme-accent) !important;
}
div[data-testid="stForm"]:has(.jk-input-form) [data-testid="stFileUploaderDropzone"] button {
  padding: 10px 18px !important;
  color: var(--theme-accent-fg) !important;
  background-color: var(--theme-accent) !important;
  border-color: var(--theme-accent) !important;
  border-radius: 10px !important;
  font-weight: 700 !important;
}
div[data-testid="stForm"]:has(.jk-input-form) [data-testid="stFileUploaderDropzone"] button p,
div[data-testid="stForm"]:has(.jk-input-form) [data-testid="stFileUploaderDropzone"] button span,
div[data-testid="stForm"]:has(.jk-input-form) [data-testid="stFileUploaderDropzone"] button svg {
  color: var(--theme-accent-fg) !important;
}
div[data-testid="stForm"]:has(.jk-input-form) [data-testid="stFileUploaderDropzone"] button:hover {
  color: var(--theme-accent-fg) !important;
  background-color: var(--theme-accent-hover) !important;
}
.jk-input-helper { color: var(--txt3); font-size: 12px; line-height: 1.55; margin-top: 2px; }
.jk-input-footer-hint { color: var(--txt3); font-size: 12.5px; line-height: 1.6; padding-top: 11px; }
div[data-testid="stForm"]:has(.jk-input-form) .stFormSubmitButton > button {
  min-height: 47px !important;
  border-radius: 12px !important;
  font-size: 14px !important;
  font-weight: 750 !important;
}
@media (max-width: 900px) {
  div[data-testid="stForm"]:has(.jk-input-form) { padding: 20px !important; }
}

/* ── CARD CONTAINER NATIVE (MODAL KALENDER & RECORD) ─────────────────────── */
[data-testid="stDialog"] [data-testid="stVerticalBlockBorderWrapper"] {
  background-color: var(--surface-alt) !important;
  border: 1px solid var(--border) !important;
  border-left: 3px solid var(--theme-accent) !important;
  border-radius: 11px !important;
  padding: 15px 18px !important;
  margin-bottom: 12px !important;
  box-shadow: var(--sh-card) !important;
  transition: var(--tr) !important;
}
[data-testid="stDialog"] [data-testid="stVerticalBlockBorderWrapper"]:hover {
  border-color: var(--theme-accent) !important;
}
[data-testid="stDialog"] [data-testid="stVerticalBlockBorderWrapper"]:has(.jk-card-danger-flag) {
  background-color: var(--danger-bg) !important;
  border-color: var(--danger) !important;
  border-left: 3.5px solid var(--danger) !important;
}

/* Dialog / Modal Kalender dengan transisi halus */
@keyframes jkBackdropIn {
  from { opacity: 0; }
  to { opacity: 1; }
}
@keyframes jkDialogSlideIn {
  0% {
    opacity: 0;
    transform: translateY(12px) scale(0.975);
  }
  100% {
    opacity: 1;
    transform: translateY(0) scale(1);
  }
}
[data-testid="stDialog"] {
  animation: jkBackdropIn 0.22s cubic-bezier(0.16, 1, 0.3, 1) forwards !important;
}
[data-testid="stDialog"] section[role="dialog"],
[data-testid="stDialog"] div[role="dialog"] {
  background-color: var(--surface) !important;
  color: var(--txt1) !important;
  border: 1px solid var(--border) !important;
  border-radius: 14px !important;
  box-shadow: 0 20px 50px rgba(0, 0, 0, 0.32) !important;
  animation: jkDialogSlideIn 0.26s cubic-bezier(0.16, 1, 0.3, 1) forwards !important;
  will-change: transform, opacity;
}
[data-testid="stDialog"] header,
[data-testid="stDialog"] [data-testid="stDialogHeader"] {
  background-color: var(--surface) !important;
  color: var(--txt1) !important;
  border-bottom: 1px solid var(--border) !important;
}
[data-testid="stDialog"] button[aria-label="Close"] {
  color: var(--txt2) !important;
  background-color: transparent !important;
  transition: var(--tr) !important;
}
[data-testid="stDialog"] button[aria-label="Close"]:hover {
  background-color: var(--surface-alt) !important;
  color: var(--txt1) !important;
}
[data-testid="stDialog"] [data-testid="stMarkdownContainer"] p,
[data-testid="stDialog"] [data-testid="stWidgetLabel"] p,
[data-testid="stDialog"] h1,
[data-testid="stDialog"] h2,
[data-testid="stDialog"] h3,
[data-testid="stDialog"] h4 {
  color: var(--txt1) !important;
}

/* Expander di Semua Record */
[data-testid="stExpander"] {
  background-color: var(--surface) !important;
  border: 1px solid var(--border) !important;
  border-left: 3px solid var(--theme-accent) !important;
  border-radius: 11px !important;
  overflow: hidden !important;
  box-shadow: var(--sh) !important;
  margin-bottom: 10px !important;
  transition: var(--tr) !important;
}
[data-testid="stExpander"]:hover {
  border-color: var(--theme-accent) !important;
  box-shadow: var(--sh-card) !important;
}
[data-testid="stExpander"]:has(.jk-card-danger-flag) {
  border-color: var(--danger) !important;
  border-left: 3.5px solid var(--danger) !important;
}
[data-testid="stExpander"] summary,
[data-testid="stExpander"] summary * {
  background-color: var(--surface) !important;
  color: var(--txt1) !important;
  font-weight: 600 !important;
}
[data-testid="stExpander"] summary:hover,
[data-testid="stExpander"] summary:hover * {
  background-color: var(--surface-alt) !important;
  color: var(--theme-accent) !important;
}
[data-testid="stExpanderDetails"] {
  background-color: var(--surface) !important;
  color: var(--txt1) !important;
  border-top: 1px solid var(--border) !important;
  padding-top: 14px !important;
}
div[data-testid="stHorizontalBlock"]:has(.jk-record-toolbar) {
  background: var(--surface) !important;
  border: 1px solid var(--border) !important;
  border-top: 3px solid var(--theme-accent) !important;
  border-radius: 16px !important;
  box-shadow: var(--sh-card) !important;
  padding: 16px 18px 4px !important;
  margin-bottom: 14px !important;
}
.jk-record-count {
  display: inline-flex; align-items: center; gap: 7px;
  background: var(--accent-bg); color: var(--theme-accent);
  border: 1px solid var(--accent-s); border-radius: 999px;
  padding: 5px 12px; font-size: 12px; font-weight: 700; margin-bottom: 14px;
}

.stDownloadButton {
  display: flex !important;
  justify-content: center !important;
}
[data-testid="stDialog"]:has(.jk-dialog-downloads) .stDownloadButton {
  justify-content: flex-start !important;
}
.stDownloadButton > button {
  background-color: var(--surface-alt) !important;
  color: var(--txt1) !important;
  border: 1px solid var(--border-s) !important;
  border-radius: 7px !important;
  font-size: 12px !important;
  padding: 5px 11px !important;
  min-height: 30px !important;
  box-shadow: none !important;
}
.stDownloadButton > button:hover {
  border-color: var(--theme-accent) !important;
  color: var(--theme-accent) !important;
}
.stDownloadButton > button * {
  color: inherit !important;
}


h1, h2, h3, h4 {
  color: var(--txt1) !important;
  font-family: 'Plus Jakarta Sans', system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif !important;
}
h1 { font-size: 24px !important; font-weight: 700 !important; }
h2 { font-size: 18px !important; font-weight: 600 !important; }

.js-svg-ico {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  vertical-align: middle;
  flex-shrink: 0;
}

/* Audit 2026-12-29: alert, checkbox, caption, fokus, dan konsistensi kontrol */
.stAlert {
  background-color: var(--surface) !important;
  color: var(--txt1) !important;
  border: 1px solid var(--border) !important;
  border-left: 4px solid var(--theme-accent) !important;
  border-radius: 10px !important;
}
.stAlert:has([data-testid="stAlertContentSuccess"]) { border-left-color: var(--success) !important; background-color: var(--success-bg) !important; }
.stAlert:has([data-testid="stAlertContentWarning"]) { border-left-color: var(--warn) !important; background-color: var(--warn-bg) !important; }
.stAlert:has([data-testid="stAlertContentError"]) { border-left-color: var(--danger) !important; background-color: var(--danger-bg) !important; }
.stAlert p, .stAlert span, .stAlert div { color: var(--txt1) !important; }
.stAlert [data-testid="stAlertContainer"],
.stAlert [data-testid^="stAlertContent"] { background-color: transparent !important; }
[data-testid="stSidebar"] [data-testid="stCaptionContainer"],
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] * { color: var(--txt2) !important; }
[data-testid="stCheckbox"] label:has(input:checked) > div:first-child {
  background-color: var(--theme-accent) !important;
  border-color: var(--theme-accent) !important;
}
[data-testid="stFileUploaderFile"], [data-testid="stFileUploaderFile"] > div {
  background-color: var(--surface-alt) !important;
  color: var(--txt1) !important;
  border-color: var(--border) !important;
}
[data-testid="stFileUploaderFile"] * { color: var(--txt1) !important; }
[data-testid="stDialog"]:has(.jk-dialog-downloads) .stDownloadButton > button p {
  white-space: normal !important;
  overflow-wrap: anywhere !important;
}
[data-testid="stCheckbox"] label, [data-testid="stCheckbox"] label p { color: var(--txt1) !important; }
[data-testid="stCheckbox"] [data-baseweb="checkbox"] > div:first-child {
  background-color: var(--input-bg) !important;
  border-color: var(--input-border) !important;
}
[data-testid="stCheckbox"] input:checked + div,
[data-testid="stCheckbox"] [aria-checked="true"] > div:first-child {
  background-color: var(--theme-accent) !important;
  border-color: var(--theme-accent) !important;
}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p { color: var(--txt3) !important; }
.stDownloadButton > button { min-height: 42px !important; }
[data-testid="stSidebar"] .stDownloadButton > button { min-height: 40px !important; }
[data-testid="stDialog"]:has(.jk-dialog-downloads) .stDownloadButton > button { min-height: 38px !important; }
[data-testid="stDialog"] [data-testid="stForm"],
[data-testid="stExpanderDetails"] [data-testid="stForm"] {
  border: none !important;
  box-shadow: none !important;
  padding: 0 !important;
  background: transparent !important;
}
button:focus-visible, [role="tab"]:focus-visible, [role="button"]:focus-visible,
[data-testid="stExpander"] summary:focus-visible {
  outline: 3px solid var(--focus-ring) !important;
  outline-offset: 2px !important;
}
html[data-theme="light"] .stButton > button:not([data-btn-variant]),
html[data-theme="light"] .stFormSubmitButton > button:not([data-btn-variant]) {
  background-color: #2563EB !important;
  border-color: #2563EB !important;
}

/* Semua Record: toolbar, kartu, meta, catatan, dan lampiran rapi */
div[data-testid="stHorizontalBlock"]:has(.jk-record-toolbar) {
  align-items: end !important;
  gap: 1rem !important;
  padding: 18px 20px 8px !important;
}
div[data-testid="stHorizontalBlock"]:has(.jk-record-toolbar) [data-testid="stTextInputRootElement"],
div[data-testid="stHorizontalBlock"]:has(.jk-record-toolbar) [data-baseweb="select"] > div {
  min-height: 44px !important;
}
[data-testid="stExpander"] summary { padding: 15px 18px !important; }
[data-testid="stExpander"] summary p {
  font-size: 14.5px !important;
  line-height: 1.45 !important;
  overflow-wrap: anywhere !important;
}
[data-testid="stExpanderDetails"] { padding: 6px 20px 20px !important; }
.jk-record-meta {
  display: flex; flex-wrap: wrap; gap: 8px; margin: 4px 0 16px;
}
.jk-record-meta span {
  display: inline-flex; align-items: center; gap: 6px;
  background: var(--surface-alt); color: var(--txt2);
  border: 1px solid var(--border); border-radius: 999px;
  padding: 6px 11px; font-size: 12px; font-weight: 600; line-height: 1.35;
}
.jk-record-section-label {
  font-size: 11px; color: var(--txt3); font-weight: 700;
  text-transform: uppercase; letter-spacing: .07em; margin: 0 0 8px;
}
.jk-record-note {
  background: var(--surface-alt); border: 1px solid var(--border);
  border-radius: 12px; padding: 16px 18px; color: var(--txt2);
  font-size: 14px; line-height: 1.75; white-space: pre-wrap;
  overflow-wrap: anywhere; word-break: break-word;
  max-height: 280px; overflow-y: auto;
}
.jk-record-note-empty {
  background: var(--surface-alt); border: 1px dashed var(--border-s);
  border-radius: 12px; padding: 18px; color: var(--txt3);
  font-size: 13px; text-align: center;
}
.jk-record-files { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 2px; }
.jk-record-file {
  display: inline-flex; align-items: center; gap: 7px; max-width: 100%;
  background: var(--surface); color: var(--txt1);
  border: 1px solid var(--border-s); border-radius: 9px;
  padding: 8px 12px; font-size: 13px; font-weight: 600; line-height: 1.35;
}
.jk-record-file span:last-child {
  min-width: 0; flex: 1 1 auto;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.jk-record-file-missing { color: var(--danger); border-color: var(--danger-s); background: var(--danger-bg); }

.stButton > button:disabled, .stFormSubmitButton > button:disabled {
  opacity: .45 !important; cursor: not-allowed !important;
  filter: grayscale(.35) !important; box-shadow: none !important;
}
.jk-record-note:focus-visible { outline: 3px solid var(--focus-ring); outline-offset: 2px; }

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
}

</style>
""".replace("/*FONT_CSS*/", FONT_CSS), unsafe_allow_html=True)


# ── JS Controller (Singleton pada window.parent: Theme, Icons, Smooth Popup) ──
crud_notif = st.session_state.pop("crud_notif", None)
notif_json = (json.dumps(crud_notif, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026") if crud_notif else "null")

st.iframe(f"""
<!DOCTYPE html><html><head><meta charset="utf-8"></head><body>
<script>
(function() {{
  var topWin;
  try {{ topWin = window.parent; }} catch(e) {{ topWin = window; }}
  var doc = topWin.document;

  try {{
    if (window.frameElement) {{
      window.frameElement.style.setProperty('display', 'none', 'important');
      var elWrap = window.frameElement.closest('[data-testid="stElementContainer"]');
      if (elWrap) elWrap.style.setProperty('display', 'none', 'important');
    }}
  }} catch(e) {{}}

  var ICONS = {{
    moon: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>',
    sun: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="5"/><line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/><line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/></svg>',
    plus: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>',
    calendar: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="18" rx="2" ry="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg>',
    folder: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/></svg>',
    clipboard: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><rect x="8" y="2" width="8" height="4" rx="1" ry="1"/></svg>',
    clock: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>',
    paperclip: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21.44 11.05l-9.19 9.19a6 6 0 0 1-8.49-8.49l9.19-9.19a4 4 0 0 1 5.66 5.66l-9.2 9.19a2 2 0 0 1-2.83-2.83l8.49-8.48"/></svg>',
    save: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2z"/><polyline points="17 21 17 13 7 13 7 21"/><polyline points="7 3 7 8 15 8"/></svg>',
    edit: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/></svg>',
    trash: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>',
    trashLg: '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>',
    eye: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>',
    download: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>',
    info: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/></svg>',
    check: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>',
    checkLg: '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>',
    close: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>',
    closeMd: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>',
    building: '<svg width="38" height="38" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="2" width="16" height="20" rx="2" ry="2"/><path d="M9 22v-4h6v4"/><line x1="8" y1="6" x2="8" y2="6.01"/><line x1="16" y1="6" x2="16" y2="6.01"/><line x1="12" y1="6" x2="12" y2="6.01"/><line x1="12" y1="10" x2="12" y2="10.01"/><line x1="12" y1="14" x2="12" y2="14.01"/><line x1="16" y1="10" x2="16" y2="10.01"/><line x1="16" y1="14" x2="16" y2="14.01"/><line x1="8" y1="10" x2="8" y2="10.01"/><line x1="8" y1="14" x2="8" y2="14.01"/></svg>'
  }};

  // Author: Naufal Daffa Erlangga | Copyright (c) 2026 Naufal Daffa Erlangga
  [['author', 'Naufal Daffa Erlangga'], ['copyright', 'Copyright (c) 2026 Naufal Daffa Erlangga']].forEach(function(pair) {{
    if (!doc.querySelector('meta[name="' + pair[0] + '"]')) {{
      var meta = doc.createElement('meta');
      meta.setAttribute('name', pair[0]);
      meta.setAttribute('content', pair[1]);
      doc.head.appendChild(meta);
    }}
  }});
  if (!doc.getElementById('jk-author-comment')) {{
    var komen = doc.createComment(' Jurnal Agenda | Author: Naufal Daffa Erlangga | Copyright (c) 2026 Naufal Daffa Erlangga ');
    var penanda = doc.createElement('meta');
    penanda.id = 'jk-author-comment';
    penanda.setAttribute('name', 'jk-author');
    penanda.setAttribute('content', 'Naufal Daffa Erlangga');
    doc.head.appendChild(komen);
    doc.head.appendChild(penanda);
  }}

  function getActiveTheme() {{
    var saved = topWin.localStorage.getItem('jk-theme');
    return (saved === 'dark' || saved === 'light') ? saved : 'light';
  }}

  function enforceThemeAttributes(t) {{
    doc.documentElement.setAttribute('data-theme', t);
    doc.documentElement.style.setProperty('color-scheme', t, 'important');
    if (doc.body) doc.body.setAttribute('data-theme', t);
    doc.querySelectorAll('.stApp, [data-testid="stAppViewContainer"], [data-testid="stDialog"], [data-theme]').forEach(function(el) {{
      if (el.getAttribute('data-theme') !== t) {{
        el.setAttribute('data-theme', t);
      }}
    }});
  }}

  function syncThemeStyles() {{
    doc.querySelectorAll('[data-testid="stElementContainer"]').forEach(function(el) {{
      var frame = el.querySelector('iframe');
      if (el.style.display === 'none' && (!frame || getComputedStyle(frame).display !== 'none')) {{        el.style.removeProperty('display');
      }}
    }});
    var t = getActiveTheme();
    enforceThemeAttributes(t);

    var isDark = (t === 'dark');
    var accent = isDark ? '#D5B56E' : '#3B82F6';
    var navAccent = isDark ? '#D5B56E' : '#3B82F6';
    var navAccentFg = isDark ? '#071120' : '#FFFFFF';
    var accentFg = isDark ? '#071120' : '#FFFFFF';
    var bg = isDark ? '#071120' : '#F3F6FA';
    var surface = isDark ? '#0E203B' : '#FFFFFF';
    var surfaceAlt = isDark ? '#152D52' : '#F1F5F9';
    var inputBg = isDark ? '#0A172B' : '#FFFFFF';
    var border = isDark ? '#1F3B66' : '#DCE4EE';
    var txt1 = isDark ? '#F1F5F9' : '#0B192C';
    var txt3 = isDark ? '#8FA3C4' : '#52657D';

    doc.documentElement.style.setProperty('--primary-color', accent, 'important');
    doc.documentElement.style.setProperty('--background-color', bg, 'important');
    doc.documentElement.style.setProperty('--secondary-background-color', surface, 'important');
    doc.documentElement.style.setProperty('--text-color', txt1, 'important');

    // 1. Radio Bullet & Teks Sidebar
    doc.querySelectorAll('label[data-baseweb="radio"]').forEach(function(lbl) {{
      var inp = lbl.querySelector('input[type="radio"]');
      var checked = !!(inp && inp.checked);
      var circle = lbl.firstElementChild;
      if (circle && circle.tagName === 'DIV') {{
        circle.style.setProperty('background-color', checked ? navAccent : 'transparent', 'important');
        circle.style.setProperty('border-color', navAccent, 'important');
        var dot = circle.querySelector('div');
        if (dot) {{
          dot.style.setProperty('background-color', checked ? navAccentFg : 'transparent', 'important');
        }}
      }}
      lbl.querySelectorAll('p, span').forEach(function(el) {{
        el.style.setProperty('color', checked ? navAccent : txt1, 'important');
      }});
    }});

    doc.querySelectorAll('label[data-testid="stRadioOption"]').forEach(function(lbl) {{
      var checked = lbl.getAttribute('data-selected') === 'true';
      lbl.querySelectorAll('p, span').forEach(function(el) {{
        el.style.setProperty('color', checked ? navAccent : txt1, 'important');
      }});
    }});

    // 2. Kontainer & Elemen Input, TextArea, DateInput
    doc.querySelectorAll(
      '[data-testid="stTextInputRootElement"], [data-testid="stTextAreaRootElement"], ' +
      '[data-testid="stTextInput"] [data-baseweb="input"], [data-testid="stTextInput"] [data-baseweb="base-input"], ' +
      '[data-testid="stTextArea"] [data-baseweb="textarea"], [data-testid="stTextArea"] [data-baseweb="base-input"], ' +
      '[data-testid="stDateInput"] [data-baseweb="input"], [data-testid="stDateInput"] [data-baseweb="base-input"]'
    ).forEach(function(box) {{
      box.style.setProperty('background-color', inputBg, 'important');
      box.style.setProperty('color', txt1, 'important');
      box.querySelectorAll('div').forEach(function(sub) {{
        if (sub.getAttribute('data-testid') === 'InputInstructions' || sub.closest('[data-testid="InputInstructions"]')) {{
          sub.style.setProperty('background-color', 'transparent', 'important');
        }} else {{
          sub.style.setProperty('background-color', inputBg, 'important');
        }}
        sub.style.setProperty('border', 'none', 'important');
        sub.style.setProperty('box-shadow', 'none', 'important');
      }});
    }});

    doc.querySelectorAll('[data-testid="stTextInput"] input, [data-testid="stTextArea"] textarea, [data-testid="stDateInput"] input').forEach(function(inp) {{
      inp.style.setProperty('background-color', inputBg, 'important');
      inp.style.setProperty('color', txt1, 'important');
      inp.style.setProperty('-webkit-text-fill-color', txt1, 'important');
      inp.style.setProperty('-webkit-box-shadow', '0 0 0 1000px ' + inputBg + ' inset', 'important');
      inp.style.setProperty('box-shadow', '0 0 0 1000px ' + inputBg + ' inset', 'important');
      inp.style.setProperty('caret-color', accent, 'important');
    }});

    doc.querySelectorAll('[data-testid="stSelectbox"] .react-aria-ComboBox > div[role="group"]').forEach(function(box) {{
      box.style.setProperty('background-color', inputBg, 'important');
      box.style.setProperty('color', txt1, 'important');
      var inp = box.querySelector('input[role="combobox"]');
      if (inp) {{
        inp.style.setProperty('color', txt1, 'important');
        inp.style.setProperty('-webkit-text-fill-color', txt1, 'important');
      }}
    }});

    // 3. Kalender Datepicker & Semua Popover BaseWeb
    doc.querySelectorAll('[data-baseweb="popover"]').forEach(function(pop) {{
      pop.style.setProperty('background-color', surface, 'important');
      pop.style.setProperty('border-color', border, 'important');
      pop.style.setProperty('color', txt1, 'important');
      pop.querySelectorAll('div').forEach(function(d) {{
        if (d.getAttribute('aria-selected') !== 'true') {{
          d.style.setProperty('background-color', surface, 'important');
          d.style.setProperty('color', txt1, 'important');
        }}
      }});
    }});

    doc.querySelectorAll('[data-baseweb="calendar"]').forEach(function(cal) {{
      cal.style.setProperty('background-color', surface, 'important');
      cal.style.setProperty('color', txt1, 'important');
      cal.querySelectorAll('button').forEach(function(btn) {{
        if (btn.getAttribute('aria-selected') !== 'true') {{
          btn.style.setProperty('background-color', 'transparent', 'important');
          btn.style.setProperty('color', txt1, 'important');
        }}
        var svg = btn.querySelector('svg');
        if (svg) svg.style.setProperty('fill', txt1, 'important');
      }});
      cal.querySelectorAll('[role="columnheader"]').forEach(function(ch) {{
        ch.style.setProperty('color', txt3, 'important');
        ch.style.setProperty('background-color', 'transparent', 'important');
      }});
      cal.querySelectorAll('[role="gridcell"]').forEach(function(cell) {{
        var sel = cell.getAttribute('aria-selected') === 'true';
        cell.style.setProperty('background-color', sel ? accent : 'transparent', 'important');
        cell.style.setProperty('color', sel ? accentFg : txt1, 'important');
        cell.style.setProperty('border-radius', '50%', 'important');
        cell.querySelectorAll('div, button').forEach(function(inner) {{
          inner.style.setProperty('background-color', sel ? accent : 'transparent', 'important');
          inner.style.setProperty('color', sel ? accentFg : txt1, 'important');
          inner.style.setProperty('border-radius', '50%', 'important');
        }});
      }});
    }});

    // 4. Option Selectbox
    doc.querySelectorAll('[role="listbox"] [role="option"]').forEach(function(opt) {{
      var sel = opt.getAttribute('aria-selected') === 'true';
      opt.style.setProperty('background-color', sel ? surfaceAlt : surface, 'important');
      opt.style.setProperty('color', sel ? accent : txt1, 'important');
    }});

    // 5. Sinkronkan warna stDialog / Modal
    doc.querySelectorAll('[data-testid="stDialog"] section[role="dialog"], [data-testid="stDialog"] div[role="dialog"]').forEach(function(dlg) {{
      dlg.style.setProperty('background-color', surface, 'important');
      dlg.style.setProperty('color', txt1, 'important');
      dlg.style.setProperty('border-color', border, 'important');
    }});
  }}

  function ensureThemeButton() {{
    var btn = doc.getElementById('jk-native-theme-btn');
    if (!btn) {{
      btn = doc.createElement('button');
      btn.id = 'jk-native-theme-btn';
      btn.type = 'button';
      btn.title = 'Ganti tema (Alt+T)';
      btn.innerHTML = '<span id="jk-theme-ico" style="display:flex;align-items:center;"></span><span id="jk-theme-lbl"></span>';
      doc.body.appendChild(btn);
      btn.addEventListener('click', function() {{
        var cur = getActiveTheme();
        applyTheme(cur === 'dark' ? 'light' : 'dark');
      }});
    }}
    btn.inert = false;
    btn.removeAttribute('inert');
    if (!topWin.__jkBtnInertObs) {{
      topWin.__jkBtnInertObs = new topWin.MutationObserver(function() {{
        var b = doc.getElementById('jk-native-theme-btn');
        if (b && (b.inert || b.hasAttribute('inert'))) {{
          b.inert = false;
          b.removeAttribute('inert');
        }}
      }});
      topWin.__jkBtnInertObs.observe(btn, {{ attributes: true, attributeFilter: ['inert'] }});
    }}
    applyTheme(getActiveTheme());
  }}

  function applyTheme(t) {{
    topWin.localStorage.setItem('jk-theme', t);
    enforceThemeAttributes(t);

    var btn = doc.getElementById('jk-native-theme-btn');
    if (btn) {{ btn.inert = false; btn.removeAttribute('inert'); }}
    var ico = doc.getElementById('jk-theme-ico');
    var lbl = doc.getElementById('jk-theme-lbl');
    if (!btn || !ico || !lbl) return;

    ico.innerHTML = t === 'dark' ? ICONS.sun : ICONS.moon;
    lbl.textContent = t === 'dark' ? 'Terang' : 'Gelap';
    Object.assign(btn.style, {{
      position: 'fixed', top: '14px', right: '24px', zIndex: '2000000',
      display: 'inline-flex', alignItems: 'center', whiteSpace: 'nowrap',
      gap: '7px', padding: '7px 15px', borderRadius: '20px',
      fontSize: '12px', fontWeight: '600', fontFamily: "'Plus Jakarta Sans', system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif",
      cursor: 'pointer', transition: 'all 0.2s ease', userSelect: 'none',
      backgroundColor: t === 'dark' ? '#D5B56E' : '#3B82F6',
      color: t === 'dark' ? '#071120' : '#FFFFFF',
      border: t === 'dark' ? '1px solid #D5B56E' : '1px solid #3B82F6',
      boxShadow: '0 2px 10px rgba(0,0,0,0.16)'
    }});
    syncThemeStyles();
  }}

  function showCenterPopup(notif) {{
    if (!notif || !notif.msg) return;
    var existing = doc.getElementById('jk-center-popup-overlay');
    if (existing) existing.remove();

    var isDel = notif.type === 'delete';
    var isUpd = notif.type === 'update';
    var isDark = (getActiveTheme() === 'dark');
    var themeAccent = isDark ? '#D5B56E' : '#2563EB';
    var themeAccentFg = isDark ? '#071120' : '#FFFFFF';
    var accentColor = isDel ? '#B91C1C' : (isUpd ? themeAccent : '#059669');
    var iconFg = (isUpd && isDark) ? '#071120' : '#FFFFFF';
    var iconSvg = isDel ? ICONS.trashLg : ICONS.checkLg;

    var overlay = doc.createElement('div');
    overlay.id = 'jk-center-popup-overlay';
    Object.assign(overlay.style, {{
      position: 'fixed', inset: '0', zIndex: '9999999',
      backgroundColor: 'rgba(7, 17, 32, 0.48)',
      backdropFilter: 'blur(0px)',
      WebkitBackdropFilter: 'blur(0px)',
      opacity: '0',
      transition: 'opacity 0.28s cubic-bezier(0.16, 1, 0.3, 1), backdrop-filter 0.28s ease, -webkit-backdrop-filter 0.28s ease',
      display: 'flex', alignItems: 'center', justifyContent: 'center',
      padding: '16px',
      fontFamily: "'Plus Jakarta Sans', system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif"
    }});

    var card = doc.createElement('div');
    card.id = 'jk-center-popup-card';
    Object.assign(card.style, {{
      position: 'relative',
      overflowY: 'auto', maxHeight: 'calc(100vh - 32px)',
      width: '100%', maxWidth: '370px',
      backgroundColor: isDark ? '#0E203B' : '#FFFFFF',
      border: '1px solid ' + (isDark ? '#1F3B66' : '#DCE4EE'),
      borderTop: '4px solid ' + accentColor,
      borderRadius: '16px',
      padding: '26px 24px 24px',
      textAlign: 'center',
      opacity: '0',
      transform: 'translateY(16px) scale(0.94)',
      transition: 'opacity 0.32s cubic-bezier(0.16, 1, 0.3, 1), transform 0.36s cubic-bezier(0.16, 1, 0.3, 1)',
      willChange: 'transform, opacity',
      boxShadow: '0 24px 54px rgba(0, 0, 0, 0.34)'
    }});

    card.innerHTML =
      '<button id="jk-popup-close-x" type="button" aria-label="Tutup" style="' +
        'position:absolute;top:12px;right:12px;width:28px;height:28px;border-radius:8px;' +
        'border:1px solid ' + (isDark ? '#1F3B66' : '#DCE4EE') + ';' +
        'background:' + (isDark ? '#152D52' : '#F1F5F9') + ';' +
        'color:' + (isDark ? '#CBD5E1' : '#334155') + ';' +
        'transition:transform 0.16s ease, background-color 0.16s ease;' +
        'display:inline-flex;align-items:center;justify-content:center;cursor:pointer;">' +
        ICONS.closeMd +
      '</button>' +
      '<div id="jk-popup-icon-badge" style="width:52px;height:52px;border-radius:14px;background:' + accentColor + ';color:' + iconFg + ';' +
        'display:inline-flex;align-items:center;justify-content:center;margin:0 auto 14px;' +
        'opacity:0;transform:scale(0.65);transition:opacity 0.32s ease 0.07s, transform 0.44s cubic-bezier(0.34, 1.56, 0.64, 1) 0.07s;' +
        'box-shadow:0 8px 20px rgba(0,0,0,0.18);">' + iconSvg + '</div>' +
      '<div id="jk-popup-title" style="font-size:17px;font-weight:700;color:' + (isDark ? '#F1F5F9' : '#0B192C') + ';margin-bottom:6px;"></div>' +
      '<div id="jk-popup-msg" style="font-size:13px;line-height:1.55;color:' + (isDark ? '#CBD5E1' : '#334155') + ';margin-bottom:18px;"></div>' +
      '<button id="jk-popup-ok-btn" type="button" style="' +
        'display:inline-flex;align-items:center;justify-content:center;gap:6px;' +
        'padding:8px 24px;border-radius:9px;border:none;cursor:pointer;' +
        'font-size:13px;font-weight:700;' +
        'transition:transform 0.16s ease, filter 0.16s ease, box-shadow 0.16s ease;' +
        'background:' + themeAccent + ';color:' + themeAccentFg + ';' +
        'box-shadow:0 2px 8px rgba(0,0,0,0.16);">' +
        ICONS.check + '<span>Tutup</span>' +
      '</button>' +
      '<div id="jk-popup-progress" style="' +
        'position:absolute;left:0;bottom:0;height:3px;width:100%;' +
        'background:' + accentColor + ';opacity:0.85;' +
        'transform-origin:left center;transform:scaleX(1);' +
        'transition:transform 6s linear;"></div>';

    card.setAttribute('role', 'alertdialog');
    card.setAttribute('aria-modal', 'true');
    card.setAttribute('aria-labelledby', 'jk-popup-title');
    card.setAttribute('aria-describedby', 'jk-popup-msg');
    overlay.appendChild(card);
    doc.body.appendChild(overlay);
    doc.getElementById('jk-popup-title').textContent = notif.title || '';
    doc.getElementById('jk-popup-msg').textContent = notif.msg || '';

    var badge = doc.getElementById('jk-popup-icon-badge');
    var prog = doc.getElementById('jk-popup-progress');

    topWin.requestAnimationFrame(function() {{
      topWin.requestAnimationFrame(function() {{
        overlay.style.opacity = '1';
        overlay.style.backdropFilter = 'blur(4px)';
        overlay.style.WebkitBackdropFilter = 'blur(4px)';
        card.style.opacity = '1';
        card.style.transform = 'translateY(0) scale(1)';
        if (badge) {{
          badge.style.opacity = '1';
          badge.style.transform = 'scale(1)';
        }}
        if (prog) {{
          prog.style.transform = 'scaleX(0)';
        }}
      }});
    }});

    var isClosing = false;
    var autoTimer = null;

    function onKeyDown(e) {{
      if (e.key === 'Escape') closePopup();
    }}

    function closePopup() {{
      if (isClosing) return;
      isClosing = true;
      if (autoTimer) clearTimeout(autoTimer);
      doc.removeEventListener('keydown', onKeyDown, true);

      overlay.style.pointerEvents = 'none';
      overlay.style.transition = 'opacity 0.24s cubic-bezier(0.4, 0, 1, 1), backdrop-filter 0.24s ease, -webkit-backdrop-filter 0.24s ease';
      overlay.style.opacity = '0';
      overlay.style.backdropFilter = 'blur(0px)';
      overlay.style.WebkitBackdropFilter = 'blur(0px)';

      card.style.transition = 'opacity 0.22s cubic-bezier(0.4, 0, 1, 1), transform 0.24s cubic-bezier(0.4, 0, 1, 1)';
      card.style.opacity = '0';
      card.style.transform = 'translateY(10px) scale(0.95)';

      setTimeout(function() {{
        if (overlay && overlay.parentNode) overlay.remove();
      }}, 260);
    }}

    doc.addEventListener('keydown', onKeyDown, true);

    var btnX = doc.getElementById('jk-popup-close-x');
    var btnOk = doc.getElementById('jk-popup-ok-btn');
    if (btnX) {{
      btnX.addEventListener('click', closePopup);
      btnX.addEventListener('mouseenter', function() {{ btnX.style.transform = 'scale(1.06)'; }});
      btnX.addEventListener('mouseleave', function() {{ btnX.style.transform = 'scale(1)'; }});
    }}
    if (btnOk) {{
      btnOk.addEventListener('click', closePopup);
      btnOk.addEventListener('mouseenter', function() {{ btnOk.style.transform = 'translateY(-1px)'; btnOk.style.filter = 'brightness(1.06)'; }});
      btnOk.addEventListener('mouseleave', function() {{ btnOk.style.transform = 'translateY(0)'; btnOk.style.filter = 'none'; }});
    }}
    overlay.addEventListener('click', function(e) {{
      if (e.target === overlay) closePopup();
    }});
    if (btnOk) btnOk.focus();
    autoTimer = setTimeout(closePopup, 6000);
  }}

  function injectAllIcons() {{
    doc.querySelectorAll('[data-js-icon]').forEach(function(el) {{
      var name = el.getAttribute('data-js-icon');
      if (ICONS[name] && el.getAttribute('data-rendered') !== '1') {{
        el.innerHTML = ICONS[name];
        el.setAttribute('data-rendered', '1');
      }}
    }});

    var navMap = {{ 'Dashboard': ICONS.calendar, 'Input Agenda': ICONS.plus, 'Semua Record': ICONS.folder }};
    doc.querySelectorAll('[data-testid="stSidebar"] .stRadio label p').forEach(function(p) {{
      var txt = p.textContent.trim();
      if (navMap[txt] && !p.querySelector('.js-svg-ico')) {{
        var span = doc.createElement('span');
        span.className = 'js-svg-ico';
        span.style.marginRight = '9px';
        span.innerHTML = navMap[txt];
        p.prepend(span);
      }}
    }});

    var btnRules = [
      {{ match: /^Simpan/, icon: ICONS.save, variant: null }},
      {{ match: /^Input$/, icon: ICONS.plus, variant: null }},
      {{ match: /^Tambah Agenda$/, icon: ICONS.plus, variant: null }},
      {{ match: /^Ya,\\s*Hapus( File)?$/, icon: ICONS.trash, variant: 'danger-solid' }},
      {{ match: /^Hapus/, icon: ICONS.trash, variant: 'danger' }},
      {{ match: /^Batal$/, icon: ICONS.close, variant: 'secondary' }},
      {{ match: /^Tutup$/, icon: ICONS.close, variant: 'secondary' }},
      {{ match: /^Kembali$/, icon: ICONS.close, variant: 'secondary' }},
      {{ match: /^⬇/, icon: ICONS.download, variant: null }},
      {{ match: /^Lihat$/, icon: ICONS.eye, variant: null }},
      {{ match: /^Edit$/, icon: ICONS.edit, variant: 'secondary' }}
    ];
    doc.querySelectorAll('button p, [role="tab"] p').forEach(function(p) {{
      var txt = p.textContent.trim();
      var btn = p.closest('button');
      for (var i = 0; i < btnRules.length; i++) {{
        if (btnRules[i].match.test(txt)) {{
          if (btn && btnRules[i].variant) {{
            btn.setAttribute('data-btn-variant', btnRules[i].variant);
          }}
          if (!p.querySelector('.js-svg-ico')) {{
            if (txt.charAt(0) === '⬇') {{
              p.childNodes.forEach(function(node) {{
                if (node.nodeType === 3) node.textContent = node.textContent.replace(/^[ ]*⬇[ ]*/, '');
              }});
            }}
            var s = doc.createElement('span');
            s.className = 'js-svg-ico';
            s.style.marginRight = '6px';
            s.innerHTML = btnRules[i].icon;
            p.prepend(s);
          }}
          break;
        }}
      }}
    }});

    syncThemeStyles();
  }}

  ensureThemeButton();
  injectAllIcons();
  showCenterPopup({notif_json});

  if (topWin.__jkClickHandler) {{
    doc.removeEventListener('click', topWin.__jkClickHandler, true);
  }}
  topWin.__jkClickHandler = function() {{
    topWin.requestAnimationFrame(syncThemeStyles);
    setTimeout(syncThemeStyles, 40);
    setTimeout(syncThemeStyles, 160);
  }};
  doc.addEventListener('click', topWin.__jkClickHandler, true);

  if (topWin.__jkFocusHandler) {{
    doc.removeEventListener('focusin', topWin.__jkFocusHandler, true);
  }}
  topWin.__jkFocusHandler = function() {{
    topWin.requestAnimationFrame(syncThemeStyles);
    setTimeout(syncThemeStyles, 30);
  }};
  doc.addEventListener('focusin', topWin.__jkFocusHandler, true);

  if (topWin.__jkKeyHandler) {{
    doc.removeEventListener('keydown', topWin.__jkKeyHandler, true);
  }}
  topWin.__jkKeyHandler = function(e) {{
    if (e.altKey && !e.ctrlKey && !e.metaKey && (e.key === 't' || e.key === 'T')) {{
      e.preventDefault();
      var cur = getActiveTheme();
      applyTheme(cur === 'dark' ? 'light' : 'dark');
    }}
  }};
  doc.addEventListener('keydown', topWin.__jkKeyHandler, true);

  if (topWin.__jkObserver) {{
    topWin.__jkObserver.disconnect();
  }}
  topWin.__jkObserver = new topWin.MutationObserver(function() {{
    injectAllIcons();
  }});
  topWin.__jkObserver.observe(doc.documentElement, {{
    childList: true,
    subtree: true
  }});
}})();
</script>
</body></html>
""", height=1)


# ── Data helpers ──────────────────────────────────────────────────────────────
# Escape teks pengguna agar tidak menjadi tautan/gambar Markdown
def _md_escape(teks):
    return re.sub(r"([\\`*_{}\[\]()#+\-.!|>~])", r"\\\1", str(teks))


# Nama file aman untuk Windows dan tanpa komponen folder
def _safe_filename(name):
    nama = os.path.basename(str(name or "").replace("\\", "/")).strip().rstrip(". ")
    nama = re.sub(r'[<>:"|?*\x00-\x1f]', "_", nama).strip().rstrip(". ")
    if not nama or nama in (".", ".."):
        nama = "lampiran"
    batang, ekstensi = os.path.splitext(nama)
    if batang.upper() in {"CON", "PRN", "AUX", "NUL"} or re.fullmatch(r"(COM|LPT)[1-9]", batang.upper()):
        batang = "_" + batang
    if len(batang) > 120:
        batang = batang[:120].rstrip(". ")
    return (batang or "lampiran") + ekstensi[:20]


# Normalisasi skema record agar data lama/backup tidak membuat aplikasi crash
def normalize_records(data):
    if not isinstance(data, list):
        return None
    max_id = 0
    for r in data:
        if isinstance(r, dict):
            try:
                val = int(r.get("id") or 0)
            except (ValueError, TypeError, OverflowError):
                val = 0
            if 0 < val < 9007199254740992:
                max_id = max(max_id, val)
    normalized = []
    seen_ids = set()
    for r in data:
        if not isinstance(r, dict):
            continue
        try:
            rid = int(r.get("id") or 0)
        except (ValueError, TypeError, OverflowError):
            rid = 0
        if rid <= 0 or rid >= 9007199254740992 or rid in seen_ids:
            max_id += 1
            rid = max_id
        seen_ids.add(rid)
        try:
            tanggal = datetime.strptime(str(r.get("tanggal", ""))[:10], "%Y-%m-%d").date().isoformat()
        except (TypeError, ValueError):
            tanggal = date.today().isoformat()
        raw_files = r.get("files", [r.get("file")] if r.get("file") else [])
        if isinstance(raw_files, str):
            raw_files = [raw_files]
        elif not isinstance(raw_files, list):
            raw_files = []
        files = []
        for fn in raw_files:
            if isinstance(fn, str) and fn.strip():
                safe = _safe_filename(fn)
                if safe.casefold() not in {f.casefold() for f in files}:
                    files.append(safe)
        normalized.append({
            "id": rid,
            "tanggal": tanggal,
            "judul": str(r.get("judul") or "").strip() or "(Tanpa judul)",
            "deskripsi": str(r.get("deskripsi") or ""),
            "files": files,
            "dibuat": str(r.get("dibuat") or ""),
        })
    return normalized


# ID baru tidak memakai ulang ID agenda yang sudah dihapus
def new_record_id(records):
    return max([int(r.get("id") or 0) for r in records] + [int(time.time() * 1000)]) + 1


# Simpan JSON secara atomik dengan satu backup terakhir yang valid
def save_data(records):
    records = normalize_records(records) or []
    with DATA_LOCK:
        folder = os.path.dirname(os.path.abspath(DATA_FILE))
        if os.path.exists(DATA_FILE):
            try:
                if _read_data_file(DATA_FILE) is not None:
                    shutil.copy2(DATA_FILE, DATA_BACKUP_FILE)
            except (json.JSONDecodeError, OSError):
                pass
        fd, tmp_path = tempfile.mkstemp(prefix=".data_kegiatan_", suffix=".tmp", dir=folder)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(records, f, ensure_ascii=False, indent=2)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp_path, DATA_FILE)
            try:
                write_daily_backup(records)
                st.session_state.pop("backup_warn", None)
            except Exception:
                st.session_state["backup_warn"] = "Data tersimpan, tetapi backup ZIP harian gagal dibuat. Periksa ruang penyimpanan folder backups."
        finally:
            try:
                os.remove(tmp_path)
            except OSError:
                pass


# Baca JSON dan kembalikan hanya bila isinya daftar record
def _read_data_file(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data if isinstance(data, list) else None


# Muat data utama, atau backup .bak bila utama rusak/hilang
def load_data():
    for path in (DATA_FILE, DATA_BACKUP_FILE):
        if not os.path.exists(path):
            continue
        try:
            raw = _read_data_file(path)
        except (json.JSONDecodeError, OSError):
            raw = None
        if raw is None:
            continue
        normalized = normalize_records(raw) or []
        if normalized != raw:
            try:
                save_data(normalized)
            except Exception:
                pass
        return normalized
    return []


def file_too_big(uf):
    if uf is not None and getattr(uf, "size", 0) > MAX_FILE_BYTES:
        size_mb = f"{uf.size / (1024 * 1024):.1f}".replace(".", ",")
        return f'File "{uf.name}" berukuran {size_mb} MB, melebihi batas maksimal {MAX_FILE_MB} MB.'
    return None


# Validasi jumlah, ukuran per file, dan total upload
def validate_uploads(files):
    files = list(files or [])
    if len(files) > MAX_UPLOAD_FILES:
        return f"Maksimal {MAX_UPLOAD_FILES} file dalam satu kali simpan."
    for uf in files:
        msg = file_too_big(uf)
        if msg:
            return msg
    if sum(getattr(uf, "size", 0) for uf in files) > MAX_UPLOAD_TOTAL_BYTES:
        return "Total ukuran file melebihi batas maksimal 25 MB dalam satu kali simpan."
    return None


# Simpan upload tanpa menimpa file lain yang namanya sama
def save_uploaded_file(uf):
    data = bytes(uf.getbuffer())
    nama = _safe_filename(uf.name)
    batang, ekstensi = os.path.splitext(nama)
    kandidat = nama
    nomor = 2
    with DATA_LOCK:
        while os.path.exists(os.path.join(UPLOAD_DIR, kandidat)):
            with open(os.path.join(UPLOAD_DIR, kandidat), "rb") as f:
                if hashlib.sha256(f.read()).digest() == hashlib.sha256(data).digest():
                    return kandidat
            kandidat = f"{batang} ({nomor}){ekstensi}"
            nomor += 1
        fd, tmp_path = tempfile.mkstemp(prefix=".upload_", dir=UPLOAD_DIR)
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(data)
            os.replace(tmp_path, os.path.join(UPLOAD_DIR, kandidat))
        finally:
            try:
                os.remove(tmp_path)
            except OSError:
                pass
    return kandidat


# Buat isi ZIP backup data dan lampiran yang benar-benar terhubung ke agenda
def build_backup_zip_bytes(records=None):
    records = load_data() if records is None else (normalize_records(records) or [])
    files = []
    for r in records:
        for name in r.get("files") or []:
            if name.casefold() not in {f.casefold() for f in files} and os.path.isfile(os.path.join(UPLOAD_DIR, name)):
                files.append(name)
    manifest = {
        "aplikasi": "Jurnal Agenda - Badan Komunikasi Pemerintah",
        "dibuat": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "jumlah_agenda": len(records),
        "jumlah_file": len(files),
    }
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
        zf.writestr("data_kegiatan.json", json.dumps(records, ensure_ascii=False, indent=2))
        for name in files:
            zf.write(os.path.join(UPLOAD_DIR, name), f"uploaded_files/{name}")
    return buffer.getvalue()


# Tanda perubahan data/lampiran untuk cache ZIP backup manual
def backup_signature():
    parts = []
    for path in [DATA_FILE] + [os.path.join(UPLOAD_DIR, n) for n in sorted(os.listdir(UPLOAD_DIR)) if os.path.isfile(os.path.join(UPLOAD_DIR, n))]:
        try:
            stat = os.stat(path)
            parts.append((os.path.basename(path), stat.st_size, stat.st_mtime_ns))
        except OSError:
            parts.append((os.path.basename(path), -1, -1))
    return tuple(parts)


# ZIP backup manual dibangun ulang hanya bila data/lampiran berubah
@st.cache_data(show_spinner=False, max_entries=2)
def cached_backup_zip_bytes(signature):
    return build_backup_zip_bytes()


# Nama backup harian yang tanggalnya valid dan tidak di masa depan
def _daily_backup_names():
    hasil = []
    if not os.path.isdir(BACKUP_DIR):
        return hasil
    for name in os.listdir(BACKUP_DIR):
        m = re.fullmatch(r"Jurnal-Agenda-Backup-(\d{4}-\d{2}-\d{2})\.zip", name)
        if not m:
            continue
        try:
            tgl = datetime.strptime(m.group(1), "%Y-%m-%d").date()
        except ValueError:
            continue
        if tgl <= date.today():
            hasil.append(name)
    return sorted(hasil)


# Tulis backup harian dan hapus backup yang melewati retensi
def write_daily_backup(records=None):
    with DATA_LOCK:
        os.makedirs(BACKUP_DIR, exist_ok=True)
        path = os.path.join(BACKUP_DIR, f"Jurnal-Agenda-Backup-{date.today():%Y-%m-%d}.zip")
        fd, tmp_path = tempfile.mkstemp(prefix=".backup_", suffix=".tmp", dir=BACKUP_DIR)
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(build_backup_zip_bytes(records))
            os.replace(tmp_path, path)
        finally:
            try:
                os.remove(tmp_path)
            except OSError:
                pass
        for old_name in _daily_backup_names()[:-BACKUP_RETENTION_DAYS]:
            try:
                os.remove(os.path.join(BACKUP_DIR, old_name))
            except OSError:
                pass
        safety = sorted(
            name for name in os.listdir(BACKUP_DIR)
            if name.startswith("Sebelum-Restore-") and name.endswith(".zip")
        )
        for old_name in safety[:-10]:
            try:
                os.remove(os.path.join(BACKUP_DIR, old_name))
            except OSError:
                pass
        return path


# Pastikan backup hari ini ada dan isinya valid saat aplikasi dibuka
def ensure_daily_backup():
    path = os.path.join(BACKUP_DIR, f"Jurnal-Agenda-Backup-{date.today():%Y-%m-%d}.zip")
    try:
        data_valid = os.path.exists(DATA_FILE) and _read_data_file(DATA_FILE) is not None
    except (json.JSONDecodeError, OSError):
        data_valid = False
    if not data_valid:
        st.session_state["backup_warn"] = "Data utama rusak/hilang dan belum berhasil dipulihkan. Backup lama tidak ditimpa agar data di dalamnya tetap aman."
        return None
    if os.path.exists(path):
        try:
            stat = os.stat(path)
            tanda = (stat.st_size, stat.st_mtime_ns)
            if st.session_state.get("daily_backup_checked") == tanda:
                return path
            with zipfile.ZipFile(path) as zf:
                if zf.testzip() is not None:
                    raise ValueError("ZIP rusak")
                records = json.loads(zf.read("data_kegiatan.json").decode("utf-8"))
                if normalize_records(records) is None:
                    raise ValueError("Data backup tidak valid")
            st.session_state["daily_backup_checked"] = tanda
            return path
        except Exception:
            pass
    hasil = write_daily_backup()
    try:
        stat = os.stat(hasil)
        st.session_state["daily_backup_checked"] = (stat.st_size, stat.st_mtime_ns)
    except OSError:
        pass
    return hasil


# Pulihkan data dari ZIP backup setelah validasi, staging, dan backup pengaman
def restore_backup_zip(uploaded_zip):
    raw = bytes(uploaded_zip.getbuffer())
    with DATA_LOCK:
        staging = tempfile.mkdtemp(prefix=".restore_", dir=BASE_DIR)
        old_uploads = None
        try:
            staged_uploads = os.path.join(staging, "uploaded_files")
            os.makedirs(staged_uploads)
            with zipfile.ZipFile(io.BytesIO(raw)) as zf:
                infos = zf.infolist()
                if len(infos) > 10000:
                    raise ValueError("File backup berisi terlalu banyak entri.")
                if sum(info.file_size for info in infos) > 500 * 1024 * 1024:
                    raise ValueError("Isi backup terlalu besar.")
                names = {}
                for info in infos:
                    name = info.filename.replace("\\", "/").strip("/")
                    if not name:
                        continue
                    if name.startswith("/") or ".." in name.split("/"):
                        raise ValueError("Struktur file backup tidak aman.")
                    if name in names:
                        raise ValueError("File backup berisi entri ganda.")
                    names[name] = info
                if "data_kegiatan.json" not in names:
                    raise ValueError("File data_kegiatan.json tidak ditemukan di backup.")
                raw_records = json.loads(zf.read("data_kegiatan.json").decode("utf-8"))
                records = normalize_records(raw_records)
                if records is None:
                    raise ValueError("Data agenda di backup tidak valid.")
                restored = {}
                for name in names:
                    if name.startswith("uploaded_files/") and not name.endswith("/"):
                        filename = _safe_filename(name)
                        if filename.casefold() in {f.casefold() for f in restored}:
                            raise ValueError("File backup berisi nama lampiran ganda.")
                        restored[filename] = name
                for filename, arcname in restored.items():
                    with zf.open(names[arcname]) as src, open(os.path.join(staged_uploads, filename), "wb") as dst:
                        shutil.copyfileobj(src, dst)
            os.makedirs(BACKUP_DIR, exist_ok=True)
            safety_name = f"Sebelum-Restore-{datetime.now():%Y-%m-%d-%H%M%S-%f}.zip"
            fd, tmp_path = tempfile.mkstemp(prefix=".safety_", suffix=".tmp", dir=BACKUP_DIR)
            try:
                with os.fdopen(fd, "wb") as f:
                    f.write(build_backup_zip_bytes())
                os.replace(tmp_path, os.path.join(BACKUP_DIR, safety_name))
            finally:
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass
            old_uploads = tempfile.mkdtemp(prefix=".uploads_old_", dir=BASE_DIR)
            os.rmdir(old_uploads)
            if os.path.isdir(UPLOAD_DIR):
                os.replace(UPLOAD_DIR, old_uploads)
            else:
                old_uploads = None
            try:
                os.replace(staged_uploads, UPLOAD_DIR)
                save_data(records)
            except Exception:
                shutil.rmtree(UPLOAD_DIR, ignore_errors=True)
                if old_uploads and os.path.isdir(old_uploads):
                    os.replace(old_uploads, UPLOAD_DIR)
                    old_uploads = None
                raise
            if os.path.isdir(STATIC_DIR):
                for name in os.listdir(STATIC_DIR):
                    path = os.path.join(STATIC_DIR, name)
                    if os.path.isfile(path):
                        try:
                            os.remove(path)
                        except OSError:
                            pass
            hilang = {f.casefold() for r in records for f in r.get("files") or []} - {f.casefold() for f in restored}
            return len(records), len(restored), safety_name, len(hilang)
        finally:
            shutil.rmtree(staging, ignore_errors=True)
            if old_uploads:
                shutil.rmtree(old_uploads, ignore_errors=True)


# Pulihkan otomatis dari kandidat valid terbaru bila data utama rusak/hilang
def auto_restore_if_needed():
    try:
        if os.path.exists(DATA_FILE) and _read_data_file(DATA_FILE) is not None:
            return None
    except (json.JSONDecodeError, OSError):
        pass
    candidates = []
    if os.path.exists(DATA_BACKUP_FILE):
        candidates.append((os.path.getmtime(DATA_BACKUP_FILE), "bak", DATA_BACKUP_FILE))
    for name in _daily_backup_names():
        path = os.path.join(BACKUP_DIR, name)
        candidates.append((os.path.getmtime(path), "zip", path))
    if os.path.isdir(BACKUP_DIR):
        for name in os.listdir(BACKUP_DIR):
            if name.startswith("Sebelum-Restore-") and name.endswith(".zip"):
                path = os.path.join(BACKUP_DIR, name)
                candidates.append((os.path.getmtime(path), "zip", path))
    for _, kind, path in sorted(candidates, reverse=True):
        try:
            if kind == "bak":
                records = normalize_records(_read_data_file(path))
                if records is None:
                    continue
                save_data(records)
                return "Data utama rusak/hilang dan berhasil dipulihkan otomatis dari data_kegiatan.json.bak."
            with open(path, "rb") as f:
                total_records, total_files, _, _hilang = restore_backup_zip(io.BytesIO(f.read()))
            return (
                f"Data utama rusak/hilang dan berhasil dipulihkan otomatis dari {os.path.basename(path)} "
                f"({total_records} agenda, {total_files} file)."
            )
        except Exception:
            continue
    return None


# Hapus lampiran hanya dari folder upload/static aplikasi ini
def delete_record_files(filenames, records):
    keep = {_safe_filename(f).casefold() for r in records for f in (r.get("files") or []) if isinstance(f, str)}
    for fn in filenames or []:
        if not isinstance(fn, str):
            continue
        safe = _safe_filename(fn)
        if safe.casefold() in keep:
            continue
        for folder in (UPLOAD_DIR, STATIC_DIR):
            path = os.path.join(folder, safe)
            if os.path.dirname(os.path.abspath(path)) != os.path.abspath(folder):
                continue
            try:
                os.remove(path)
            except OSError:
                pass


# Tag nama file lampiran tanpa tautan atau unduhan
def file_tag(filename, label, full_width=False):
    ada = os.path.exists(os.path.join(UPLOAD_DIR, filename))
    teks = label if ada else f"{label} (tidak ditemukan)"
    lebar = "display:block;width:100%;box-sizing:border-box;" if full_width else "display:inline-block;max-width:100%;"
    st.markdown(
        f'<div title="{html.escape(filename, quote=True)}" style="{lebar}padding:8px 14px;border:1px solid var(--border-s);border-radius:8px;background:var(--surface);color:var(--txt1);font-size:13px;font-weight:600;line-height:1.35;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;cursor:default;">{html.escape(teks)}</div>',
        unsafe_allow_html=True,
    )



# Entri ZIP, satu per lampiran (nama sama digeser pakai tanggal)
def entri_zip(records, nama_terpakai=None):
    entri = []
    terpakai = set(nama_terpakai or [])
    for r in records:
        tgl = str(r.get("tanggal", ""))[:10]
        for fn in r.get("files") or []:
            nama = os.path.basename(str(fn))
            if not nama:
                continue
            path = os.path.join(UPLOAD_DIR, nama)
            if not os.path.isfile(path):
                continue
            dasar, ekst = os.path.splitext(nama)
            awalan = f"{tgl}_" if tgl else ""
            arc = nama
            if arc in terpakai:
                arc = awalan + nama
            n = 2
            while arc in terpakai:
                arc = f"{awalan}{dasar} ({n}){ekst}"
                n += 1
            terpakai.add(arc)
            entri.append((arc, path))
    return entri


# Bungkus teks PDF berdasarkan lebar huruf agar tidak melewati margin
def _bungkus_teks_pdf(teks, lebar, ukuran):
    lebar_huruf = dict(zip(" !\"#$%&'()*+,-./0123456789:;<=>?@", [278,278,355,556,556,889,667,222,333,333,389,584,278,333,278,278] + [556]*10 + [278,278,584,584,584,556,1015]))
    lebar_huruf.update(dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", [667,667,722,722,667,611,778,722,278,500,667,556,833,722,778,667,778,722,667,611,722,667,944,667,667,611])))
    lebar_huruf.update(dict(zip("abcdefghijklmnopqrstuvwxyz", [556,556,500,556,556,278,556,556,222,222,500,222,833,556,556,556,556,333,500,278,556,500,722,500,500,500])))
    lebar_huruf.update({"[": 278, "\\": 278, "]": 278, "^": 469, "_": 556, "`": 222, "{": 334, "|": 260, "}": 334, "~": 584, "\u2022": 350, "\u00a0": 278, "\u2013": 556, "\u2014": 1000})

    def ukur(potongan):
        return sum(lebar_huruf.get(ch, 556) for ch in potongan) * ukuran / 1000

    def potong_kata(kata):
        potongan = []
        sisa = kata
        while sisa and ukur(sisa) > lebar:
            batas = 1
            while batas < len(sisa) and ukur(sisa[:batas + 1]) <= lebar:
                batas += 1
            potongan.append(sisa[:batas])
            sisa = sisa[batas:]
        if sisa:
            potongan.append(sisa)
        return potongan

    hasil = []
    bersih = str(teks or "").replace("\r\n", "\n").replace("\r", "\n")
    for paragraf in bersih.split("\n"):
        kata_kata = [kata for kata in paragraf.strip().replace("\t", " ").split(" ") if kata]
        if not kata_kata:
            hasil.append("")
            continue
        baris = ""
        for kata in kata_kata:
            for potongan in potong_kata(kata):
                calon = f"{baris} {potongan}".strip()
                if baris and ukur(calon) > lebar:
                    hasil.append(baris)
                    baris = potongan
                else:
                    baris = calon
        if baris:
            hasil.append(baris)
    return hasil or [""]


# PDF deskripsi seluruh kegiatan pada periode terpilih
def build_deskripsi_pdf(subjudul, records):
    baris = []

    def tambah(teks, font="F1", ukuran=10.5, jarak=15, sebelum=0, warna=(0.12, 0.16, 0.22), indent=0, lebar=487, jaga=0):
        for i, potongan in enumerate(_bungkus_teks_pdf(teks, lebar, ukuran)):
            baris.append((potongan, font, ukuran, jarak, sebelum if i == 0 else 0, warna, indent, jaga if i == 0 else 0))

    tambah("BADAN KOMUNIKASI PEMERINTAH", "F2", 10, 14, warna=(0.23, 0.36, 0.55), lebar=487)
    tambah("Deskripsi Kegiatan", "F2", 21, 26, 4, (0.04, 0.10, 0.18), lebar=487)
    tambah(subjudul, "F1", 11.5, 16, 2, (0.35, 0.42, 0.52), lebar=487)
    baris.append((None, "F1", 10, 10, 8, (0.78, 0.83, 0.89), 0, 0))
    tambah(f"Total {len(records)} kegiatan", "F1", 10, 14, 4, (0.35, 0.42, 0.52), lebar=487)

    terurut = sorted(records, key=lambda r: (str(r.get("tanggal", ""))[:10], int(r.get("id") or 0)))
    for nomor, r in enumerate(terurut, 1):
        tgl_raw = str(r.get("tanggal", ""))[:10]
        try:
            tgl = fmt_tgl_id(datetime.strptime(tgl_raw, "%Y-%m-%d").date())
        except (TypeError, ValueError):
            tgl = tgl_raw or "Tanggal tidak diketahui"
        tambah(f"{nomor}. {str(r.get('judul', '')).strip() or '(Tanpa judul)'}", "F2", 12.5, 16, 16, (0.04, 0.10, 0.18), lebar=487, jaga=4)
        tambah(tgl, "F1", 9.5, 13, 1, (0.42, 0.48, 0.57), 14, 473)
        tambah("Deskripsi", "F2", 9.5, 13, 8, (0.23, 0.36, 0.55), 14, 473, jaga=1)
        deskripsi = str(r.get("deskripsi", "")).strip()
        tambah(deskripsi or "Tidak ada deskripsi.", "F1", 10.5, 15, 1, (0.12, 0.16, 0.22) if deskripsi else (0.42, 0.48, 0.57), 14, 473)
        tambah("Lampiran", "F2", 9.5, 13, 8, (0.23, 0.36, 0.55), 14, 473, jaga=1)
        files = [os.path.basename(str(fn)) for fn in (r.get("files") or []) if os.path.basename(str(fn))]
        if files:
            for fn in files:
                ada = os.path.isfile(os.path.join(UPLOAD_DIR, fn))
                tambah(f"\u2022\u00a0{fn}" + ("" if ada else " (file tidak ditemukan)"), "F1", 10, 14, 1, (0.12, 0.16, 0.22), 14, 473)
        else:
            tambah("Tidak ada lampiran.", "F1", 10, 14, 1, (0.42, 0.48, 0.57), 14, 473)

    halaman = []
    kini = []
    y = 742
    for idx, item in enumerate(baris):
        tinggi = item[3] + item[4]
        tinggi_jaga = min(sum(x[3] + x[4] for x in baris[idx + 1:idx + 1 + item[7]]), 620)
        if kini and y - tinggi - tinggi_jaga < 64:
            halaman.append(kini)
            kini = []
            y = 742
        y -= tinggi
        kini.append((y, item))
    if kini or not halaman:
        halaman.append(kini)

    def esc(teks):
        return str(teks).replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    streams = []
    for nomor_halaman, isi in enumerate(halaman, 1):
        perintah = [
            "BT /F1 8.5 Tf 0.42 0.48 0.57 rg 1 0 0 1 54 802 Tm (" + esc("Jurnal Agenda \u2014 Badan Komunikasi Pemerintah") + ") Tj ET",
            "0.78 0.83 0.89 RG 0.7 w 54 790 m 541 790 l S",
            f"BT /F1 8.5 Tf 0.42 0.48 0.57 rg 1 0 0 1 272 36 Tm (Halaman {nomor_halaman} dari {len(halaman)}) Tj ET",
        ]
        for y_pos, (teks, font, ukuran, jarak, sebelum, warna, indent, jaga) in isi:
            if teks is None:
                perintah.append(f"{warna[0]:.2f} {warna[1]:.2f} {warna[2]:.2f} RG 0.8 w 54 {y_pos + 5:.1f} m 541 {y_pos + 5:.1f} l S")
            elif teks:
                perintah.append(f"BT /{font} {ukuran} Tf {warna[0]:.2f} {warna[1]:.2f} {warna[2]:.2f} rg 1 0 0 1 {54 + indent} {y_pos:.1f} Tm ({esc(teks)}) Tj ET")
        streams.append("\n".join(perintah).encode("cp1252", errors="replace"))

    page_ids = [5 + i * 2 for i in range(len(streams))]
    content_ids = [6 + i * 2 for i in range(len(streams))]
    info_id = 5 + len(streams) * 2
    objects = {
        1: b"<< /Type /Catalog /Pages 2 0 R >>",
        2: ("<< /Type /Pages /Kids [" + " ".join(f"{pid} 0 R" for pid in page_ids) + f"] /Count {len(page_ids)} >>").encode("ascii"),
        3: b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
        4: b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>",
        info_id: ("<< /Title (" + esc(f"Deskripsi Kegiatan {subjudul}") + ") >>").encode("cp1252", errors="replace"),
    }
    for pid, cid, stream in zip(page_ids, content_ids, streams):
        objects[pid] = f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595.28 841.89] /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {cid} 0 R >>".encode("ascii")
        objects[cid] = b"<< /Length " + str(len(stream)).encode("ascii") + b" >>\nstream\n" + stream + b"\nendstream"

    pdf = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = {}
    for oid in sorted(objects):
        offsets[oid] = len(pdf)
        pdf.extend(f"{oid} 0 obj\n".encode("ascii"))
        pdf.extend(objects[oid])
        pdf.extend(b"\nendobj\n")
    xref = len(pdf)
    pdf.extend(f"xref\n0 {info_id + 1}\n".encode("ascii"))
    pdf.extend(b"0000000000 65535 f \n")
    for oid in range(1, info_id + 1):
        pdf.extend(f"{offsets[oid]:010d} 00000 n \n".encode("ascii"))
    pdf.extend(f"trailer\n<< /Size {info_id + 1} /Root 1 0 R /Info {info_id} 0 R >>\nstartxref\n{xref}\n%%EOF".encode("ascii"))
    return bytes(pdf)


# ZIP kegiatan berisi folder lampiran dan folder kegiatan per bulan
def build_kegiatan_zip(periode, records, entri, nama_pdf):
    buf = io.BytesIO()
    folder_lampiran = f"File Lampiran {periode}"
    folder_kegiatan = f"Kegiatan {periode}"
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(f"{folder_lampiran}/", b"")
        for arc, path in entri:
            try:
                z.write(path, arcname=f"{folder_lampiran}/{arc}")
            except OSError:
                continue
        z.writestr(f"{folder_kegiatan}/", b"")
        z.writestr(f"{folder_kegiatan}/{nama_pdf}", build_deskripsi_pdf(f"Periode {periode}", records))
    return buf.getvalue()


# Tombol unduh kegiatan bulanan dalam satu ZIP
def unduh_kegiatan_bulanan(tahun, bulan, records):
    periode = f"{NAMA_BULAN_ID[bulan]} {tahun}"
    nama_pdf = f"Kegiatan {periode}.pdf"
    entri = entri_zip(records)
    nama_zip = f"Kegiatan {periode}.zip"
    if records:
        st.download_button("\u2B07 Unduh Kegiatan", build_kegiatan_zip(periode, records, entri, nama_pdf), file_name=nama_zip, mime="application/zip", key=f"unduh_kegiatan_bulanan_{tahun}_{bulan}", use_container_width=True, help=f"{len(records)} kegiatan \u00b7 {len(entri)} file terlampir + PDF deskripsi")
    else:
        st.download_button("\u2B07 Unduh Kegiatan", b"", file_name=nama_zip, mime="application/zip", key=f"unduh_kegiatan_bulanan_{tahun}_{bulan}", use_container_width=True, disabled=True, help="Belum ada kegiatan di bulan ini")

# Tombol unduh file lampiran harian langsung dalam format asli
def unduh_file_lampiran_harian(tgl, records):
    entri = entri_zip(records)
    if not entri:
        st.download_button("\u2B07 Unduh File Lampiran", b"", file_name="lampiran", key=f"unduh_file_lampiran_harian_{tgl}", use_container_width=True, disabled=True, help="Belum ada file terlampir di tanggal ini")
        return
    for idx, (arc, path) in enumerate(entri):
        mime, _ = mimetypes.guess_type(path)
        try:
            with open(path, "rb") as f:
                data = f.read()
        except OSError:
            continue
        label = "\u2B07 Unduh File Lampiran" if len(entri) == 1 else f"\u2B07 Unduh File Lampiran: {arc}"
        st.download_button(label, data, file_name=arc, mime=mime or "application/octet-stream", key=f"unduh_file_lampiran_harian_{tgl}_{idx}_{arc}", use_container_width=True, help=arc)


# Tombol unduh kegiatan harian langsung sebagai PDF deskripsi
def unduh_kegiatan_harian(tgl, records):
    try:
        tgl_obj = datetime.strptime(tgl, "%Y-%m-%d").date()
        subjudul = fmt_tgl_id(tgl_obj)
        nama_pdf = f"Kegiatan {tgl_obj.day:02d} {NAMA_BULAN_ID[tgl_obj.month]} {tgl_obj.year}.pdf"
    except (TypeError, ValueError):
        subjudul = tgl
        nama_pdf = f"Kegiatan {tgl}.pdf"
    st.download_button("\u2B07 Unduh Kegiatan", build_deskripsi_pdf(subjudul, records), file_name=nama_pdf, mime="application/pdf", key=f"unduh_kegiatan_harian_{tgl}", use_container_width=True, help=f"PDF deskripsi {len(records)} kegiatan")

def clear_oversize_msg():
    st.session_state.pop("oversize_msg", None)


@st.dialog("File Terlalu Besar", on_dismiss=clear_oversize_msg)
def oversize_dialog():
    st.warning(_md_escape(st.session_state.get("oversize_msg", "")))
    _, c_cls, _ = st.columns([2, 1.4, 2])
    with c_cls:
        if st.button("Tutup", key="oversize_close", use_container_width=True):
            clear_oversize_msg()
            st.rerun()


def get_df():
    data = load_data()
    df = pd.DataFrame(data, columns=["id", "tanggal", "judul", "deskripsi", "files", "dibuat"])
    if df.empty:
        df["tanggal"] = pd.to_datetime(df["tanggal"])
        return df
    df["id"] = df["id"].astype(int)
    df["tanggal"] = pd.to_datetime(df["tanggal"], errors="coerce")
    return df.dropna(subset=["tanggal"])


# Cap waktu tampil dalam format Indonesia
def fmt_dibuat_id(value):
    try:
        dt = datetime.strptime(str(value), "%Y-%m-%d %H:%M:%S")
        return f"{fmt_tgl_id(dt.date(), singkat=True)} pukul {dt:%H:%M}"
    except (TypeError, ValueError):
        return str(value or "")


# Aksi kalender (?cal=): buka dialog hari.
def process_calendar_action():
    raw = st.query_params.get("cal", "")
    if not raw:
        st.session_state.pop("_cal_applied", None)
        return
    try:
        action = json.loads(raw)
        assert isinstance(action, dict)
        if action.get("action") == "open_day":
            tgl = datetime.strptime(str(action.get("tanggal", ""))[:10], "%Y-%m-%d").date().isoformat()
            st.session_state["day_modal"] = {"tanggal": tgl, "mode": "view", "edit_id": None}
            st.session_state.pop("dlg_confirm_delete", None)
    except Exception:
        pass
    st.session_state["_cal_applied"] = True
    st.query_params.clear()
    st.rerun()


def clear_day_modal():
    st.session_state.pop("day_modal", None)
    st.session_state.pop("dlg_confirm_delete", None)
    st.session_state.pop("dlg_draft", None)


# Callback untuk tombol navigasi internal di dalam dialog
def _cb_dlg_edit(tgl, rid):
    st.session_state.pop("dlg_confirm_delete", None)
    st.session_state["day_modal"] = {"tanggal": tgl, "mode": "edit", "edit_id": rid}


def _cb_dlg_ask_delete(rid):
    st.session_state["dlg_confirm_delete"] = rid


def _cb_dlg_cancel_delete():
    st.session_state.pop("dlg_confirm_delete", None)


def _cb_dlg_add(tgl):
    st.session_state.pop("dlg_confirm_delete", None)
    st.session_state["day_modal"] = {"tanggal": tgl, "mode": "add", "edit_id": None}


def _cb_dlg_back_view(tgl):
    st.session_state.pop("dlg_draft", None)
    st.session_state["day_modal"] = {"tanggal": tgl, "mode": "view", "edit_id": None}


@st.dialog("Agenda", width="large", on_dismiss=clear_day_modal)
def day_modal_dialog():
    ctx = st.session_state.get("day_modal") or {}
    tgl = str(ctx.get("tanggal", ""))[:10]
    try:
        d = datetime.strptime(tgl, "%Y-%m-%d").date()
        st.markdown(
            f'<div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px;margin-bottom:8px;">'
            f'<h3 style="margin:0;font-size:19px;">{fmt_tgl_id(d)}</h3>'
            f'</div>',
            unsafe_allow_html=True,
        )
    except Exception:
        st.markdown("### Agenda")
    if ctx.get("mode") == "edit":
        _day_modal_form(tgl, "edit", ctx.get("edit_id"))
    elif ctx.get("mode") == "add":
        _day_modal_form(tgl, "add", None)
    else:
        _day_modal_view(tgl)


# Dialog isi hari: daftar agenda + tombol print hari itu
def _day_modal_view(tgl):
    evs = [r for r in load_data() if str(r.get("tanggal", ""))[:10] == tgl]
    if evs:
        st.markdown('<span class="jk-dialog-downloads" style="display:none;"></span>', unsafe_allow_html=True)
        col_lampiran, col_kegiatan, _ = st.columns([1.05, 0.85, 3.10])
        with col_lampiran:
            unduh_file_lampiran_harian(tgl, evs)
        with col_kegiatan:
            unduh_kegiatan_harian(tgl, evs)

    if not evs:
        st.markdown(
            '<div style="background:var(--surface-alt);border:1px dashed var(--border-s);border-radius:11px;'
            'padding:26px 18px;text-align:center;margin-bottom:14px;">'
            '<div style="font-size:14px;font-weight:600;color:var(--txt1);margin-bottom:4px;">Belum ada agenda di tanggal ini</div>'
            '<div style="font-size:12.5px;color:var(--txt3);">Klik tombol <strong>Tambah Agenda</strong> di bawah untuk membuat jadwal baru.</div>'
            '</div>',
            unsafe_allow_html=True,
        )

    for i, r in enumerate(evs):
        rid = int(r.get("id") or 0)
        is_confirming = (st.session_state.get("dlg_confirm_delete") == rid)
        files = r.get("files", []) or []
        judul_str = str(r.get("judul", ""))

        with st.container(border=True):
            if is_confirming:
                st.markdown('<span class="jk-card-danger-flag" style="display:none;"></span>', unsafe_allow_html=True)

            meta_parts = []
            if r.get("dibuat"):
                meta_parts.append(f"Dicatat: {html.escape(fmt_dibuat_id(r['dibuat']))}")
            if files:
                meta_parts.append(f"{len(files)} lampiran")
            meta_html = (
                f'<div style="font-size:11px;color:var(--txt3);margin-top:3px;">{" · ".join(meta_parts)}</div>'
                if meta_parts else ""
            )
            st.markdown(
                f'<div style="font-size:15.5px;font-weight:700;color:var(--txt1);line-height:1.35;overflow-wrap:anywhere;">'
                f'{html.escape(judul_str)}</div>{meta_html}',
                unsafe_allow_html=True,
            )

            if r.get("deskripsi"):
                st.markdown(
                    f'<div tabindex="0" role="region" aria-label="Deskripsi agenda" style="font-size:13px;color:var(--txt2);line-height:1.6;max-height:200px;overflow-y:auto;'
                    f'white-space:pre-wrap;overflow-wrap:anywhere;word-break:break-word;margin-top:8px;'
                    f'padding-top:8px;border-top:1px solid var(--border);">{html.escape(str(r.get("deskripsi", "")))}</div>',
                    unsafe_allow_html=True,
                )

            if files:
                st.markdown(
                    '<div style="font-size:11px;color:var(--txt3);font-weight:600;text-transform:uppercase;letter-spacing:.4px;margin:10px 0 4px;">File Terlampir</div>',
                    unsafe_allow_html=True,
                )
                fcols = st.columns(min(len(files), 3))
                for fidx, fn in enumerate(files):
                    with fcols[fidx % len(fcols)]:
                        label = fn if len(fn) <= 22 else fn[:19] + "..."
                        file_tag(fn, label)

            if is_confirming:
                st.markdown(
                    '<div style="margin-top:12px;padding:10px 12px;border-radius:8px;border:1px solid var(--danger-s);'
                    'background:var(--surface);font-size:12.5px;font-weight:600;color:var(--danger);text-align:center;">'
                    'Yakin ingin menghapus agenda ini secara permanen?</div>',
                    unsafe_allow_html=True,
                )
                _, cc1, cc2, _ = st.columns([1.8, 1.3, 1.2, 1.8])
                with cc1:
                    if st.button(
                        "Ya, Hapus",
                        key=f"dlgconf_{rid}_{i}",
                        use_container_width=True,
                    ):
                        remaining = [x for x in load_data() if int(x.get("id") or 0) != rid]
                        save_data(remaining)
                        delete_record_files(files, remaining)
                        clear_day_modal()
                        st.session_state["crud_notif"] = {
                            "type": "delete",
                            "title": "Agenda Dihapus",
                            "msg": f'Agenda "{judul_str}" telah dihapus secara permanen.',
                        }
                        st.rerun()
                with cc2:
                    st.button(
                        "Batal",
                        key=f"dlgcancel_{rid}_{i}",
                        on_click=_cb_dlg_cancel_delete,
                        use_container_width=True,
                    )
            else:
                st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
                _, ac1, ac2, _ = st.columns([2.2, 1.1, 1.1, 2.2])
                with ac1:
                    st.button(
                        "Edit",
                        key=f"dlgedit_{rid}_{i}",
                        on_click=_cb_dlg_edit,
                        args=(tgl, rid),
                        use_container_width=True,
                    )
                with ac2:
                    st.button(
                        "Hapus",
                        key=f"dlgdel_{rid}_{i}",
                        on_click=_cb_dlg_ask_delete,
                        args=(rid,),
                        use_container_width=True,
                    )

    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
    _, c_add, _ = st.columns([2, 1.5, 2])
    with c_add:
        st.button(
            "Tambah Agenda",
            key="dlg_add",
            on_click=_cb_dlg_add,
            args=(tgl,),
            use_container_width=True,
        )


def _day_modal_form(tgl, mode, edit_id):
    rec = None
    if mode == "edit" and edit_id:
        rec = next((r for r in load_data() if int(r.get("id") or 0) == int(edit_id)), None)
    if mode == "edit" and not rec:
        st.info("Agenda tidak ditemukan.")
        _, c_nf, _ = st.columns([2, 1.2, 2])
        with c_nf:
            st.button(
                "Kembali",
                key="dlg_notfound",
                on_click=_cb_dlg_back_view,
                args=(tgl,),
                use_container_width=True,
            )
        return
    if rec and rec.get("files"):
        st.markdown(
            '<div style="font-size:11px;color:var(--txt3);font-weight:600;text-transform:uppercase;letter-spacing:.4px;margin-bottom:6px;">File Terlampir</div>',
            unsafe_allow_html=True,
        )
        for fidx, fn in enumerate(list(rec["files"])):
            fc1, fc2 = st.columns([3.5, 1], vertical_alignment="center")
            with fc1:
                label = fn if len(fn) <= 36 else fn[:33] + "..."
                file_tag(fn, label, full_width=True)
            with fc2:
                confirm_key = f"dlg_confirm_file_{rec['id']}_{fidx}"
                if st.session_state.get(confirm_key) == fn:
                    if st.button("Ya, Hapus File", key=f"dlgdelfile_yes_{rec['id']}_{fidx}_{fn}", use_container_width=True):
                        records = load_data()
                        target_id = int(rec["id"])
                        for r in records:
                            if int(r.get("id") or 0) == target_id:
                                r["files"] = [x for x in (r.get("files") or []) if x != fn]
                                break
                        save_data(records)
                        delete_record_files([fn], records)
                        st.session_state.pop(confirm_key, None)
                        st.rerun()
                    if st.button("Batal", key=f"dlgdelfile_no_{rec['id']}_{fidx}_{fn}", use_container_width=True):
                        st.session_state.pop(confirm_key, None)
                        st.rerun()
                elif st.button("Hapus File", key=f"dlgdelfile_{rec['id']}_{fidx}_{fn}", use_container_width=True):
                    st.session_state[confirm_key] = fn
                    st.rerun()
    draft_key = f"{tgl}_{mode}_{edit_id or 0}"
    draft = (st.session_state.get("dlg_draft") or {}).get(draft_key, {})
    init_judul = draft.get("judul", (rec or {}).get("judul", ""))
    init_desc = draft.get("deskripsi", (rec or {}).get("deskripsi", ""))
    key_id = f"{tgl}_{mode}_{edit_id or 0}_{int(st.session_state.get('dlg_gen', 0))}"
    with st.form(f"dlg_day_form_{key_id}", clear_on_submit=False):
        st.markdown(f"**{'Edit Agenda' if rec else 'Tambah Agenda Baru'}**")
        try:
            st.caption(f"Tanggal: {fmt_tgl_id(datetime.strptime(tgl, '%Y-%m-%d').date())} (tetap; ubah tanggal melalui Semua Record)")
        except (TypeError, ValueError):
            pass
        f_judul = st.text_input("Judul Agenda", value=init_judul, key=f"dlg_judul_{key_id}")
        f_desc = st.text_area("Deskripsi / Catatan", value=init_desc, height=140, key=f"dlg_desc_{key_id}")
        f_files = st.file_uploader("Lampirkan file (semua format, maks 5 MB per file)", accept_multiple_files=True, key=f"dlg_files_{key_id}")
        _, c1, c2, _ = st.columns([1.8, 1.3, 1.2, 1.8])
        with c1:
            f_save = st.form_submit_button("Simpan", use_container_width=True)
        with c2:
            f_cancel = st.form_submit_button("Batal", use_container_width=True)
    if f_save:
        upload_msg = validate_uploads(f_files)
        if upload_msg:
            st.session_state["dlg_draft"] = {draft_key: {"judul": f_judul, "deskripsi": f_desc}}
            st.session_state["dlg_gen"] = int(st.session_state.get("dlg_gen", 0)) + 1
            st.session_state["oversize_msg"] = upload_msg
            st.rerun()
        elif not f_judul.strip():
            st.warning("Judul tidak boleh kosong.")
        else:
            records = load_data()
            if rec and not any(int(r.get("id") or 0) == int(rec["id"]) for r in records):
                st.error("Agenda sudah tidak ada. Muat ulang halaman lalu coba lagi.")
                return
            saved = [save_uploaded_file(uf) for uf in (f_files or [])]
            if rec:
                target_id = int(rec["id"])
                for r in records:
                    if int(r.get("id") or 0) == target_id:
                        r["judul"] = f_judul.strip()
                        r["deskripsi"] = f_desc.strip()
                        cur = r.get("files", []) or []
                        r["files"] = cur + [s for s in saved if s not in cur]
                        break
                save_data(records)
                clear_day_modal()
                st.session_state["crud_notif"] = {
                    "type": "update",
                    "title": "Perubahan Disimpan",
                    "msg": f'Agenda "{f_judul.strip()}" berhasil diperbarui.',
                }
            else:
                nid = new_record_id(records)
                records.append({
                    "id": nid,
                    "tanggal": tgl,
                    "judul": f_judul.strip(),
                    "deskripsi": f_desc.strip(),
                    "files": saved,
                    "dibuat": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                })
                save_data(records)
                clear_day_modal()
                st.session_state["crud_notif"] = {
                    "type": "create",
                    "title": "Agenda Ditambahkan",
                    "msg": f'"{f_judul.strip()}" telah disimpan ke database.',
                }
            st.rerun()
    if f_cancel:
        st.session_state.pop("dlg_draft", None)
        st.session_state["dlg_gen"] = int(st.session_state.get("dlg_gen", 0)) + 1
        st.session_state["day_modal"] = {"tanggal": tgl, "mode": "view", "edit_id": None}
        st.rerun()


def build_calendar_html(tahun, bulan, ev_map):
    DAY_N = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]
    cal = calendar.monthcalendar(tahun, bulan)
    today = date.today()
    hdr = "".join(f'<th>{d}</th>' for d in DAY_N)
    rows = ""
    for week in cal:
        rows += "<tr>"
        for day in week:
            if day == 0:
                rows += '<td class="empty"></td>'
                continue
            is_today = (day == today.day and bulan == today.month and tahun == today.year)
            has_ev = day in ev_map
            cls = ("today " if is_today else "") + ("has-ev" if has_ev else "")
            pills = ""
            for ev in ev_map.get(day, [])[:2]:
                short = html.escape(ev[:20] + "..." if len(ev) > 20 else ev)
                pills += f'<div class="pill">{short}</div>'
            extra = len(ev_map.get(day, [])) - 2
            if extra > 0:
                pills += f'<div class="more">+{extra} lainnya</div>'
            label_tgl = fmt_tgl_id(date(tahun, bulan, day))
            label_agenda = f", {len(ev_map.get(day, []))} agenda" if has_ev else ", belum ada agenda"
            rows += f'<td class="{cls}" data-day="{day}" tabindex="0" role="button" aria-label="{html.escape(label_tgl + label_agenda, quote=True)}"><span class="num">{day}</span>{pills}</td>'
        rows += "</tr>"

    return f"""<!DOCTYPE html><html><head><meta charset="utf-8">
<style>
{FONT_CSS}
:root{{--bg:#FFFFFF;--sa:#F1F5F9;--bd:#DCE4EE;--t1:#0B192C;--t2:#334155;--t3:#52657D;
  --ac:#3B82F6;--ac-hov:#2563EB;--ab:#EFF6FF;--pb:#EFF6FF;--ok:#059669;--dk:#DC2626;--warn:#D97706;--sb-track:#E6EDF6;--sb-thumb:#9FB8D8;}}
.dark{{--bg:#0E203B;--sa:#152D52;--bd:#1F3B66;--t1:#F1F5F9;--t2:#CBD5E1;--t3:#8FA3C4;
  --ac:#D5B56E;--ac-hov:#E3C87F;--ab:#2B2309;--pb:#1D3866;--ok:#059669;--dk:#DC2626;--warn:#D97706;--sb-track:#0A1930;--sb-thumb:#7A6535;}}
*{{box-sizing:border-box;margin:0;padding:0;font-family:'Plus Jakarta Sans',system-ui,-apple-system,'Segoe UI',Roboto,'Helvetica Neue',Arial,sans-serif;}}
body{{background:var(--bg);overflow:hidden;}}
table{{width:100%;border-collapse:collapse;table-layout:fixed;}}
th{{background:var(--sa);color:var(--t3);padding:9px 4px;text-align:center;
    font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.5px;
    border:1px solid var(--bd);}}
td{{border:1px solid var(--bd);height:86px;vertical-align:top;padding:7px 6px;
    background:var(--bg);transition:background .15s;cursor:pointer;}}
td:hover:not(.empty){{background:var(--sa);}}
td:focus-visible{{outline:3px solid var(--ac);outline-offset:-3px;}}
td.empty{{background:var(--sa);opacity:.45;cursor:default;}}
td.today{{background:var(--bg);box-shadow:inset 0 0 0 2px var(--ac);}}
td.has-ev{{box-shadow:inset 0 3px 0 0 var(--ok);}}
td.today.has-ev{{box-shadow:inset 0 0 0 2px var(--ac);}}
.num{{font-size:12px;font-weight:700;color:var(--t1);display:block;margin-bottom:3px;}}
td.today .num{{color:var(--ac);}}
.pill{{background:var(--pb);color:var(--ac-hov);border-left:2px solid var(--ac);border-radius:3px;padding:2px 5px;
       font-size:10px;font-weight:600;margin-top:2px;white-space:nowrap;
       overflow:hidden;text-overflow:ellipsis;}}
.more{{font-size:10px;color:var(--t3);padding:1px 5px;margin-top:1px;}}
</style></head><body>
<table><thead><tr>{hdr}</tr></thead><tbody>{rows}</tbody></table>
<script>
var currentMonth = {bulan}, currentYear = {tahun};
function getActiveTheme(){{
  try{{
    var s = window.parent.localStorage.getItem('jk-theme');
    return (s === 'dark' || s === 'light') ? s : 'light';
  }}catch(e){{return 'light';}}
}}
function syncTheme(){{document.body.className=getActiveTheme()==='dark'?'dark':'';}}
syncTheme();setInterval(syncTheme,200);
document.querySelectorAll('td[data-day]').forEach(function(td){{
  function buka(){{pushToStreamlit({{action:'open_day',tanggal:dateStr(parseInt(td.getAttribute('data-day')))}});}}
  td.addEventListener('click',buka);
  td.addEventListener('keydown',function(e){{if(e.key==='Enter'||e.key===' '){{e.preventDefault();buka();}}}});
}});
function padZ(n){{return n<10?'0'+n:String(n);}}
function dateStr(d){{return currentYear+'-'+padZ(currentMonth)+'-'+padZ(d);}}
function pushToStreamlit(action){{
  try{{window.parent.postMessage({{calAction:action}},'*');}}catch(e){{}}
}}
</script>
</body></html>"""


# ── Sidebar ───────────────────────────────────────────────────────────────────
try:
    auto_restore_msg = auto_restore_if_needed()
    if auto_restore_msg:
        st.session_state["auto_restore_msg"] = auto_restore_msg
except Exception:
    st.session_state["backup_warn"] = "Pemulihan otomatis data gagal. Backup lama tidak diubah; periksa folder backups."
try:
    ensure_daily_backup()
except Exception:
    st.session_state["backup_warn"] = "Backup ZIP harian gagal dibuat. Periksa ruang penyimpanan folder backups."

with st.sidebar:
    logo_img = (
        f'<img alt="Logo Badan Komunikasi Pemerintah" src="data:{LOGO_MIME};base64,{LOGO_B64}" style="width:78px;height:78px;object-fit:contain;flex-shrink:0;"/>'
        if LOGO_B64 else
        '<div data-js-icon="building" style="width:78px;height:78px;border-radius:14px;background:var(--surface-alt);border:1px solid var(--border);color:var(--theme-accent);display:flex;align-items:center;justify-content:center;flex-shrink:0;"></div>'
    )
    st.markdown(f"""
    <div style="padding:0 2px 18px 2px;margin-top:0;">
      <div style="display:flex;align-items:center;gap:10px;">
        {logo_img}
        <div style="line-height:1.22;">
          <div style="font-weight:800;font-size:16px;letter-spacing:-0.02em;white-space:nowrap;color:var(--txt1);">Badan Komunikasi</div>
          <div style="font-weight:800;font-size:16px;letter-spacing:-0.02em;white-space:nowrap;color:var(--txt1);">Pemerintah</div>
          <div style="font-weight:700;font-size:10.5px;letter-spacing:0.04em;white-space:nowrap;text-transform:uppercase;color:var(--theme-accent);margin-top:4px;">Republik Indonesia</div>
        </div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<div style="font-size:11px;font-weight:700;letter-spacing:.09em;text-transform:uppercase;color:var(--txt3);margin:0 2px 8px;">Navigasi</div>', unsafe_allow_html=True)

    page = st.radio("Menu Navigasi", ["Dashboard", "Input Agenda", "Semua Record"], label_visibility="collapsed")

    st.markdown("<div style='height:1px;background:var(--border);margin:14px 0'></div>", unsafe_allow_html=True)

    df_side = get_df()
    total_s = len(df_side)
    bln_s = len(df_side[(df_side["tanggal"].dt.month == date.today().month) & (df_side["tanggal"].dt.year == date.today().year)]) if total_s else 0

    st.markdown(f"""
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;padding:0 2px;">
      <div style="background:var(--surface-alt);border:1px solid var(--border);border-radius:var(--r);padding:12px;text-align:center;">
        <div style="font-size:22px;font-weight:700;color:var(--theme-accent);">{total_s}</div>
        <div style="font-size:11px;color:var(--txt3);margin-top:2px;">Total</div>
      </div>
      <div style="background:var(--surface-alt);border:1px solid var(--border);border-radius:var(--r);padding:12px;text-align:center;">
        <div style="font-size:22px;font-weight:700;color:var(--success);">{bln_s}</div>
        <div style="font-size:11px;color:var(--txt3);margin-top:2px;">Bulan ini</div>
      </div>
    </div>
    <div style="margin-top:16px;padding:0 2px;">
      <div style="font-size:11px;color:var(--txt3);font-weight:600;letter-spacing:.5px;text-transform:uppercase;margin-bottom:4px;">Hari ini</div>
      <div style="font-size:13px;color:var(--txt2);">{fmt_tgl_id(date.today())}</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<div style='height:1px;background:var(--border);margin:16px 0 12px'></div>", unsafe_allow_html=True)
    with st.expander("Backup & Restore"):
        st.caption("Backup otomatis dibuat setiap hari di folder backups dan diperbarui setiap data berubah. Jika data utama rusak/hilang, sistem otomatis memulihkan backup terbaru. Simpan salinannya juga di luar laptop.")
        if st.session_state.get("auto_restore_msg"):
            st.success(st.session_state["auto_restore_msg"])
            if st.button("Tutup pemberitahuan", key="dismiss_auto_restore", use_container_width=True):
                st.session_state.pop("auto_restore_msg", None)
                st.rerun()
        if st.session_state.get("backup_warn"):
            st.warning(st.session_state["backup_warn"])
        st.download_button(
            "⬇ Unduh Backup Sekarang",
            data=cached_backup_zip_bytes(backup_signature()),
            file_name=f"Jurnal-Agenda-Backup-{datetime.now():%Y-%m-%d-%H%M%S}.zip",
            mime="application/zip",
            use_container_width=True,
            key="download_backup",
        )
        restore_gen = int(st.session_state.get("restore_gen", 0))
        restore_file = st.file_uploader(
            "Pilih file backup ZIP",
            type=["zip"],
            key=f"restore_zip_{restore_gen}",
        )
        restore_confirm = st.checkbox(
            "Saya paham data saat ini akan diganti",
            key=f"restore_confirm_{restore_gen}",
        )
        if st.button(
            "Pulihkan Data",
            disabled=not restore_file or not restore_confirm,
            use_container_width=True,
            key="restore_backup",
        ):
            try:
                total_records, total_files, safety_name, total_hilang = restore_backup_zip(restore_file)
            except Exception as exc:
                pesan = str(exc) if isinstance(exc, ValueError) else "File ZIP tidak valid atau bukan file backup Jurnal Agenda."
                st.error(f"Restore gagal: {pesan}")
            else:
                for kunci in ("day_modal", "dlg_confirm_delete", "dlg_draft", "expanded_rec_id", "rec_confirm_delete", "input_draft", "edit_draft", "last_saved_id", "auto_restore_msg"):
                    st.session_state.pop(kunci, None)
                st.session_state["input_gen"] = int(st.session_state.get("input_gen", 0)) + 1
                st.session_state["dlg_gen"] = int(st.session_state.get("dlg_gen", 0)) + 1
                st.session_state["restore_gen"] = restore_gen + 1
                st.session_state["crud_notif"] = {
                    "type": "update",
                    "title": "Restore Berhasil",
                    "msg": f"{total_records} agenda dan {total_files} file dipulihkan. Backup pengaman: {safety_name}" + (f" Perhatian: {total_hilang} lampiran tidak ada di file backup." if total_hilang else ""),
                }
                st.rerun()


if page != "Dashboard":
    clear_day_modal()


# ═══════════════════════════════════════════════════════════════════════════════
# PAGE 1 — Dashboard
# ═══════════════════════════════════════════════════════════════════════════════
if st.session_state.get("oversize_msg"):
    oversize_dialog()


if page == "Dashboard":
    process_calendar_action()
    if st.session_state.get("day_modal") and not st.session_state.get("oversize_msg"):
        day_modal_dialog()
    st.iframe("""
<!DOCTYPE html><html><head><meta charset="utf-8"></head><body>
<script>
(function() {
  try {
    if (window.frameElement) {
      window.frameElement.style.setProperty('display', 'none', 'important');
      var elWrap = window.frameElement.closest('[data-testid="stElementContainer"]');
      if (elWrap) elWrap.style.setProperty('display', 'none', 'important');
    }
  } catch(e) {}
  var topWin = window.parent;
  if (topWin.__calHandler) topWin.removeEventListener('message', topWin.__calHandler);
  topWin.__calHandler = function(e) {
    var a = e.data && e.data.calAction;
    if (!a || a.action !== 'open_day') return;
    var frames = topWin.document.querySelectorAll('iframe');
    var dikenal = false;
    frames.forEach(function(fr) { if (fr.contentWindow === e.source) dikenal = true; });
    if (!dikenal) return;
    try {
      topWin.history.pushState(null, '', '/?cal=' + encodeURIComponent(JSON.stringify(a)));
    } catch(err) { return; }
    topWin.dispatchEvent(new PopStateEvent('popstate'));
  };
  topWin.addEventListener('message', topWin.__calHandler);
})();
</script>
</body></html>
""", height=1)

    st.markdown("""
    <div style="margin:50px 0 20px;">
      <h1 style="margin:0 0 5px;">Dashboard</h1>
      <p style="color:var(--txt2);margin:0;font-size:14px;">Ringkasan agenda dan kalender interaktif.</p>
    </div>""", unsafe_allow_html=True)

    df = get_df()
    today = date.today()
    total_all = len(df)
    total_bln = len(df[(df["tanggal"].dt.month == today.month) & (df["tanggal"].dt.year == today.year)]) if total_all else 0
    total_mgg = 0
    total_file = 0
    if total_all:
        ws = today - pd.Timedelta(days=today.weekday())
        we = ws + pd.Timedelta(days=6)
        total_mgg = len(df[(df["tanggal"].dt.date >= ws) & (df["tanggal"].dt.date <= we)])
        total_file = sum(
            1 for files in df["files"] for fn in (files if isinstance(files, list) else [])
            if os.path.isfile(os.path.join(UPLOAD_DIR, _safe_filename(fn)))
        )

    METRICS = [
        ("Total Agenda", total_all, "var(--theme-accent)", "clipboard"),
        ("Bulan Ini", total_bln, "var(--success)", "calendar"),
        ("Minggu Ini", total_mgg, "var(--warn)", "clock"),
        ("File Terlampir", total_file, "var(--theme-accent)", "paperclip"),
    ]
    cols = st.columns(4, gap="medium")
    for col, (label, val, color, ico_name) in zip(cols, METRICS):
        with col:
            st.markdown(f"""
            <div style="background:var(--surface);border:1px solid var(--border);border-radius:var(--rl);padding:18px 20px;box-shadow:var(--sh);">
              <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:12px;">
                <span style="font-size:12px;font-weight:600;color:var(--txt3);text-transform:uppercase;letter-spacing:.5px;">{label}</span>
                <span data-js-icon="{ico_name}" style="color:{color};display:flex;align-items:center;"></span>
              </div>
              <div style="font-size:30px;font-weight:700;color:{color};line-height:1;">{val}</div>
            </div>""", unsafe_allow_html=True)

    st.markdown("<div style='height:24px'></div>", unsafe_allow_html=True)

    col_h, col_pr, col_m, col_y = st.columns([2.5, 1.0, .8, .8])
    with col_h:
        st.markdown('<h2 style="margin:4px 0 0;">Kalender Agenda</h2>', unsafe_allow_html=True)
    with col_m:
        st.markdown("<div style='height:4px'></div>", unsafe_allow_html=True)
        bulan = st.selectbox("Bulan", range(1, 13), index=today.month - 1, format_func=lambda x: NAMA_BULAN_ID[x], label_visibility="collapsed")
    with col_y:
        st.markdown("<div style='height:4px'></div>", unsafe_allow_html=True)
        tahun_data = [int(y) for y in df["tanggal"].dt.year.dropna().unique()] if total_all else []
        tahun_min = min([today.year - 2] + tahun_data)
        tahun_max = max([today.year + 2] + tahun_data)
        pilihan_tahun = list(range(tahun_min, tahun_max + 1))
        tahun = st.selectbox("Tahun", pilihan_tahun, index=pilihan_tahun.index(today.year), label_visibility="collapsed")
    with col_pr:
        st.markdown("<div style='height:4px'></div>", unsafe_allow_html=True)
        rek = [r for r in load_data() if str(r.get("tanggal", ""))[:10].startswith(f"{tahun}-{bulan:02d}")]
        unduh_kegiatan_bulanan(tahun, bulan, rek)

    df = get_df()
    ev_map: dict = {}
    if len(df):
        fil = df[(df["tanggal"].dt.month == bulan) & (df["tanggal"].dt.year == tahun)]
        for _, row in fil.iterrows():
            ev_map.setdefault(row["tanggal"].day, []).append(row["judul"])

    n_weeks = len(calendar.monthcalendar(tahun, bulan))
    cal_h = 34 + n_weeks * 86
    cal_html = build_calendar_html(tahun, bulan, ev_map)

    st.markdown(
        f'<div style="background:var(--surface);border:1px solid var(--border);border-bottom:none;border-radius:var(--rl) var(--rl) 0 0;padding:14px 20px;display:flex;align-items:center;justify-content:space-between;box-shadow:var(--sh);">'
        f'<span style="font-weight:700;font-size:15px;color:var(--txt1);">{NAMA_BULAN_ID[bulan]} {tahun}</span>'
        f'<span style="font-size:12px;color:var(--txt3);">Klik tanggal untuk melihat atau menambah agenda</span>'
        f'</div>',
        unsafe_allow_html=True,
    )
    st.iframe(cal_html, height=cal_h + 8)

    st.markdown("""
    <div style="margin-top:10px;padding:10px 14px;background:var(--surface);border:1px solid var(--border);border-radius:var(--r);font-size:12px;color:var(--txt2);display:flex;align-items:center;gap:8px;">
      <span data-js-icon="info" style="display:flex;align-items:center;flex-shrink:0;"></span>
      <span>Perubahan dari kalender langsung tersimpan permanen.</span>
    </div>""", unsafe_allow_html=True)

    df = get_df()
    if len(df):
        fil2 = df[(df["tanggal"].dt.month == bulan) & (df["tanggal"].dt.year == tahun)].sort_values("tanggal", ascending=False)
        if len(fil2):
            st.markdown(f'<h2 style="margin:24px 0 14px;">Agenda {NAMA_BULAN_ID[bulan]} {tahun}</h2>', unsafe_allow_html=True)
            for idx_m, (_, row) in enumerate(fil2.iterrows()):
                rid_m = int(row["id"])
                files = row.get("files", [])
                if isinstance(files, str):
                    files = [files] if files else []
                file_badges = "".join(
                    f'<span title="{html.escape(fn, quote=True)}" style="display:inline-flex;align-items:center;gap:4px;max-width:100%;background:var(--accent-bg);color:var(--theme-accent);border:1px solid var(--accent-s);border-radius:6px;padding:3px 9px;font-size:11px;font-weight:600;margin-right:6px;margin-top:4px;"><span data-js-icon="paperclip"></span><span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">{html.escape(fn)}</span></span>'
                    for fn in files
                )
                desc = html.escape(row["deskripsi"][:180] + ("..." if len(str(row["deskripsi"])) > 180 else "")) if row["deskripsi"] else ""
                st.markdown(f"""
                <div style="background:var(--surface);border:1px solid var(--border);border-left:3.5px solid var(--theme-accent);border-radius:11px;padding:16px 20px;margin-bottom:10px;box-shadow:var(--sh-card);">
                  <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:6px;">
                    <span style="display:inline-block;background:var(--accent-bg);color:var(--theme-accent);font-size:11px;font-weight:700;padding:3px 10px;border-radius:999px;">{fmt_tgl_id(row['tanggal'])}</span>
                    {f'<span style="font-size:11px;color:var(--txt3);font-weight:600;">{len(files)} file</span>' if files else ''}
                  </div>
                  <div style="font-size:15px;font-weight:700;color:var(--txt1);margin-bottom:4px;overflow-wrap:anywhere;">{html.escape(str(row['judul']))}</div>
                  {"<div style='font-size:13px;color:var(--txt2);line-height:1.6;margin-bottom:6px;overflow-wrap:anywhere;word-break:break-word;'>" + desc + "</div>" if desc else ""}
                  {file_badges}
                </div>""", unsafe_allow_html=True)
        else:
            st.info(f"Belum ada agenda di {NAMA_BULAN_ID[bulan]} {tahun}.")
    else:
        st.info("Belum ada agenda. Tambahkan melalui menu Input Agenda atau klik tanggal pada kalender.")


# ═══════════════════════════════════════════════════════════════════════════════
# PAGE 2 — Input Agenda
# ═══════════════════════════════════════════════════════════════════════════════
elif page == "Input Agenda":
    st.markdown("""
    <div style="margin:50px 0 20px;">
      <h1 style="margin:0 0 5px;">Input Agenda</h1>
      <p style="color:var(--txt2);margin:0;font-size:14px;">Catat agenda baru beserta file pendukungnya.</p>
    </div>""", unsafe_allow_html=True)
    input_gen = int(st.session_state.get("input_gen", 0))
    input_draft = st.session_state.get("input_draft") or {}
    if st.session_state.get("input_warn"):
        st.warning(st.session_state.pop("input_warn"))
    with st.form("form_agenda", clear_on_submit=True):
        st.markdown('<span class="jk-input-form"></span>', unsafe_allow_html=True)
        col1, col2 = st.columns([1, 1], gap="large")
        with col1:
            st.markdown('<div class="jk-input-section jk-input-detail"><span class="jk-input-section-num">01</span><div><div class="jk-input-section-title">Detail Agenda</div><div class="jk-input-section-desc">Tanggal dan judul kegiatan.</div></div></div>', unsafe_allow_html=True)
            tgl = st.date_input("Tanggal Agenda", value=input_draft.get("tanggal", date.today()), format="DD/MM/YYYY", min_value=date(2000, 1, 1), max_value=date(2100, 12, 31), key=f"input_tgl_{input_gen}")
            st.markdown(f'<div class="jk-tgl-caption" style="font-size:12px;color:var(--txt3);margin-top:-8px;">{fmt_tgl_id(tgl)}</div>', unsafe_allow_html=True)
            judul = st.text_input("Judul Agenda", value=input_draft.get("judul", ""), placeholder="Contoh: Rapat Koordinasi Pimpinan", key=f"input_judul_{input_gen}")
        with col2:
            st.markdown('<div class="jk-input-section jk-input-upload"><span class="jk-input-section-num">02</span><div><div class="jk-input-section-title">File Pendukung</div><div class="jk-input-section-desc">Lampirkan dokumen, foto, atau file lainnya.</div></div></div>', unsafe_allow_html=True)
            uploaded_files = st.file_uploader("File Pendukung", accept_multiple_files=True, label_visibility="collapsed", key=f"input_files_{input_gen}")
            st.markdown('<div class="jk-input-helper">Semua format &middot; bisa lebih dari 1 file &middot; maks 5 MB per file</div>', unsafe_allow_html=True)

        st.markdown('<div class="jk-input-section"><span class="jk-input-section-num">03</span><div><div class="jk-input-section-title">Catatan Agenda</div><div class="jk-input-section-desc">Tulis hasil, keputusan, atau keterangan penting kegiatan.</div></div></div>', unsafe_allow_html=True)
        deskripsi = st.text_area("Deskripsi / Catatan", value=input_draft.get("deskripsi", ""), placeholder="Tulis atau paste catatan lengkap di sini...", height=200, key=f"input_desc_{input_gen}")
        c_hint, c_sub = st.columns([1.7, 1], gap="large")
        with c_hint:
            st.markdown('<div class="jk-input-footer-hint">Judul wajib diisi. File yang dipilih akan tersimpan bersama agenda.</div>', unsafe_allow_html=True)
        with c_sub:
            submitted = st.form_submit_button("Simpan Agenda", use_container_width=True)

    if submitted:
        upload_msg = validate_uploads(uploaded_files)
        too_big = [upload_msg] if upload_msg else []
        if too_big or not judul.strip():
            st.session_state["input_draft"] = {"tanggal": tgl, "judul": judul, "deskripsi": deskripsi}
            st.session_state["input_gen"] = input_gen + 1
            if too_big:
                st.session_state["oversize_msg"] = " ".join(too_big)
            else:
                st.session_state["input_warn"] = "Judul agenda tidak boleh kosong."
            st.rerun()
        else:
            saved_files = [save_uploaded_file(uf) for uf in (uploaded_files or [])]

            records = load_data()
            new_id = new_record_id(records)
            records.append({
                "id": new_id,
                "tanggal": str(tgl),
                "judul": judul.strip(),
                "deskripsi": deskripsi.strip(),
                "files": saved_files,
                "dibuat": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            })
            save_data(records)
            file_info = f" ({len(saved_files)} file terlampir)" if saved_files else ""
            st.session_state["crud_notif"] = {
                "type": "create",
                "title": "Agenda Ditambahkan",
                "msg": f'"{judul.strip()}"{file_info} telah disimpan.',
            }
            st.session_state.pop("input_draft", None)
            st.session_state["input_gen"] = input_gen + 1
            st.session_state["last_saved_id"] = new_id
            st.rerun()

    last_id = st.session_state.get("last_saved_id")
    if last_id:
        last_rec = next((r for r in load_data() if int(r.get("id") or 0) == int(last_id)), None)
        if last_rec and last_rec.get("files"):
            st.markdown('<div style="font-size:14px;font-weight:700;color:var(--txt1);margin:20px 0 10px;">File Lampiran</div>', unsafe_allow_html=True)
            for fidx, fn in enumerate(last_rec["files"]):
                file_tag(fn, fn)
            _, c_incls, _ = st.columns([2, 1.2, 2])
            with c_incls:
                if st.button("Tutup", key="inpv_close", use_container_width=True):
                    st.session_state.pop("last_saved_id", None)
                    st.rerun()


# ═══════════════════════════════════════════════════════════════════════════════
# PAGE 3 — Semua Record
# ═══════════════════════════════════════════════════════════════════════════════
elif page == "Semua Record":
    st.markdown("""
    <div style="margin:50px 0 20px;">
      <h1 style="margin:0 0 5px;">Semua Record</h1>
      <p style="color:var(--txt2);margin:0;font-size:14px;">Cari, urutkan, lihat, dan edit seluruh catatan agenda.</p>
    </div>""", unsafe_allow_html=True)

    df = get_df()

    if df.empty:
        st.markdown("""
        <div style="background:var(--surface);border:1px solid var(--border);border-radius:var(--rl);padding:60px 40px;text-align:center;box-shadow:var(--sh);">
          <div data-js-icon="clipboard" style="color:var(--txt3);margin-bottom:12px;display:flex;justify-content:center;"></div>
          <div style="font-size:17px;font-weight:600;color:var(--txt1);margin-bottom:8px;">Belum ada agenda</div>
          <div style="font-size:13px;color:var(--txt3);">Tambahkan melalui menu Input Agenda.</div>
        </div>""", unsafe_allow_html=True)
    else:
        col_s, col_f = st.columns([3.2, 1], gap="medium")
        with col_s:
            st.markdown('<span class="jk-record-toolbar"></span><div style="font-size:11px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--txt3);margin-bottom:6px;">Pencarian</div>', unsafe_allow_html=True)
            search = st.text_input("Pencarian", placeholder="Cari judul atau isi catatan...", label_visibility="collapsed")
        with col_f:
            st.markdown('<div style="font-size:11px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--txt3);margin-bottom:6px;">Urutan</div>', unsafe_allow_html=True)
            sort_opt = st.selectbox("Urutan", ["Terbaru", "Terlama", "A–Z", "Z–A"], label_visibility="collapsed")

        filtered = df.copy()
        search = search.strip()
        if search:
            mask = (filtered["judul"].astype(str).str.contains(search, case=False, na=False, regex=False) | filtered["deskripsi"].astype(str).str.contains(search, case=False, na=False, regex=False) | filtered["files"].astype(str).str.contains(search, case=False, na=False, regex=False) | filtered["tanggal"].astype(str).str.contains(search, case=False, na=False, regex=False))
            filtered = filtered[mask]

        if sort_opt == "Terbaru":
            filtered = filtered.sort_values("tanggal", ascending=False)
        elif sort_opt == "Terlama":
            filtered = filtered.sort_values("tanggal", ascending=True)
        elif sort_opt == "A–Z":
            filtered = filtered.assign(_urut=filtered["judul"].astype(str).str.casefold()).sort_values("_urut", ascending=True).drop(columns=["_urut"])
        else:
            filtered = filtered.assign(_urut=filtered["judul"].astype(str).str.casefold()).sort_values("_urut", ascending=False).drop(columns=["_urut"])

        st.markdown(f'<div class="jk-record-count">{len(filtered)} agenda ditemukan</div>', unsafe_allow_html=True)
        if filtered.empty:
            st.info("Tidak ada agenda yang cocok dengan pencarian. Coba kata kunci lain atau kosongkan pencarian.")

        expanded_rec_id = st.session_state.get("expanded_rec_id")

        for idx, (_, row) in enumerate(filtered.iterrows()):
            target_id = int(row["id"])
            files = row.get("files", [])
            if isinstance(files, str):
                files = [files] if files else []
            is_confirm_del = (st.session_state.get("rec_confirm_delete") == target_id)

            info_file = f"  ·  {len(files)} file" if files else ""
            with st.expander(
                f"{_md_escape(row['judul'])}  ·  {fmt_tgl_id(row['tanggal'], singkat=True)}{info_file}",
                expanded=(target_id == expanded_rec_id or is_confirm_del),
            ):
                if is_confirm_del:
                    st.markdown('<span class="jk-card-danger-flag" style="display:none;"></span>', unsafe_allow_html=True)

                tab_view, tab_edit = st.tabs(["Lihat", "Edit"])

                with tab_view:
                    meta_items = [fmt_tgl_id(row["tanggal"])]
                    if row.get("dibuat"):
                        meta_items.append(f"Dibuat {fmt_dibuat_id(row['dibuat'])}")
                    meta_items.append(f"{len(files)} lampiran" if files else "Tanpa lampiran")
                    st.markdown(
                        '<div class="jk-record-meta">' + "".join(
                            f"<span>{html.escape(item)}</span>" for item in meta_items
                        ) + "</div>",
                        unsafe_allow_html=True,
                    )
                    st.markdown('<div class="jk-record-section-label">Catatan</div>', unsafe_allow_html=True)
                    if row["deskripsi"]:
                        st.markdown(
                            f'<div class="jk-record-note" tabindex="0" role="region" aria-label="Catatan agenda">{html.escape(str(row["deskripsi"]))}</div>',
                            unsafe_allow_html=True,
                        )
                    else:
                        st.markdown('<div class="jk-record-note-empty">Tidak ada catatan.</div>', unsafe_allow_html=True)
                    st.markdown('<div style="height:16px"></div>', unsafe_allow_html=True)
                    st.markdown('<div class="jk-record-section-label">File Terlampir</div>', unsafe_allow_html=True)
                    if files:
                        chips = []
                        for fn in files:
                            ada = os.path.isfile(os.path.join(UPLOAD_DIR, _safe_filename(fn)))
                            label = fn if ada else f"{fn} (tidak ditemukan)"
                            kelas = "jk-record-file" if ada else "jk-record-file jk-record-file-missing"
                            chips.append(
                                f'<span class="{kelas}" title="{html.escape(fn, quote=True)}">'
                                f'<span data-js-icon="paperclip"></span><span>{html.escape(label)}</span></span>'
                            )
                        st.markdown(
                            '<div class="jk-record-files">' + "".join(chips) + "</div>",
                            unsafe_allow_html=True,
                        )
                    else:
                        st.markdown('<div class="jk-record-note-empty">Tidak ada file terlampir.</div>', unsafe_allow_html=True)

                with tab_edit:
                    if files:
                        st.markdown('<div style="font-size:11px;color:var(--txt3);font-weight:600;text-transform:uppercase;letter-spacing:.4px;margin-bottom:6px;">File Saat Ini</div>', unsafe_allow_html=True)
                        for fidx, fn in enumerate(list(files)):
                            efc1, efc2 = st.columns([4, 1], vertical_alignment="center")
                            with efc1:
                                file_tag(fn, fn, full_width=True)
                            with efc2:
                                confirm_key = f"rec_confirm_file_{target_id}_{fidx}"
                                if st.session_state.get(confirm_key) == fn:
                                    if st.button("Ya, Hapus File", key=f"edelfile_yes_{target_id}_{idx}_{fidx}_{fn}", use_container_width=True):
                                        all_records = load_data()
                                        for rec in all_records:
                                            if int(rec.get("id") or 0) == target_id:
                                                rec["files"] = [x for x in (rec.get("files") or []) if x != fn]
                                                break
                                        save_data(all_records)
                                        delete_record_files([fn], all_records)
                                        st.session_state.pop(confirm_key, None)
                                        st.session_state["expanded_rec_id"] = target_id
                                        st.rerun()
                                    if st.button("Batal", key=f"edelfile_no_{target_id}_{idx}_{fidx}_{fn}", use_container_width=True):
                                        st.session_state.pop(confirm_key, None)
                                        st.session_state["expanded_rec_id"] = target_id
                                        st.rerun()
                                elif st.button("Hapus File", key=f"edelfile_{target_id}_{idx}_{fidx}_{fn}", use_container_width=True):
                                    st.session_state[confirm_key] = fn
                                    st.session_state["expanded_rec_id"] = target_id
                                    st.rerun()
                    edit_gen = int((st.session_state.get("edit_gen") or {}).get(str(target_id), 0))
                    edit_draft = (st.session_state.get("edit_draft") or {}).get(str(target_id)) or {}
                    with st.form(f"edit_{target_id}_{idx}"):
                        ec_tgl, ec_jdl = st.columns([1, 2], gap="medium")
                        with ec_tgl:
                            e_tgl = st.date_input("Tanggal Agenda", value=edit_draft.get("tanggal", row["tanggal"].date()), format="DD/MM/YYYY", min_value=date(2000, 1, 1), max_value=date(2100, 12, 31), key=f"etgl_{target_id}_{edit_gen}")
                            st.markdown(f'<div class="jk-tgl-caption" style="font-size:12px;color:var(--txt3);margin-top:-8px;">{fmt_tgl_id(e_tgl)}</div>', unsafe_allow_html=True)
                        with ec_jdl:
                            e_jdl = st.text_input("Judul Agenda", value=edit_draft.get("judul", row["judul"]), key=f"ejdl_{target_id}_{edit_gen}")
                        e_desc = st.text_area("Deskripsi / Catatan", value=edit_draft.get("deskripsi", row["deskripsi"] or ""), height=120, key=f"edsc_{target_id}_{edit_gen}")
                        e_newf = st.file_uploader("Tambah file baru (semua format, maks 5 MB per file)", accept_multiple_files=True, key=f"efl_{target_id}_{edit_gen}")
                        _, ec1, ec2, _ = st.columns([1.4, 1.6, 1.6, 1.4])
                        with ec1:
                            e_save = st.form_submit_button("Simpan Perubahan", use_container_width=True)
                        with ec2:
                            e_del = st.form_submit_button("Hapus Agenda", use_container_width=True)

                    if e_save:
                        upload_msg = validate_uploads(e_newf)
                        too_big = [upload_msg] if upload_msg else []
                        if too_big or not e_jdl.strip():
                            drafts = dict(st.session_state.get("edit_draft") or {})
                            drafts[str(target_id)] = {"tanggal": e_tgl, "judul": e_jdl, "deskripsi": e_desc}
                            st.session_state["edit_draft"] = drafts
                            gens = dict(st.session_state.get("edit_gen") or {})
                            gens[str(target_id)] = edit_gen + 1
                            st.session_state["edit_gen"] = gens
                            st.session_state["expanded_rec_id"] = target_id
                            if too_big:
                                st.session_state["oversize_msg"] = " ".join(too_big)
                            else:
                                st.warning("Judul agenda tidak boleh kosong.")
                            st.rerun()
                        else:
                            all_records = load_data()
                            if not any(int(rec.get("id") or 0) == target_id for rec in all_records):
                                st.error("Agenda sudah tidak ada. Muat ulang halaman lalu coba lagi.")
                                st.stop()
                            for rec in all_records:
                                if int(rec.get("id") or 0) == target_id:
                                    rec["tanggal"] = str(e_tgl)
                                    rec["judul"] = e_jdl.strip()
                                    rec["deskripsi"] = e_desc.strip()
                                    new_files = [save_uploaded_file(uf) for uf in (e_newf or [])]
                                    cur_files = rec.get("files", []) or []
                                    rec["files"] = cur_files + [s for s in new_files if s not in cur_files]
                                    break
                            save_data(all_records)
                            drafts = dict(st.session_state.get("edit_draft") or {})
                            drafts.pop(str(target_id), None)
                            st.session_state["edit_draft"] = drafts
                            st.session_state.pop("rec_confirm_delete", None)
                            st.session_state.pop("expanded_rec_id", None)
                            st.session_state["crud_notif"] = {
                                "type": "update",
                                "title": "Perubahan Disimpan",
                                "msg": f'Agenda "{e_jdl.strip()}" berhasil diperbarui.',
                            }
                            st.rerun()

                    if e_del:
                        st.session_state["rec_confirm_delete"] = target_id
                        st.session_state["expanded_rec_id"] = target_id
                        st.rerun()

                    if is_confirm_del:
                        st.markdown(
                            '<div style="margin-top:8px;padding:10px 14px;border-radius:8px;border:1px solid var(--danger-s);'
                            'background:var(--danger-bg);font-size:12.5px;font-weight:600;color:var(--danger);text-align:center;">'
                            'Yakin ingin menghapus agenda ini secara permanen?</div>',
                            unsafe_allow_html=True,
                        )
                        _, dc1, dc2, _ = st.columns([1.8, 1.3, 1.2, 1.8])
                        with dc1:
                            if st.button("Ya, Hapus", key=f"recconf_{target_id}_{idx}", use_container_width=True):
                                deleted_title = row["judul"]
                                remaining = [r for r in load_data() if int(r.get("id") or 0) != target_id]
                                save_data(remaining)
                                delete_record_files(row.get("files", []), remaining)
                                st.session_state.pop("rec_confirm_delete", None)
                                st.session_state.pop("expanded_rec_id", None)
                                st.session_state["crud_notif"] = {
                                    "type": "delete",
                                    "title": "Agenda Dihapus",
                                    "msg": f'Agenda "{deleted_title}" telah dihapus secara permanen.',
                                }
                                st.rerun()
                        with dc2:
                            if st.button("Batal", key=f"reccancel_{target_id}_{idx}", use_container_width=True):
                                st.session_state.pop("rec_confirm_delete", None)
                                st.rerun()