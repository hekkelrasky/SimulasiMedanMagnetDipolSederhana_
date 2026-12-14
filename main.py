""" 
PROYEK B04 — SIMULASI INTERAKTIF MEDAN MAGNET BUMI
Model Dipol dan Validasi IGRF

Anggota kelompok:
1. Christopher Alexander K
2. Ghaisan Naufal Arliansyah
3. Hekkel Rasky MF
4. Najib Ahmad Al-Ghifari

Dokumentasi ringkas:
- calculate_field(): model dipol sederhana berdasarkan lintang dan ketinggian.
- tilted_dipole(): model dipol miring menggunakan koefisien Gauss derajat satu.
- design_matrix(): matriks desain untuk estimasi linear koefisien Gauss.
- dipole_params(): parameter dipol yang diturunkan dari koefisien Gauss.
- CONTINENTS: koordinat garis pantai untuk konteks visualisasi geografis.

Aplikasi web dijalankan dengan `python main.py`, lalu dibuka melalui
http://127.0.0.1:5000. Dokumentasi lengkap tersedia pada README.md.
"""


import math
import csv
import os
import json
import re
import time
import unicodedata
import urllib.parse
import urllib.request
from datetime import datetime
from flask import Flask, request, jsonify, render_template_string, send_file
import numpy as np

app = Flask(__name__)

# ==========================================
# KONSTANTA FISIKA
# ==========================================
EARTH_RADIUS = 6371.0
EQUATOR_FIELD = 30.0
CSV_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "earth_magnetic_field_results.csv")

# ==========================================
# DATA GARIS PANTAI BENUA
# ==========================================
CONTINENTS = {
    "Indonesia_Sumatra_Java": [
        (95.3, 5.5), (99.0, 3.5), (104.5, -1.0), (106.0, -5.9),
        (106.8, -6.2), (110.4, -6.9), (114.4, -8.2), (114.5, -8.7),
        (110.0, -8.0), (105.5, -6.8), (102.0, -3.5), (98.0, 0.5), (95.3, 5.5)
    ],
    "Indonesia_Kalimantan": [
        (109.0, 1.5), (114.0, 4.3), (118.5, 4.2), (118.0, -1.0),
        (116.5, -3.8), (111.5, -3.2), (109.0, 1.5)
    ],
    "Indonesia_Sulawesi_Papua": [
        (119.5, -5.2), (122.5, -4.5), (125.0, 1.5), (120.0, 0.8),
        (119.5, -5.2), (float("nan"), float("nan")),
        (131.0, -1.0), (136.0, -2.0), (141.0, -2.6), (148.0, -6.5),
        (150.0, -10.2), (141.0, -8.5), (136.0, -5.0), (131.0, -1.0)
    ],
    "Australia": [
        (114.0, -22.0), (122.0, -18.0), (131.0, -12.0), (136.5, -12.5),
        (142.5, -11.0), (149.0, -20.5), (153.5, -28.0), (150.0, -37.5),
        (141.0, -38.0), (136.0, -35.0), (129.0, -32.0), (115.0, -34.0),
        (114.0, -22.0)
    ],
    "Eurasia": [
        (-9.5, 38.7), (-4.5, 48.4), (5.0, 53.5), (10.0, 54.5),
        (12.0, 58.0), (5.5, 60.5), (15.0, 68.0), (28.0, 71.0),
        (42.0, 67.0), (60.0, 69.5), (75.0, 72.0), (105.0, 77.0),
        (140.0, 73.0), (170.0, 66.0), (160.0, 55.0), (142.0, 53.0),
        (135.0, 44.0), (129.0, 35.0), (122.0, 40.0), (121.5, 31.0),
        (114.0, 22.3), (108.0, 21.5), (109.0, 12.0), (103.8, 1.3),
        (98.5, 8.0), (96.0, 16.5), (88.0, 22.0), (80.0, 13.0),
        (77.5, 8.1), (72.8, 19.0), (67.0, 25.0), (56.0, 26.5),
        (58.0, 21.0), (44.0, 13.0), (35.0, 28.0), (36.0, 36.5),
        (26.0, 40.5), (23.5, 38.0), (15.5, 38.0), (12.5, 41.8),
        (5.0, 43.3), (-5.5, 36.0), (-9.5, 38.7)
    ],
    "Japan_UK": [
        (130.5, 31.5), (135.5, 34.5), (140.0, 35.7), (141.5, 41.0),
        (145.0, 44.0), (140.0, 42.0), (137.0, 37.0), (130.5, 31.5),
        (float("nan"), float("nan")),
        (-5.5, 50.0), (1.5, 51.2), (-1.5, 55.0), (-5.0, 58.5),
        (-6.0, 55.0), (-5.5, 50.0)
    ],
    "Africa": [
        (-5.8, 35.8), (10.5, 37.0), (20.0, 32.5), (32.5, 31.2),
        (39.0, 21.5), (43.5, 11.8), (51.2, 11.8), (41.0, -2.0),
        (40.5, -15.0), (35.5, -24.0), (28.0, -33.0), (18.4, -34.4),
        (14.5, -22.5), (12.0, -6.0), (9.0, 4.0), (3.0, 6.4),
        (-8.0, 4.5), (-17.4, 14.7), (-13.0, 27.5), (-5.8, 35.8)
    ],
    "North_America": [
        (-168.0, 65.5), (-156.0, 71.3), (-135.0, 69.5), (-110.0, 68.0),
        (-85.0, 70.0), (-78.0, 62.0), (-64.0, 60.0), (-55.0, 52.0),
        (-65.0, 44.0), (-74.0, 40.7), (-80.2, 25.8), (-82.5, 28.0),
        (-90.0, 29.5), (-97.0, 26.0), (-96.0, 19.0), (-87.0, 21.5),
        (-84.0, 10.0), (-78.0, 8.5), (-92.0, 14.5), (-105.0, 20.0),
        (-112.0, 28.0), (-117.0, 32.5), (-122.4, 37.8), (-124.5, 48.0),
        (-136.0, 58.0), (-150.0, 60.5), (-165.0, 60.0), (-168.0, 65.5)
    ],
    "Greenland": [
        (-44.0, 60.0), (-22.0, 70.0), (-18.0, 77.0), (-35.0, 83.0),
        (-60.0, 81.5), (-72.0, 77.0), (-54.0, 70.0), (-51.0, 64.0),
        (-44.0, 60.0)
    ],
    "South_America": [
        (-78.0, 8.5), (-71.5, 11.5), (-61.0, 10.5), (-50.0, 1.5),
        (-35.0, -6.0), (-38.5, -13.0), (-43.2, -23.0), (-53.0, -33.5),
        (-62.0, -40.0), (-68.0, -54.5), (-74.0, -52.5), (-73.0, -41.0),
        (-71.5, -33.0), (-70.5, -18.5), (-81.0, -5.0), (-78.0, 2.0),
        (-78.0, 8.5)
    ],
    "Antarctica": [
        (-180.0, -76.0), (-120.0, -74.0), (-60.0, -65.0), (-55.0, -72.0),
        (0.0, -70.0), (60.0, -67.5), (120.0, -66.5), (170.0, -72.0),
        (180.0, -76.0)
    ]
}


# ==========================================
# PERHITUNGAN MEDAN MAGNET
# ==========================================
def calculate_field(latitude, altitude):
    lat_rad = math.radians(latitude)
    distance = EARTH_RADIUS + altitude
    factor = (EARTH_RADIUS / distance) ** 3
    horizontal = EQUATOR_FIELD * factor * math.cos(lat_rad)
    vertical = 2 * EQUATOR_FIELD * factor * math.sin(lat_rad)
    total = math.sqrt(horizontal ** 2 + vertical ** 2)
    inclination = math.degrees(math.atan2(vertical, horizontal))
    return horizontal, vertical, total, inclination


# Koefisien Gauss IGRF-13 (epoch 2020.0), derajat 1, satuan nT
IGRF13 = (-29404.8, -1450.9, 4652.5)   # g10, g11, h11


def tilted_dipole(lat, lon, alt, g10, g11, h11):
    """Model B: dipol miring (suku derajat-1 IGRF). Mengembalikan X,Y,Z (nT) dan turunannya."""
    th, la = np.radians(90.0 - np.asarray(lat, float)), np.radians(np.asarray(lon, float))
    f = (EARTH_RADIUS / (EARTH_RADIUS + alt)) ** 3
    s = g11 * np.cos(la) + h11 * np.sin(la)
    br = 2 * f * (g10 * np.cos(th) + s * np.sin(th))
    bt = f * (g10 * np.sin(th) - s * np.cos(th))
    bp = f * (g11 * np.sin(la) - h11 * np.cos(la))
    x, y, z = -bt, bp, -br
    h = np.hypot(x, y)
    return {"X": x, "Y": y, "Z": z, "H": h, "F": np.sqrt(h ** 2 + z ** 2),
            "I": np.degrees(np.arctan2(z, h)), "D": np.degrees(np.arctan2(y, x))}


def design_matrix(lat, lon):
    """Matriks desain regresi linear: [X; Y; Z] = A @ [g10, g11, h11] (ketinggian 0)."""
    th, la = np.radians(90.0 - lat), np.radians(lon)
    cx = np.column_stack([-np.sin(th), np.cos(th) * np.cos(la), np.cos(th) * np.sin(la)])
    cy = np.column_stack([np.zeros_like(th), np.sin(la), -np.cos(la)])
    cz = -2 * np.column_stack([np.cos(th), np.sin(th) * np.cos(la), np.sin(th) * np.sin(la)])
    return np.vstack([cx, cy, cz])


def dipole_params(g10, g11, h11):
    b0 = math.sqrt(g10 ** 2 + g11 ** 2 + h11 ** 2)
    tilt = math.degrees(math.acos(-g10 / b0))
    return {"B0_nT": b0, "tilt_deg": tilt, "pole_lat": 90 - tilt,
            "pole_lon": (math.degrees(math.atan2(h11, g11)) + 360) % 360 - 180}


def _clean_continents():
    """Convert NaN -> None so JSON is valid."""
    out = {}
    for name, coords in CONTINENTS.items():
        out[name] = [[None if isinstance(v, float) and math.isnan(v) else v for v in c]
                     for c in coords]
    return out


# ==========================================
# HTML TEMPLATE
# ==========================================
HTML_TEMPLATE = r"""
<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Simulasi Interaktif Medan Magnet Bumi: Model Dipol dan Validasi IGRF untuk Pelajar SMA dan Mahasiswa Fisika</title>

<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;1,6..72,400&display=swap" rel="stylesheet">
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>

<style>
:root {
  --paper: #EEEAE0;
  --paper-2: #E4DFD2;
  --ink: #1A1915;
  --ink-2: #5A564C;
  --rule: #CBC5B4;
  --rust: #B8420F;
  --teal: #2F5D62;
  --dark: #14130F;
  --serif: 'Newsreader', 'Iowan Old Style', Georgia, serif;
  --mono: 'IBM Plex Mono', ui-monospace, Menlo, Consolas, monospace;
}
* { box-sizing: border-box; margin: 0; }
body {
  background: var(--paper);
  color: var(--ink);
  font-family: var(--mono);
  font-size: 16px;
  line-height: 1.55;
  -webkit-font-smoothing: antialiased;
}
.hidden { display: none !important; }

.shell { display: grid; grid-template-columns: 430px minmax(0, 1fr); min-height: 100vh; }

/* ---------- left rail: the instrument ---------- */
.rail {
  border-right: 1px solid var(--ink);
  padding: 40px 34px 30px;
  display: flex; flex-direction: column; gap: 36px;
}
.eyebrow {
  font-size: 12.5px; text-transform: uppercase; letter-spacing: .14em; color: var(--ink-2);
}
h1 {
  font-family: var(--serif); font-weight: 400;
  font-size: 3.4rem; line-height: 1; letter-spacing: -.025em;
  margin-top: 14px;
}
h1 em { font-style: italic; color: var(--rust); }
.sub { margin-top: 14px; color: var(--ink-2); font-size: 14.5px; max-width: 36ch; }

.field {
  display: flex; align-items: baseline; gap: 10px;
  border-bottom: 1px solid var(--ink);
  padding: 12px 0 8px;
}
.field + .field { margin-top: 4px; }
.field label {
  flex: 0 0 128px; font-size: 13px; text-transform: uppercase; letter-spacing: .12em;
}
.field label small {
  display: block; text-transform: none; letter-spacing: 0; color: var(--ink-2); font-size: 12.5px;
}
.field input {
  flex: 1; min-width: 0; background: none; border: 0; outline: 0;
  font: 500 26px var(--mono); color: var(--ink); text-align: right;
  -moz-appearance: textfield;
}
.field input::-webkit-outer-spin-button,
.field input::-webkit-inner-spin-button { -webkit-appearance: none; margin: 0; }
.field .unit { width: 34px; font-size: 18px; color: var(--ink-2); }
.field:focus-within { border-bottom-color: var(--rust); box-shadow: 0 1px 0 var(--rust); }

.actions { display: flex; flex-direction: column; gap: 8px; margin-top: -10px; }
.actions .row { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
.btn {
  font: 500 14px var(--mono); text-transform: uppercase; letter-spacing: .08em;
  padding: 16px 12px; text-align: center; text-decoration: none; cursor: pointer;
  color: var(--ink); background: transparent; border: 1px solid var(--ink); border-radius: 0;
  transition: background .12s, color .12s;
}
.btn:hover { background: var(--ink); color: var(--paper); }
.btn-primary { background: var(--ink); color: var(--paper); padding: 19px 12px; font-size: 15px; }
.btn-primary:hover { background: var(--rust); border-color: var(--rust); }
.btn:focus-visible, .tab-btn:focus-visible, .tool:focus-visible { outline: 2px solid var(--rust); outline-offset: 2px; }
.msg { min-height: 20px; font-size: 14px; color: var(--teal); }
.msg.err { color: var(--rust); }

.total {
  font-family: var(--serif); font-weight: 400; font-size: 7rem; line-height: 1;
  letter-spacing: -.04em; margin: 8px 0 22px; font-variant-numeric: tabular-nums;
}
.total small { font: 400 22px var(--mono); letter-spacing: 0; color: var(--ink-2); margin-left: 8px; }
.ledger > div { display: flex; align-items: baseline; padding: 9px 0; font-size: 20px; }
.ledger dt {
  display: flex; flex: 1; align-items: baseline;
  font-size: 14px; text-transform: uppercase; letter-spacing: .12em;
}
.ledger dt::after { content: ""; flex: 1; margin: 0 10px; border-bottom: 1px dotted var(--ink-2); }
.ledger dd { font-weight: 500; font-variant-numeric: tabular-nums; }
.ledger dd i { font-style: normal; color: var(--ink-2); font-weight: 400; }
.where { margin-top: 18px; color: var(--ink-2); font-size: 14.5px; }

.colophon { margin-top: auto; color: var(--ink-2); font-size: 12.5px; border-top: 1px solid var(--rule); padding-top: 14px; }

/* ---------- right: the stage ---------- */
.stage { display: flex; flex-direction: column; min-width: 0; }
.tabs { display: flex; border-bottom: 1px solid var(--ink); }
.tab-btn {
  font: 500 15px var(--mono); text-transform: uppercase; letter-spacing: .1em;
  padding: 26px 36px; background: none; border: 0; border-right: 1px solid var(--ink);
  color: var(--ink); cursor: pointer; border-radius: 0;
}
.tab-btn:hover { background: var(--paper-2); }
.tab-btn.tab-active { background: var(--ink); color: var(--paper); }
.panel { flex: 1; padding: 40px 48px 48px; }

.toolbar { display: flex; flex-wrap: wrap; align-items: baseline; gap: 22px; margin-bottom: 16px; }
.tool {
  font: 500 14.5px var(--mono); text-transform: uppercase; letter-spacing: .08em;
  background: none; border: 0; padding: 3px 0; color: var(--ink); cursor: pointer;
  border-bottom: 1px solid var(--ink); border-radius: 0;
}
.tool:hover { color: var(--rust); border-bottom-color: var(--rust); }
#three-status { margin-left: auto; color: var(--ink-2); font-size: 14px; }
#three-container { width: 100%; height: clamp(620px, 82vh, 940px); background: transparent; }
#three-container canvas { display: block; }

/* rail tetap terlihat, seleksi teks, tab model vs nyata */
.rail { position: sticky; top: 0; height: 100vh; overflow-y: auto; }
::selection { background: var(--rust); color: var(--paper); }
.reality { max-width: 1040px; font-size: 17px; }
.reasons { list-style: none; padding: 0; margin: 18px 0 30px; border-top: 1px solid var(--ink); }
.reasons li { padding: 12px 0; border-bottom: 1px solid var(--rule); }
.reality a { color: var(--rust); }
.cmp { width: 100%; border-collapse: collapse; margin-top: 16px; font-variant-numeric: tabular-nums; }
.cmp th { font: 400 13.5px var(--mono); text-transform: uppercase; letter-spacing: .12em; color: var(--ink-2); text-align: right; padding: 8px 0; border-bottom: 1px solid var(--ink); }
.cmp td { text-align: right; padding: 14px 0; border-bottom: 1px solid var(--rule); font-weight: 500; font-size: 20px; }
.cmp td:first-child, .cmp th:first-child { text-align: left; font-weight: 400; color: var(--ink-2); }
.cmp input { width: 150px; font: 500 20px var(--mono); text-align: right; background: none; border: 0; border-bottom: 1px solid var(--ink); color: var(--ink); outline: 0; -moz-appearance: textfield; }
.cmp input:focus { border-bottom-color: var(--rust); }
.cmp-note { margin-top: 18px; max-width: 70ch; }

/* sliders */
.range {
  -webkit-appearance: none; appearance: none; width: 100%; height: 20px;
  background: transparent; margin: 8px 0 6px; cursor: pointer;
}
.range::-webkit-slider-runnable-track { height: 1px; background: var(--ink-2); }
.range::-webkit-slider-thumb {
  -webkit-appearance: none; width: 12px; height: 12px; margin-top: -6px;
  background: var(--rust); border: 0; border-radius: 0; transform: rotate(45deg);
}
.range::-moz-range-track { height: 1px; background: var(--ink-2); }
.range::-moz-range-thumb { width: 12px; height: 12px; background: var(--rust); border: 0; border-radius: 0; }
.range + .field { margin-top: 10px; }

/* 2D tab: two charts */
figure { margin: 0; }
.figcap {
  font-family: var(--serif); font-style: italic; font-size: 1.35rem; line-height: 1.35;
  color: var(--ink-2); max-width: 56ch; min-height: 2.8em; margin-bottom: 14px;
}
.charts { display: grid; grid-template-columns: 1fr 1fr; gap: 44px; }
.chartwrap { position: relative; height: clamp(460px, 74vh, 760px); }

/* Explained tab */
.explain { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.1fr); gap: 56px; align-items: start; }
#dip-svg { width: 100%; height: auto; display: block; }
#dip-svg text { font-family: var(--mono); font-size: 15px; fill: var(--ink); }
#dip-svg .mut { fill: var(--ink-2); font-size: 13.5px; }
.dip-note { margin-top: 16px; max-width: 56ch; font-family: var(--serif); font-size: 1.35rem; line-height: 1.4; }
.eq { font-family: var(--mono); font-variant-numeric: tabular-nums; }
.dip-eq { margin-top: 14px; padding-top: 10px; border-top: 1px solid var(--ink); font-size: 16px; overflow-wrap: anywhere; }
.steps { list-style: none; padding: 0; margin: 14px 0 0; border-top: 1px solid var(--ink); }
.steps li { padding: 18px 0; border-bottom: 1px solid var(--rule); }
.step-name { display: block; font-size: 13px; text-transform: uppercase; letter-spacing: .12em; color: var(--ink-2); }
.steps .eq { display: block; margin: 8px 0 6px; font-size: 16.5px; font-weight: 500; overflow-wrap: anywhere; }
.why { display: block; font-family: var(--serif); font-style: italic; font-size: 1.28rem; line-height: 1.38; color: var(--ink-2); }
.consts { margin-top: 16px; font-size: 14px; color: var(--ink-2); }

@media (max-width: 900px) {
  .shell { grid-template-columns: 1fr; }
  .rail { border-right: 0; border-bottom: 1px solid var(--ink); padding: 28px 20px; }
  .panel { padding: 22px 18px 28px; }
  .tab-btn { flex: 1; padding: 16px 10px; }
  #three-container { height: 560px; }
  .total { font-size: 5rem; }
  .charts, .explain { grid-template-columns: 1fr; gap: 28px; }
  .field input { font-size: 22px; }
  .panel { padding: 26px 18px 30px; }
  .rail { position: static; height: auto; overflow: visible; }
}

/* ---------- penyegaran tampilan ---------- */
:root { --gold: #C9A227; --card: #F6F3EA; }
body { background: linear-gradient(180deg, var(--paper) 0%, #E9E4D6 100%) fixed; }
.rail { background: rgba(246,243,234,.55); }
h1 em { background: linear-gradient(90deg, var(--rust), var(--gold)); -webkit-background-clip: text; background-clip: text; color: transparent; }
.tabs { position: sticky; top: 0; z-index: 5; background: var(--paper); overflow-x: auto; }
.tab-btn { white-space: nowrap; position: relative; }
.tab-btn.tab-active::after { content: ""; position: absolute; left: 0; right: 0; bottom: -1px; height: 3px; background: var(--rust); }
.panel:not(.hidden) { animation: rise .35s ease both; }
@keyframes rise { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: none; } }
.btn { transition: background .12s, color .12s, transform .12s; }
.btn:active { transform: translateY(1px); }
.chartwrap, #three-container { background: var(--card); border: 1px solid var(--rule); padding: 10px; }

/* ---------- tab teori ---------- */
.theory { max-width: 980px; }
.theory h2 { font-family: var(--serif); font-weight: 400; font-size: 2rem; letter-spacing: -.02em; margin: 6px 0 6px; }
.theory h2 em { color: var(--rust); }
.theory .lead { font-family: var(--serif); font-size: 1.2rem; line-height: 1.45; color: var(--ink-2); max-width: 62ch; margin-bottom: 26px; }
.t-grid { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 28px; align-items: start; }
.t-card { background: var(--card); border: 1px solid var(--ink); padding: 22px 24px 20px; }
.t-card + .t-card { margin-top: 0; }
.t-card h3 { font-size: 10.5px; text-transform: uppercase; letter-spacing: .14em; color: var(--ink-2); font-weight: 500; margin-bottom: 10px; }
.t-card p { font-family: var(--serif); font-size: 1.06rem; line-height: 1.5; margin-bottom: 10px; }
.t-card ul { padding-left: 18px; font-family: var(--serif); font-size: 1.04rem; line-height: 1.45; }
.t-card li { margin-bottom: 6px; }
.t-src { display: inline-block; margin-top: 4px; font-size: 10.5px; text-transform: uppercase; letter-spacing: .1em; color: var(--teal); }
.t-full { margin-top: 28px; }
.eqbox { margin: 12px 0; padding: 12px 14px; border-left: 3px solid var(--rust); background: var(--paper-2); font-size: 12.5px; overflow-wrap: anywhere; }
.eqbox b { color: var(--rust); font-weight: 500; }
.coef { width: 100%; border-collapse: collapse; margin: 10px 0 4px; font-variant-numeric: tabular-nums; }
.coef th { font: 400 10.5px var(--mono); text-transform: uppercase; letter-spacing: .1em; color: var(--ink-2); text-align: right; padding: 6px 0; border-bottom: 1px solid var(--ink); }
.coef td { text-align: right; padding: 7px 0; border-bottom: 1px solid var(--rule); }
.coef th:first-child, .coef td:first-child { text-align: left; }
#theory-svg { width: 100%; height: auto; display: block; }
.t-cap { font-family: var(--serif); font-style: italic; color: var(--ink-2); font-size: 1rem; margin-top: 8px; }
.t-refs { margin-top: 28px; padding-top: 14px; border-top: 1px solid var(--ink); font-size: 11.5px; color: var(--ink-2); }
.t-refs a { color: var(--rust); }
@media (max-width: 900px) { .t-grid { grid-template-columns: 1fr; } .theory h2 { font-size: 1.6rem; } }

/* ---------- halaman pengantar ---------- */
html { scroll-behavior: smooth; }
.intro { max-width: 1040px; margin: 0 auto; padding: 0 28px 60px; }
.intro-nav { position: sticky; top: 0; z-index: 10; display: flex; flex-wrap: wrap; align-items: center; gap: 6px 22px; padding: 12px 0; background: var(--paper); border-bottom: 1px solid var(--ink); font-size: 11px; text-transform: uppercase; letter-spacing: .1em; }
.intro-nav a { color: var(--ink); text-decoration: none; border-bottom: 1px solid transparent; }
.intro-nav a:hover { color: var(--rust); border-bottom-color: var(--rust); }
.intro-nav .eyebrow { margin-right: auto; }
.btn-sm { padding: 9px 14px; }
.hero { padding: 64px 0 48px; border-bottom: 1px solid var(--ink); }
.hero h1 { font-size: clamp(3rem, 8vw, 5.6rem); margin-top: 16px; }
.hero .lead { font-family: var(--serif); font-size: 1.35rem; line-height: 1.45; color: var(--ink-2); max-width: 52ch; margin: 22px 0 28px; }
.hero-actions { display: flex; flex-wrap: wrap; gap: 10px; }
.hero-actions .btn { padding: 16px 24px; }
.hero-note { margin-top: 18px; color: var(--ink-2); font-size: 11.5px; max-width: 70ch; }
.isec { padding: 44px 0 8px; scroll-margin-top: 64px; }
.isec > h2 { font-family: var(--serif); font-weight: 400; font-size: 2rem; letter-spacing: -.02em; margin: 6px 0 18px; }
.lead2 { font-family: var(--serif); font-size: 1.1rem; color: var(--ink-2); margin-bottom: 16px; }
.t-grid3 { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 18px; }
.tryit .btn { margin-top: 6px; }
.howto { list-style: none; padding: 0; border-top: 1px solid var(--ink); }
.howto li { display: flex; gap: 18px; padding: 16px 0; border-bottom: 1px solid var(--rule); font-family: var(--serif); font-size: 1.1rem; line-height: 1.45; }
.howto b { font-weight: 500; }
.howto em { font-style: normal; font-family: var(--mono); font-size: .8em; color: var(--rust); }
.howto .n { flex: 0 0 34px; height: 34px; display: grid; place-items: center; background: var(--ink); color: var(--paper); font: 500 13px var(--mono); }
.gloss { display: grid; grid-template-columns: 1fr 1fr; gap: 0 36px; border-top: 1px solid var(--ink); }
.gloss > div { padding: 12px 0; border-bottom: 1px solid var(--rule); }
.gloss dt { font-size: 10.5px; text-transform: uppercase; letter-spacing: .12em; color: var(--rust); }
.gloss dd { margin: 4px 0 0; font-family: var(--serif); font-size: 1.04rem; line-height: 1.4; }
.cta-end { margin-top: 34px; text-align: center; }
.cta-end .btn { padding: 18px 34px; }
.intro .theory { max-width: none; }
.intro .theory .lead { font-size: 1.15rem; }
@media (max-width: 900px) {
  .intro { padding: 0 18px 40px; }
  .t-grid3, .gloss { grid-template-columns: 1fr; }
  .hero { padding: 40px 0 32px; }
  .intro-nav a { display: none; }
}

/* ---------- ukuran besar: penyesuaian layar menengah ---------- */
@media (max-width: 1500px) { .charts { grid-template-columns: 1fr; } .chartwrap { height: clamp(420px, 60vh, 620px); } }
@media (max-width: 1350px) { .explain { grid-template-columns: 1fr; } }
.tab-btn { flex: 1; text-align: center; }
.legend-big { font-size: 15px; }

/* =====================================================
   MODE LAYAR PENUH: simulasi mengisi seluruh jendela,
   panel hasil tetap di kiri. Batas bawah font 14px.
   ===================================================== */
html, body { height: 100%; }
#sim-app { height: 100vh; min-height: 0; overflow: hidden; grid-template-columns: 440px minmax(0, 1fr); }
#sim-app .rail { position: static; height: 100vh; overflow-y: auto; gap: 24px; padding: 30px 32px 22px; }
#sim-app .stage { height: 100vh; min-height: 0; min-width: 0; }
#sim-app .tabs { flex: 0 0 auto; position: static; overflow: visible; }
#sim-app .tab-btn { font-size: 16px; padding: 22px 16px; }
#sim-app .panel { flex: 1 1 0; min-height: 0; overflow-y: auto; padding: 22px 30px 26px; }
#sim-app .panel:not(.hidden) { display: flex; flex-direction: column; }

/* Grafik 2D: dua grafik mengisi seluruh area */
#tab-2d .charts { flex: 1; min-height: 0; grid-template-columns: 1fr 1fr; grid-template-rows: minmax(0, 1fr); gap: 32px; }
#tab-2d figure { display: flex; flex-direction: column; min-height: 0; min-width: 0; }
#tab-2d .figcap { font-size: 1.2rem; min-height: 0; margin-bottom: 12px; max-width: none; }
#tab-2d .chartwrap { flex: 1; min-height: 0; height: auto; padding: 14px; }

/* Globe 3D: kanvas mengisi sisa tinggi */
#tab-3d .toolbar { flex: 0 0 auto; margin-bottom: 12px; }
#tab-3d #three-container { flex: 1; min-height: 0; height: auto; padding: 0; overflow: hidden; position: relative; }

/* Penjelasan */
#tab-explain .explain { flex: 1; min-height: 0; gap: 40px; align-items: start; }
#tab-explain #dip-svg { max-height: 58vh; }
#tab-explain .figcap { min-height: 0; max-width: none; }

/* Model vs nyata: dua kolom */
#tab-reality .reality { flex: 1; max-width: none; display: grid; grid-template-columns: 1fr 1fr; gap: 48px; align-items: start; font-size: 18px; }
#tab-reality .figcap { min-height: 0; max-width: none; }
#tab-reality .cmp td { font-size: 22px; }
#tab-reality .cmp input { font-size: 22px; width: 170px; }

/* batas bawah font: tidak ada teks kecil di simulasi */
#sim-app .eyebrow, #sim-app .field label small, #sim-app .step-name, #sim-app .consts,
#sim-app .cmp th, #sim-app .colophon, #sim-app .msg, #sim-app #three-status { font-size: 14.5px; }
#sim-app .field label, #sim-app .ledger dt, #sim-app .where, #sim-app .tool, #sim-app .btn { font-size: 15px; }
#sim-app .sub { font-size: 15.5px; }
#sim-app .total { font-size: 6.2rem; margin: 6px 0 14px; }
#sim-app .ledger > div { padding: 7px 0; }
#sim-app .steps .eq, #sim-app .dip-eq { font-size: 17px; }
#sim-app #dip-svg text { font-size: 15px; }
#sim-app #dip-svg .mut { font-size: 14px; }
#sim-app .why { font-size: 1.3rem; }

/* batas bawah font: halaman pengantar */
.intro-nav { font-size: 14px; }
.hero-note, .t-refs, .t-src, .t-card h3, .coef th, .gloss dt { font-size: 14px; }
.eqbox { font-size: 15.5px; }
.howto .n { font-size: 15px; }
.howto em { font-size: .85em; }
.t-card p, .t-card ul { font-size: 1.15rem; }
.t-cap { font-size: 1.1rem; }
.gloss dd { font-size: 1.12rem; }
.coef { font-size: 15.5px; }

/* layar sempit: kembali ke susunan bertumpuk dan boleh digulir */
@media (max-width: 1250px) {
  #sim-app { grid-template-columns: 1fr; height: auto; overflow: visible; }
  #sim-app .rail { height: auto; overflow: visible; }
  #sim-app .stage { height: auto; }
  #sim-app .panel { overflow: visible; }
  #tab-2d .charts { grid-template-columns: 1fr; grid-template-rows: none; }
  #tab-2d .chartwrap { height: 60vh; flex: none; }
  #tab-3d #three-container { height: 70vh; flex: none; }
  #tab-explain .explain, #tab-reality .reality { grid-template-columns: 1fr; }
  #sim-app .total { font-size: 5rem; }
}

/* =====================================================
   REVISI: panel kiri lebih lebar, grafik bertumpuk ke bawah,
   diagram besar dengan penjelasan di bawahnya
   ===================================================== */
#sim-app { grid-template-columns: clamp(520px, 34vw, 680px) minmax(0, 1fr); }
#sim-app .rail { gap: 20px; padding: 28px 38px 22px; }

/* input lebih besar */
#sim-app .field { padding: 16px 0 10px; gap: 14px; }
#sim-app .field label { flex: 0 0 190px; font-size: 18px; }
#sim-app .field label small { font-size: 15.5px; margin-top: 2px; }
#sim-app .field input { font-size: 38px; }
#sim-app .field .unit { width: 44px; font-size: 26px; }
#sim-app .range { height: 28px; margin: 12px 0 8px; }
#sim-app .range::-webkit-slider-thumb { width: 18px; height: 18px; margin-top: -9px; }
#sim-app .range::-moz-range-thumb { width: 18px; height: 18px; }
#sim-app .btn { font-size: 17px; padding: 18px 14px; }
#sim-app .btn-primary { font-size: 19px; padding: 22px 14px; }
#sim-app .msg { font-size: 16px; }
#sim-app .eyebrow { font-size: 15.5px; }
#sim-app .sub { font-size: 16px; max-width: 44ch; }
#sim-app #btn-intro { font-size: 16px; }
#sim-app .total { font-size: 7.4rem; }
#sim-app .total small { font-size: 28px; }
#sim-app .ledger > div { font-size: 26px; padding: 9px 0; }
#sim-app .ledger dt { font-size: 17px; }
#sim-app .where { font-size: 17px; }
#sim-app .colophon { font-size: 14.5px; }

/* tab */
#sim-app .tab-btn { font-size: 18px; padding: 24px 16px; }

/* Grafik 2D: bertumpuk ke bawah, masing-masing besar */
#tab-2d .charts { flex: none; grid-template-columns: 1fr; grid-template-rows: none; gap: 56px; }
#tab-2d figure { min-height: 0; }
#tab-2d .figcap { font-size: 1.55rem; margin-bottom: 16px; }
#tab-2d .chartwrap { flex: none; height: clamp(620px, 88vh, 980px); padding: 22px; }

/* Penjelasan: diagram besar, penjelasan di bawahnya */
#tab-explain .explain { flex: none; grid-template-columns: 1fr; gap: 40px; }
#tab-explain .figcap { font-size: 1.55rem; }
#tab-explain #dip-svg { width: 100%; max-height: 72vh; background: var(--card); border: 1px solid var(--rule); }
#sim-app #tab-explain #dip-svg text { font-size: 12.5px; }
#sim-app #tab-explain #dip-svg .mut { font-size: 11.5px; }
#tab-explain .dip-note { font-size: 1.7rem; max-width: none; margin-top: 22px; }
#sim-app #tab-explain .dip-eq { font-size: 22px; }
#tab-explain .eyebrow { font-size: 17px; }
#sim-app #tab-explain .step-name { font-size: 16px; }
#sim-app #tab-explain .steps .eq { font-size: 21px; margin: 10px 0 8px; }
#sim-app #tab-explain .why { font-size: 1.5rem; }
#sim-app #tab-explain .consts { font-size: 16.5px; }
#tab-explain .steps li { padding: 22px 0; }

/* Model vs nyata */
#sim-app #tab-reality .reality { font-size: 20px; }
#sim-app #tab-reality .why { font-size: 1.45rem; }
#sim-app #tab-reality .step-name { font-size: 16px; }
#sim-app #tab-reality .cmp th { font-size: 16px; }

@media (max-width: 1250px) {
  #sim-app { grid-template-columns: 1fr; }
  #tab-2d .chartwrap { height: 70vh; }
  #sim-app .total { font-size: 5.5rem; }
}

/* =====================================================
   PENGANTAR: ukuran besar, memanfaatkan lebar layar
   ===================================================== */
.intro { max-width: min(1640px, 94vw); padding: 0 3vw 80px; font-size: 19px; }
.intro-nav { font-size: 15.5px; gap: 8px 30px; padding: 16px 0; }
.intro-nav .btn-sm { font-size: 15px; padding: 13px 20px; }
.hero { padding: 90px 0 70px; }
.hero h1 { font-size: clamp(4rem, 9vw, 8.5rem); }
.hero .eyebrow, .isec .eyebrow { font-size: 16px; }
.hero .lead { font-size: 1.9rem; max-width: 58ch; margin: 28px 0 38px; }
.hero-actions .btn { font-size: 17px; padding: 22px 34px; }
.hero-note { font-size: 16px; }
.isec { padding: 64px 0 10px; }
.isec > h2 { font-size: 2.8rem; margin: 8px 0 26px; }
.lead2 { font-size: 1.4rem; }
.t-grid3 { gap: 26px; }
.t-grid { gap: 36px; }
.intro .t-card { padding: 30px 32px 28px; }
.intro .t-card h3 { font-size: 15.5px; margin-bottom: 14px; }
.intro .t-card p, .intro .t-card ul { font-size: 1.4rem; line-height: 1.5; }
.intro .tryit .btn { font-size: 16px; padding: 16px 24px; }
.howto li { font-size: 1.45rem; gap: 24px; padding: 22px 0; }
.howto .n { flex: 0 0 48px; height: 48px; font-size: 19px; }
.theory h2 { font-size: 2.6rem; }
.intro .theory .lead { font-size: 1.6rem; max-width: 70ch; }
.eqbox { font-size: 19px; padding: 16px 20px; }
.coef { font-size: 18.5px; }
.coef th { font-size: 15px; }
.t-cap { font-size: 1.3rem; }
.t-src { font-size: 15px; }
.t-refs { font-size: 16px; }
.gloss { gap: 0 56px; }
.gloss dt { font-size: 15.5px; }
.gloss dd { font-size: 1.4rem; }
.cta-end .btn { font-size: 19px; padding: 24px 46px; }
@media (max-width: 900px) {
  .intro { font-size: 17px; }
  .hero { padding: 44px 0 36px; }
  .hero .lead { font-size: 1.4rem; }
  .isec > h2, .theory h2 { font-size: 2rem; }
}

/* slider bujur: jarak sama dengan slider lain */
#sim-app .range { margin: 10px 0 6px; }

.an { max-width: 1300px; font-size: 18px; }
.an h2 { font-family: var(--serif); font-weight: 400; font-size: 2rem; margin: 34px 0 10px; }
.an .btn { margin: 12px 0; }
.an .cmp input { width: 130px; font-size: 18px; }
.an .cmp td, .an .cmp th { padding-right: 14px; }
#val-result table { margin-top: 12px; }
.algo { font-family: var(--mono); font-size: 16px; line-height: 1.7; white-space: pre-wrap; background: var(--paper-2); padding: 16px 20px; border-left: 3px solid var(--rust); }

.qz { border: 1px solid var(--ink); background: var(--card); padding: 20px 24px; margin-bottom: 16px; }
.qz p { font-family: var(--serif); font-size: 1.35rem; }
.qo { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin: 12px 0; }
.qo button { font: 500 16px var(--mono); text-align: left; padding: 14px; border: 1px solid var(--ink); background: var(--paper); color: var(--ink); cursor: pointer; }
.qo button.ok { background: #2F5D62; color: #fff; } .qo button.bad { background: #B8420F; color: #fff; }
.qz .qe { font-style: italic; color: var(--ink-2); margin: 0; }
#quiz-score { font: 500 19px var(--mono); margin-right: 14px; }
.help details { border-top: 1px solid var(--ink); padding: 16px 0; }
.help summary { cursor: pointer; font: 500 17px var(--mono); }
.help details p, .help li, .help td, .help code { font-family: var(--serif); font-size: 1.25rem; }
.help code { font-family: var(--mono); font-size: 1rem; }
.help table { width: 100%; border-collapse: collapse; margin-top: 10px; }
.help th, .help td { padding: 8px 10px; border-bottom: 1px solid var(--rule); text-align: left; }
.help th { font: 400 14px var(--mono); text-transform: uppercase; }
#tour-hl { position: fixed; z-index: 1000; border: 3px solid var(--rust); box-shadow: 0 0 0 9999px rgba(26,25,21,.55); pointer-events: none; transition: all .25s; display: none; }
#tour-box { position: fixed; z-index: 1001; width: min(430px, 90vw); background: var(--paper); border: 2px solid var(--ink); padding: 18px 20px; display: none; }
#tour-box h4 { font: 500 18px var(--mono); margin-bottom: 6px; }
#tour-box p { font-family: var(--serif); font-size: 1.2rem; margin-bottom: 12px; }
#tour-box .tb { display: flex; gap: 8px; align-items: center; }
#tour-box .tb span { margin-right: auto; font: 14px var(--mono); }
@media (max-width: 900px) { .qo { grid-template-columns: 1fr; } }

/* ---------- penyederhanaan: fokus pada satu tujuan ---------- */
.hero h1 { font-size: clamp(2.6rem, 6.4vw, 5.6rem); }
.hero-title { font-family: var(--serif); font-style: italic; font-size: clamp(1.4rem, 2.6vw, 2.2rem); color: var(--rust); margin-top: 10px; }
.rq { margin: 8px 0 30px; padding: 18px 22px; border-left: 4px solid var(--rust); background: var(--paper-2); font-family: var(--serif); font-size: 1.5rem; max-width: 62ch; }
details.more { margin-top: 50px; border-top: 1px solid var(--ink); padding-top: 16px; }
details.more > summary, details.extra > summary { cursor: pointer; font: 500 16px var(--mono); text-transform: uppercase; letter-spacing: .08em; padding: 10px 0; }
details.extra { margin-top: 30px; border-top: 1px solid var(--ink); padding-top: 10px; }
.tab-btn[data-tab="reality"] { display: none; }
#btn-link, #btn-card { display: none; }
</style>
</head>

<body>

<div id="intro" class="intro">
  <nav class="intro-nav" aria-label="Navigasi pengantar">
    <span class="eyebrow">Medan Magnet Bumi</span>
    <a href="/flowchart">Flowchart</a><a href="#materi" onclick="document.getElementById('materi').open=true">Materi pendukung</a>
    <button class="btn btn-primary btn-sm" type="button" data-start>Mulai simulasi →</button>
  </nav>

  <header class="hero">
    <p class="eyebrow">Proyek Algoritma dan Pemrograman · Fisika Kebumian (B04)</p>
    <h1>Simulasi Interaktif <em>Medan Magnet Bumi</em></h1>
    <p class="hero-title">Model dipol dan validasinya, untuk pelajar SMA dan mahasiswa fisika</p>
    <p class="lead">Ubah lintang, bujur, dan ketinggian, lalu lihat langsung bagaimana medan magnet Bumi berubah. Mahasiswa dapat melanjutkan dengan menguji seberapa akurat model sederhana ini terhadap data referensi IGRF.</p>
    <div class="rq"><b>Pertanyaan utama:</b> seberapa besar selisih model dipol sederhana dengan IGRF, dan di mana selisihnya paling besar?</div>
    <div class="hero-actions">
      <button class="btn btn-primary" type="button" data-start>Mulai simulasi →</button>
      <a class="btn" href="/flowchart">Lihat flowchart</a>
    </div>
  </header>

  <section class="isec">
    <div class="t-grid3">
      <div class="t-card"><h3>Mengapa penting</h3><p>Medan magnet Bumi tidak terlihat dan nilainya berbeda di tiap tempat, padahal kompas, ponsel, dan satelit memakainya sebagai acuan arah. Model dipol (Bumi sebagai magnet batang) menjelaskannya dengan sederhana, tetapi seberapa akurat?</p></div>
      <div class="t-card"><h3>Apa yang dihitung</h3><p>Dari lintang, bujur, dan ketinggian: kuat medan total, komponen horizontal dan vertikal, serta inklinasi (sudut kemiringan jarum kompas).</p></div>
      <div class="t-card"><h3>Untuk siapa</h3><p><b>Pelajar SMA:</b> geser slider, putar globe, dan pahami kompas serta inklinasi. <b>Mahasiswa fisika:</b> pelajari rumusnya di tab Penjelasan, lalu uji galat model di tab Validasi vs IGRF.</p></div>
    </div>
  </section>

  <section class="isec">
    <p class="eyebrow">Cara menggunakan</p>
    <ol class="howto">
      <li><span class="n">1</span><div><b>Hitung (semua).</b> Isi lintang, bujur, dan ketinggian di panel kiri, lalu baca hasilnya.</div></li>
      <li><span class="n">2</span><div><b>Pahami (semua).</b> Lihat Grafik 2D, Globe 3D, dan Penjelasan untuk mengerti polanya.</div></li>
      <li><span class="n">3</span><div><b>Uji (mahasiswa).</b> Buka tab Validasi vs IGRF, ketik nama beberapa kota, dan lihat galat modelnya.</div></li>
    </ol>
    <div class="cta-end"><button class="btn btn-primary" type="button" data-start>Mulai simulasi →</button></div>
  </section>

  <details class="more" id="materi">
    <summary>Materi pendukung: intuisi dasar, algoritma, teori dan rumus, glosarium, kuis, bantuan</summary>
    <div class="t-card" style="margin:18px 0 6px"><h3>Intuisi dasar untuk pelajar SMA</h3>
      <ul><li>Bumi bersifat seperti magnet batang raksasa: garis medan keluar dari belahan selatan dan masuk di belahan utara.</li>
      <li>Jarum kompas menunjuk arah medan. Di ekuator jarum mendatar, makin ke kutub jarum makin miring, dan di kutub tegak lurus.</li>
      <li>Sudut kemiringan itu disebut inklinasi.</li>
      <li>Makin tinggi dari permukaan, medan makin lemah. Jarak dua kali lipat membuat medan tinggal seperdelapan.</li>
      <li>Medan terkuat ada di dekat kutub dan terlemah di dekat ekuator.</li></ul></div>
  <section id="algoritma" class="isec">
    <p class="eyebrow">Rumusan masalah dan algoritma</p>
    <h2>Masalah fisika dan rancangan program</h2>
    <div class="t-grid">
      <div class="t-card"><h3>Rumusan masalah</h3>
        <ul><li>Bagaimana kuat dan arah medan magnet Bumi berubah menurut lintang, bujur, dan ketinggian?</li>
        <li>Seberapa jauh model dipol sederhana menyimpang dari data nyata (IGRF/NOAA)?</li>
        <li>Parameter dipol apa yang paling cocok dengan data?</li></ul>
        <p>Asumsi: Bumi berbentuk bola, dipol terpusat, tanpa variasi waktu. Batasan: tanpa bagian non-dipol.</p></div>
      <div class="t-card"><h3>Algoritma utama</h3>
<pre class="algo">1. Baca φ, λ, h dan validasi rentangnya
2. r ← R + h ;  f ← (R / r)³
3. H ← B₀·f·cos φ ;  Z ← 2·B₀·f·sin φ
4. F ← √(H² + Z²) ;  I ← atan2(Z, H)
5. Model B: hitung X, Y, Z dari g₁⁰, g₁¹, h₁¹
6. Untuk setiap kota: galat ← model − data
7. RMSE ← √(rata-rata(galat²))
8. Regresi: A·[g₁⁰, g₁¹, h₁¹] = data (lstsq)
9. Tampilkan grafik dan simpan ke CSV</pre>
<p><a class="btn btn-sm" href="/flowchart">Lihat flowchart lengkap →</a></p></div>
    </div>
  </section>

  <section id="teori" class="isec">
    <p class="eyebrow">03 · Teori dan rumus</p>
    <div class="theory">
        <p class="eyebrow">Landasan teori</p>
        <h2>Medan magnet <em>dipol sederhana</em></h2>
        <p class="lead">Dari jauh, Bumi berperilaku seperti magnet batang raksasa di pusatnya. Model inilah yang dipakai di aplikasi ini, dan ia sama dengan suku pertama (derajat 1) dari IGRF.</p>

        <div class="t-grid">
          <div class="t-card">
            <h3>Gambaran dipol</h3>
            <svg id="theory-svg" viewBox="0 0 400 330" role="img" aria-label="Garis medan magnet dipol Bumi"></svg>
            <p class="t-cap">Garis medan keluar dari belahan selatan, melengkung ke luar angkasa, lalu masuk kembali di belahan utara. Di dekat kutub, garis hampir tegak lurus tanah.</p>
          </div>

          <div class="t-card">
            <h3>Menurut Britannica (Magnetism)</h3>
            <ul>
              <li>Magnet punya dua kutub. Garis medan keluar dari satu kutub dan masuk ke kutub lainnya, dan kutub senama tolak-menolak.</li>
              <li>Medan Bumi mendekati medan magnet batang yang miring sekitar 10 sampai 11° dari sumbu rotasi.</li>
              <li>Penyebabnya adalah arus listrik dari aliran besi cair di inti luar Bumi (dinamo geomagnetik), bukan batang magnet sungguhan.</li>
              <li>Di permukaan, kuat medan berkisar kira-kira 25 sampai 65 µT, terlemah di sekitar ekuator dan terkuat di dekat kutub.</li>
              <li>Medan ini membentuk magnetosfer, perisai yang membelokkan angin surya.</li>
            </ul>
            <span class="t-src">Sumber: Britannica, “Magnetism”</span>
          </div>
        </div>

        <div class="t-card t-full">
          <h3>Menurut IGRF</h3>
          <p>IGRF (International Geomagnetic Reference Field) menyatakan medan Bumi sebagai potensial skalar yang diuraikan dalam harmonik bola. Koefisiennya disebut koefisien Gauss (g dan h) dan diperbarui setiap lima tahun oleh IAGA. Derajat n = 1 adalah dipol, sedangkan derajat 2 ke atas (kuadrupol, oktupol, dan seterusnya) adalah bagian non-dipol.</p>
          <div class="eqbox">
            Suku dipol memakai tiga koefisien: <b>g₁⁰, g₁¹, h₁¹</b><br>
            B₀ = √( (g₁⁰)² + (g₁¹)² + (h₁¹)² )
          </div>
          <table class="coef">
            <thead><tr><th>Koefisien (IGRF-13, 2020)</th><th>Nilai (nT)</th><th>Arti</th></tr></thead>
            <tbody>
              <tr><td>g₁⁰</td><td>−29404,8</td><td>Komponen sejajar sumbu rotasi</td></tr>
              <tr><td>g₁¹</td><td>−1450,9</td><td>Komponen ke arah bujur 0°</td></tr>
              <tr><td>h₁¹</td><td>+4652,5</td><td>Komponen ke arah bujur 90° T</td></tr>
              <tr><td>B₀</td><td>≈ 29.806</td><td>≈ 29,8 µT, dibulatkan 30 µT di aplikasi ini</td></tr>
            </tbody>
          </table>
          <p class="t-cap">Dari koefisien ini, sumbu dipol miring sekitar 9,4° dari sumbu rotasi dan kutub geomagnetik ada sekitar 80,6° LU. Nilai koefisien berubah tiap edisi IGRF, jadi cek tabel terbaru di situs resmi.</p>
          <span class="t-src">Sumber: IGRF, IAGA Working Group V-MOD</span>
        </div>

        
        <div class="t-card t-full">
          <h3>Turunan singkat untuk mahasiswa</h3>
          <p>Di luar sumber arus, medan memenuhi ∇×B = 0, jadi B = −∇V. Suku dipol dari potensial skalar (θ = kolintang, sudut dari sumbu) adalah:</p>
          <div class="eqbox">
            V = R · B₀ · (R / r)² · cos θ<br>
            B<sub>r</sub> = −∂V/∂r = 2B₀ (R/r)³ cos θ<br>
            B<sub>θ</sub> = −(1/r) ∂V/∂θ = B₀ (R/r)³ sin θ
          </div>
          <p>Dengan lintang φ = 90° − θ, maka cos θ = sin φ dan sin θ = cos φ. Besar medannya B = B₀ (R/r)³ √(1 + 3 sin²φ). Komponen horizontal H memakai cos φ, komponen vertikal Z memakai 2 sin φ, dan Z dihitung positif ke bawah (konvensi IGRF, di mana g₁⁰ bernilai negatif sehingga medan di belahan utara menembus tanah ke bawah).</p>
        </div>

        <div class="t-grid t-full">
          <div class="t-card">
            <h3>Persamaan model ini</h3>
            <p>Dengan φ lintang (geomagnetik), R jari-jari Bumi, r = R + h jarak dari pusat:</p>
            <div class="eqbox">
              f = (R / r)³<br>
              H = B₀ · f · cos φ<br>
              Z = 2B₀ · f · sin φ<br>
              B = B₀ · f · √(1 + 3 sin²φ)<br>
              tan I = 2 tan φ
            </div>
            <p>Momen dipol setara m = 4πR³B₀ / μ₀ ≈ 7,7 × 10²² A·m². Karena medan turun sebagai 1/r³, jarak dua kali lipat membuat medan tinggal seperdelapan.</p>
          </div>
          <div class="t-card">
            <h3>Batas model dipol sederhana</h3>
            <ul>
              <li>Sumbu dianggap lurus dengan sumbu rotasi, padahal miring sekitar 10°, jadi φ di sini sebenarnya lintang geomagnetik.</li>
              <li>Tidak ada bagian non-dipol, misalnya Anomali Atlantik Selatan.</li>
              <li>Tidak ada perubahan menurut waktu (variasi sekuler) dan tidak ada deklinasi.</li>
              <li>Pengaruh angin surya dan arus ionosfer pada ketinggian tinggi diabaikan.</li>
            </ul>
            <p style="margin-top:10px">Untuk nilai akurat di lokasimu, bandingkan di tab <em>Model vs nyata</em>.</p>
          </div>
        </div>

        <p class="t-refs">
          Rujukan: <a href="https://www.ngdc.noaa.gov/IAGA/vmod/igrf.html" target="_blank" rel="noopener">IGRF, NOAA NCEI / IAGA</a> ·
          <a href="https://www.britannica.com/science/magnetism" target="_blank" rel="noopener">Britannica, Magnetism</a>.
          Teks di atas adalah ringkasan dengan kata-kata sendiri, bukan kutipan.
        </p>
      </div>
  </section>

  <section id="istilah" class="isec">
    <p class="eyebrow">04 · Istilah penting</p>
    <h2>Glosarium singkat</h2>
    <dl class="gloss">
      <div><dt>Dipol magnet</dt><dd>Pasangan kutub utara dan selatan; medan Bumi di permukaan paling mirip dengan ini.</dd></div>
      <div><dt>B₀</dt><dd>Kuat medan di ekuator pada permukaan tanah, sekitar 30 µT di model ini.</dd></div>
      <div><dt>H (horizontal)</dt><dd>Komponen medan sejajar tanah, yang ditunjuk jarum kompas. Maksimum di ekuator.</dd></div>
      <div><dt>Z (vertikal)</dt><dd>Komponen medan tegak lurus tanah, positif ke bawah. Maksimum di kutub.</dd></div>
      <div><dt>Inklinasi (I)</dt><dd>Sudut antara medan dan bidang horizontal, dengan tan I = 2 tan φ.</dd></div>
      <div><dt>Deklinasi (D)</dt><dd>Sudut antara utara magnet dan utara geografis. Tidak dimodelkan di sini.</dd></div>
      <div><dt>µT dan nT</dt><dd>Satuan kuat medan. 1 µT = 1000 nT = 10⁻⁶ T.</dd></div>
      <div><dt>IGRF</dt><dd>Model referensi medan Bumi internasional yang diperbarui tiap lima tahun.</dd></div>
    </dl>
  </section>

  <section id="coba" class="isec">
    <p class="eyebrow">05 · Coba sendiri</p>
    <h2>Eksperimen cepat</h2>
    <p class="lead2">Tekan salah satu untuk langsung membuka simulasi dengan angka tersebut, lalu cocokkan dengan rumus.</p>
    <div class="t-grid3 tryit">
      <div class="t-card"><h3>Ekuator</h3><p>Lintang 0°, ketinggian 0 km. Perkirakan: H = 30 µT, Z = 0, I = 0°.</p><button class="btn" type="button" data-start data-lat="0" data-lon="106.8" data-alt="0">Jalankan</button></div>
      <div class="t-card"><h3>Lintang 45°</h3><p>Karena tan I = 2 tan 45° = 2, harapkan I ≈ 63,4° dan B ≈ 47,4 µT.</p><button class="btn" type="button" data-start data-lat="45" data-lon="106.8" data-alt="0">Jalankan</button></div>
      <div class="t-card"><h3>Kutub utara</h3><p>Lintang 90°. Medan tegak lurus tanah: H = 0, Z = B = 60 µT, I = 90°.</p><button class="btn" type="button" data-start data-lat="90" data-lon="0" data-alt="0">Jalankan</button></div>
      <div class="t-card"><h3>Naik setinggi R</h3><p>Ekuator, ketinggian 6.371 km sehingga r = 2R. Medan menjadi 1/8, yaitu 3,75 µT.</p><button class="btn" type="button" data-start data-lat="0" data-lon="106.8" data-alt="6371">Jalankan</button></div>
      <div class="t-card"><h3>Jakarta</h3><p>Lintang −6,2°, bujur 106,8°. Di dekat ekuator magnet, jadi inklinasi kecil dan negatif.</p><button class="btn" type="button" data-start data-lat="-6.2" data-lon="106.8" data-alt="0">Jalankan</button></div>
      <div class="t-card"><h3>Orbit satelit</h3><p>Lintang 45°, ketinggian 400 km. Bandingkan dengan permukaan, medan turun sekitar 17%.</p><button class="btn" type="button" data-start data-lat="45" data-lon="106.8" data-alt="400">Jalankan</button></div>
    </div>
    <div class="cta-end"><button class="btn btn-primary" type="button" data-start>Mulai simulasi →</button></div>
  </section>

  <section id="kuis" class="isec">
    <p class="eyebrow">06 · Kuis</p>
    <h2>Uji pemahamanmu (5 soal)</h2>
    <div id="quiz"></div>
    <p><span id="quiz-score">Skor: 0 / 5</span> <button class="btn btn-sm" type="button" id="quiz-reset">Ulangi kuis</button></p>
  </section>

  <section id="bantuan" class="isec help">
    <p class="eyebrow">07 · Pusat bantuan dan kamus data</p>
    <h2>Pertanyaan yang sering muncul</h2>
    <details open><summary>Apa yang harus diklik pertama kali?</summary>
      <p>Tekan <b>Mulai simulasi</b>, isi lintang, bujur, dan ketinggian (atau geser slider), lalu lihat medan total di panel kiri. Untuk perbandingan dengan data nyata, buka tab <b>Analisis lanjut</b>. Mau dipandu? Tekan <b>Panduan interaktif</b>.</p></details>
    <details><summary>Kamus parameter dan satuan</summary>
      <table><thead><tr><th>Simbol</th><th>Arti</th><th>Satuan</th></tr></thead><tbody>
        <tr><td>φ (lintang)</td><td>Posisi utara-selatan, utara positif</td><td>derajat, −90 sampai 90</td></tr>
        <tr><td>λ (bujur)</td><td>Posisi timur-barat, timur positif</td><td>derajat, −180 sampai 180</td></tr>
        <tr><td>h</td><td>Ketinggian di atas permukaan</td><td>km</td></tr>
        <tr><td>B₀</td><td>Medan di ekuator pada permukaan (30 µT di model A)</td><td>µT</td></tr>
        <tr><td>H</td><td>Komponen horizontal, yang ditunjuk kompas</td><td>µT atau nT</td></tr>
        <tr><td>Z</td><td>Komponen vertikal, positif ke bawah</td><td>µT atau nT</td></tr>
        <tr><td>X, Y</td><td>Komponen ke utara dan ke timur</td><td>µT atau nT</td></tr>
        <tr><td>F (atau B)</td><td>Medan total, √(H² + Z²)</td><td>µT atau nT</td></tr>
        <tr><td>I</td><td>Inklinasi: sudut medan terhadap bidang horizontal</td><td>derajat</td></tr>
        <tr><td>D</td><td>Deklinasi: sudut utara magnet terhadap utara geografis</td><td>derajat</td></tr>
        <tr><td>g₁⁰, g₁¹, h₁¹</td><td>Koefisien dipol IGRF</td><td>nT</td></tr>
        <tr><td>RMSE</td><td>Akar rata-rata kuadrat selisih model dan data; makin kecil makin baik</td><td>nT</td></tr>
      </tbody></table></details>
    <details><summary>Cara membaca hasil Analisis lanjut</summary>
      <p>Model A adalah dipol sederhana, B adalah dipol miring IGRF-13 derajat 1, dan C adalah hasil regresi ke data tempat yang Anda masukkan. Model dengan RMSE dan galat persen terkecil paling dekat dengan data nyata. Karena C dicocokkan ke data yang sama, ia hampir selalu paling kecil galatnya, jadi jangan dianggap lebih benar dari IGRF.</p></details>
    <details><summary>Kendala umum</summary>
      <ul>
        <li><b>Tampilan tidak berubah:</b> hentikan server lama, jalankan ulang, lalu tekan Ctrl+F5.</li>
        <li><b>Data nyata belum aktif:</b> jalankan <code>pip install pyIGRF14</code> lalu mulai ulang server.</li>
        <li><b>Tempat tidak ditemukan:</b> tulis lebih lengkap (mis. Paris, France) atau pakai koordinat. Tempat di luar database lokal butuh internet.</li>
        <li><b>CSV gagal disimpan:</b> tutup file CSV jika sedang dibuka di Excel.</li>
      </ul></details>
    <details><summary>Apakah hasilnya data resmi?</summary>
      <p>Bukan. Aplikasi ini alat belajar. Model A dan B menyederhanakan medan Bumi. Data pembanding berasal dari model referensi IGRF, bukan pengukuran mentah, dan tidak boleh dipakai untuk navigasi atau survei.</p></details>
    <details><summary>Periksa status sistem</summary>
      <button class="btn btn-sm" type="button" id="btn-status">Periksa sekarang</button>
      <p id="status-out"></p></details>
  </section>
  </details>
</div>

<div class="shell hidden" id="sim-app">

  <aside class="rail">
    <button id="btn-intro" class="tool" type="button">← Pengantar &amp; teori</button>
    <header>
      <p class="eyebrow">Kalkulator medan magnet</p>
      <h1>Medan <em>Magnet</em> Bumi</h1>
      <p class="sub">Isi lokasi untuk menghitung medan magnet Bumi dengan model dipol, lalu bandingkan dengan IGRF di tab Validasi.</p>
    </header>

    <div class="inputs">
      <div class="field">
        <label for="input-lat">Lintang<small>-90 sampai 90</small></label>
        <input id="input-lat" type="number" step="any" value="-6.2" />
        <span class="unit">°</span>
      </div>
      <input id="range-lat" class="range" type="range" min="-90" max="90" step="0.1" value="-6.2" aria-label="Slider lintang" />
      <div class="field">
        <label for="input-lon">Bujur<small>-180 sampai 180</small></label>
        <input id="input-lon" type="number" step="any" value="106.8" />
        <span class="unit">°</span>
      </div>
      <input id="range-lon" class="range" type="range" min="-180" max="180" step="0.1" value="106.8" aria-label="Slider bujur" />
      <div class="field">
        <label for="input-alt">Ketinggian<small>0 atau lebih</small></label>
        <input id="input-alt" type="number" step="any" value="0" />
        <span class="unit">km</span>
      </div>
      <input id="range-alt" class="range" type="range" min="0" max="1000" step="1" value="0"
             title="Langkah halus di dekat tanah, kasar di tempat jauh (sampai 40.000 km)" aria-label="Slider ketinggian" />
    </div>

    <div class="actions">
      <button id="btn-calc" class="btn btn-primary" type="button">Hitung</button>
      <div class="row">
        <button id="btn-save" class="btn" type="button">Simpan ke CSV</button>
        <a id="btn-download" class="btn" href="/download">Unduh CSV</a>
      </div>
      <div style="display:flex;gap:8px"><button id="btn-link" class="btn" type="button" style="flex:1">Salin tautan</button><button id="btn-card" class="btn" type="button" style="flex:1">Kartu PNG</button></div>
      <p id="msg" class="msg" role="status"></p>
    </div>

    <section class="readout" aria-live="polite">
      <p class="eyebrow">Medan total</p>
      <p class="total"><span id="total-value">—</span><small>µT</small></p>
      <dl class="ledger">
        <div><dt>Horizontal</dt><dd><span id="value-horizontal">—</span> <i>µT</i></dd></div>
        <div><dt>Vertikal</dt><dd><span id="value-vertical">—</span> <i>µT</i></dd></div>
        <div><dt>Inklinasi</dt><dd><span id="value-inclination">—</span> <i>°</i></dd></div>
      </dl>
      <p class="where" id="location-summary">Masukkan lokasi lalu tekan Hitung.</p>
    </section>

    <p class="colophon">Flask · Three.js · Chart.js<br>Rujukan teori: IGRF (IAGA/NOAA) · Britannica, Magnetism</p>
  </aside>

  <main class="stage">
    <nav class="tabs">
      <button data-tab="2d" class="tab-btn tab-active" type="button">Grafik 2D</button>
      <button data-tab="3d" class="tab-btn" type="button">Globe 3D</button>
      <button data-tab="explain" class="tab-btn" type="button">Penjelasan</button>
      <button data-tab="reality" class="tab-btn" type="button">Model vs nyata</button>
      <button data-tab="analysis" class="tab-btn" type="button">Validasi vs IGRF</button>
    </nav>

    <section id="tab-2d" class="panel">
      <div class="charts">
        <figure>
          <figcaption class="figcap">Kuat medan dari kutub ke kutub pada ketinggianmu. Titik menandai lintangmu.</figcaption>
          <div class="chartwrap"><canvas id="chart2d"></canvas></div>
        </figure>
        <figure>
          <figcaption class="figcap">Kuat medan saat naik, pada lintangmu. Jarak dari pusat Bumi dua kali lipat membuat medan tinggal seperdelapan; medan sudah separuh di sekitar 1.650 km.</figcaption>
          <div class="chartwrap"><canvas id="chart-alt"></canvas></div>
        </figure>
      </div>
    </section>

    <section id="tab-3d" class="panel hidden">
      <div class="toolbar">
        <button id="btn-spin" class="tool" type="button">Putar globe</button>
        <button id="btn-flow" class="tool" type="button">Jeda aliran</button>
        <button id="btn-focus" class="tool" type="button">Fokus ke lokasi</button>
        <button id="btn-reset" class="tool" type="button">Atur ulang tampilan</button>
        <span id="three-status">Memuat mesin 3D…</span>
      </div>
      <div id="three-container"></div>
    </section>

    <section id="tab-explain" class="panel hidden">
      <div class="explain">
        <figure class="dip">
          <figcaption class="figcap">Arti inklinasi di lokasimu: sudut antara medan dan tanah. Panah digambar sama panjang supaya sudutnya mudah dibaca.</figcaption>
          <svg id="dip-svg" viewBox="0 0 520 340" role="img" aria-label="Diagram of the magnetic field direction relative to the local horizon"></svg>
          <p id="dip-note" class="dip-note"></p>
          <p id="dip-eq" class="eq dip-eq"></p>
        </figure>
        <div class="working">
          <p class="eyebrow">Langkah hitung dengan angkamu</p>
          <ol id="steps" class="steps"></ol>
          <p class="consts">Konstanta: B₀ = 30 µT (medan di ekuator, permukaan tanah), R = 6371 km (jari-jari Bumi).</p>
        </div>
      </div>
    </section>

    <section id="tab-reality" class="panel hidden">
      <div class="reality">
        <div class="re-col">
        <p class="figcap">Model dipol ini penyederhanaan. Bumi nyata berbeda karena empat hal.</p>
        <ul class="reasons">
          <li><span class="step-name">Sumbu miring</span><span class="why">Sumbu magnet Bumi miring sekitar 10° dari sumbu rotasi, jadi lintang magnetik berbeda dari lintang geografis.</span></li>
          <li><span class="step-name">Bagian non-dipol</span><span class="why">Medan asli tidak serapi magnet batang. Contohnya Anomali Atlantik Selatan, tempat medan jauh lebih lemah.</span></li>
          <li><span class="step-name">Berubah menurut waktu</span><span class="why">Kutub magnet berpindah dan kekuatan medan berubah dari tahun ke tahun, sehingga model nyata seperti WMM dan IGRF diperbarui berkala.</span></li>
          <li><span class="step-name">Deklinasi</span><span class="why">Kompas tidak menunjuk tepat ke utara geografis. Selisihnya tidak muncul di model ini.</span></li>
        </ul>
        </div>
        <div class="re-col">
        <p class="eyebrow">Bandingkan dengan nilai nyata</p>
        <p class="why">Ambil nilai lokasimu dari <a href="https://www.ngdc.noaa.gov/geomag/calculators/magcalc.shtml" target="_blank" rel="noopener">kalkulator medan magnet NOAA</a>, lalu isi kolom Nyata. NOAA memakai nT, jadi bagi 1000 untuk mendapat µT.</p>
        <table class="cmp">
          <thead><tr><th></th><th>Model</th><th>Nyata</th><th>Selisih</th></tr></thead>
          <tbody>
            <tr><td>Medan total (µT)</td><td id="cmp-model-total">—</td><td><input id="real-total" type="number" step="any" placeholder="isi" /></td><td id="cmp-diff-total">—</td></tr>
            <tr><td>Inklinasi (°)</td><td id="cmp-model-inc">—</td><td><input id="real-inc" type="number" step="any" placeholder="isi" /></td><td id="cmp-diff-inc">—</td></tr>
          </tbody>
        </table>
        <p id="cmp-note" class="why cmp-note"></p>
        </div>
      </div>
    </section>


    <section id="tab-analysis" class="panel hidden">
      <div class="an">
        <p class="eyebrow">Analisis lanjut · dihitung di Python (NumPy)</p>
        <h2>Seberapa akurat model dipol? Bandingkan dengan IGRF</h2>
        <p class="why">Ketik nama kota atau daerah, satu per baris (maksimal 10). Bisa juga koordinat, mis. <b>-6.2, 106.8</b>. Program mencari koordinatnya, menghitung medan dengan model A dan B, lalu membandingkannya dengan data nyata IGRF.</p>
        <textarea id="places-input" rows="6" style="width:100%;max-width:560px;font:500 18px var(--mono);padding:10px;border:1px solid var(--ink);background:var(--card);color:var(--ink)">Jakarta
Tokyo
London
Nairobi
Quito
Reykjavik</textarea>
        <p class="why">Tahun data nyata: <input id="places-year" type="number" step="1" value="2020" style="width:100px;font:500 18px var(--mono);border:0;border-bottom:1px solid var(--ink);background:none;color:var(--ink)"> (2020 cocok dengan koefisien model B) · Ketinggian (km): <input id="places-alt" type="number" step="any" value="0" style="width:110px;font:500 18px var(--mono);border:0;border-bottom:1px solid var(--ink);background:none;color:var(--ink)"></p>
        <button id="btn-places" class="btn btn-primary" type="button">Bandingkan tempat</button>
        <p id="places-msg" class="why"></p>
        <table class="cmp" id="places-table"></table>
        <div class="chartwrap" style="height:460px;margin-top:18px"><canvas id="chart-places"></canvas></div>

        <details class="extra"><summary>Analisis tambahan (opsional)</summary>
        <h2>2. Dipol sederhana vs dipol miring IGRF di lokasi simulasi</h2>
        <p class="why">Model A sejajar sumbu rotasi (B₀ = 30 µT). Model B memakai koefisien IGRF-13 derajat 1 sehingga sumbunya miring dan deklinasi muncul.</p>
        <button id="btn-compare" class="btn" type="button">Bandingkan di lokasi saat ini</button>
        <table class="cmp" id="cmp-ab"></table>

        <h2>3. Validasi manual dari kalkulator NOAA (opsional)</h2>
        <p class="why">Isi X, Y, Z (nT) tiap kota dari kalkulator medan magnet NOAA (ketinggian 0). Program menghitung galat kedua model, lalu mencocokkan g₁⁰, g₁¹, h₁¹ dengan regresi kuadrat terkecil. Minimal 3 lokasi.</p>
        <table class="cmp" id="val-table"></table>
        <button id="btn-analyze" class="btn btn-primary" type="button">Hitung galat dan regresi</button>
        <div id="val-result" class="why"></div>

        <h2>4. Ringkasan data tersimpan</h2>
        <button id="btn-hist" class="btn" type="button">Hitung statistik CSV</button>
        <div id="hist-result" class="why"></div>
        </details>
      </div>
    </section>
  </main>

</div>

  <!-- ============== CONSTANTS FROM PYTHON ============== -->
  <script id="continents-data" type="application/json">{{ continents_json | safe }}</script>

  <!-- ============== 2D CHART + UI LOGIC (classic script) ============== -->
  <script>
  // ---- Global state ----
  const state = {
    lat: -6.2, lon: 106.8, alt: 0,
    h: 0, v: 0, total: 0, inclination: 0,
    chart: null,
  };
  const CONTINENTS = JSON.parse(document.getElementById('continents-data').textContent);

  // ---- Physics (matches Python) ----
  function calcField(lat, alt) {
    const R = 6371.0, Eq = 30.0;
    const latR = lat * Math.PI / 180;
    const dist = R + alt;
    const factor = Math.pow(R / dist, 3);
    const h = Eq * factor * Math.cos(latR);
    const v = 2 * Eq * factor * Math.sin(latR);
    const total = Math.sqrt(h * h + v * v);
    const inc = Math.atan2(v, h) * 180 / Math.PI;
    return { h, v, total, inc };
  }

  // ---- Input validation ----
  function readInputs() {
    const lat = parseFloat(document.getElementById('input-lat').value);
    const lon = parseFloat(document.getElementById('input-lon').value);
    const alt = parseFloat(document.getElementById('input-alt').value);
    if (isNaN(lat) || isNaN(lon) || isNaN(alt)) throw new Error('Masukkan angka yang valid.');
    if (lat < -90 || lat > 90) throw new Error('Lintang harus antara -90 dan 90.');
    if (lon < -180 || lon > 180) throw new Error('Bujur harus antara -180 dan 180.');
    if (alt < 0) throw new Error('Ketinggian tidak boleh negatif.');
    return { lat, lon, alt };
  }

  // ---- Build 2D chart ----
  function buildChart() {
    const ctx = document.getElementById('chart2d').getContext('2d');
    const INK = '#1A1915', MUTED = '#5A564C', RUST = '#B8420F', TEAL = '#2F5D62';
    Chart.defaults.font.family = "'IBM Plex Mono', ui-monospace, monospace";
    Chart.defaults.font.size = 19;

    const lats = [];
    for (let i = -90; i <= 90; i++) lats.push(i);

    const line = (label, color, dash) => ({
      label, data: [], borderColor: color, borderWidth: 3, pointRadius: 0,
      tension: 0.3, fill: false, borderDash: dash || []
    });
    const dot = (label, color) => ({
      label, data: [], type: 'scatter', backgroundColor: color, borderColor: '#EEEAE0',
      borderWidth: 2, pointRadius: 9, pointHoverRadius: 11
    });

    state.chart = new Chart(ctx, {
      type: 'line',
      data: {
        labels: lats,
        datasets: [
          line('Horizontal', TEAL),
          line('Vertikal', RUST),
          line('Total', INK, [6, 4]),
          dot('Horizontal di sini', TEAL),
          dot('Vertikal di sini', RUST),
          dot('Total di sini', INK)
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: 'index', intersect: false },
        plugins: {
          legend: {
            position: 'top', align: 'start',
            labels: {
              color: INK, font: { size: 20 }, usePointStyle: true, pointStyle: 'line', boxWidth: 34, padding: 22,
              filter: item => item.datasetIndex < 3
            }
          },
          tooltip: {
            backgroundColor: INK, titleColor: '#EEEAE0', bodyColor: '#EEEAE0',
            cornerRadius: 0, padding: 14, boxPadding: 6, titleFont: { size: 19 }, bodyFont: { size: 18 },
            callbacks: {
              title: items => 'Lintang ' + items[0].label + '°',
              label: c => c.dataset.type === 'scatter' ? null : ` ${c.dataset.label}: ${c.parsed.y.toFixed(2)} µT`
            }
          }
        },
        scales: {
          x: {
            type: 'linear', min: -90, max: 90,
            title: { display: true, text: 'Lintang (°)', color: MUTED },
            grid: { color: 'rgba(26,25,21,0.08)' },
            border: { color: INK },
            ticks: { color: MUTED, stepSize: 30 }
          },
          y: {
            title: { display: true, text: 'Kuat medan (µT)', color: MUTED },
            grid: { color: 'rgba(26,25,21,0.08)' },
            border: { color: INK },
            ticks: { color: MUTED }
          }
        }
      }
    });
  }

  // ---- Build altitude chart ----
  function buildChartAlt() {
    const ctx = document.getElementById('chart-alt').getContext('2d');
    const INK = '#1A1915', MUTED = '#5A564C', RUST = '#B8420F';
    state.chart2 = new Chart(ctx, {
      type: 'line',
      data: {
        datasets: [
          { label: 'Medan total', data: [], borderColor: INK, borderWidth: 3, pointRadius: 0, tension: 0.25, fill: false },
          { label: 'Posisimu', data: [], type: 'scatter', backgroundColor: RUST, borderColor: '#EEEAE0',
            borderWidth: 2, pointRadius: 9, pointHoverRadius: 11 }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: 'nearest', axis: 'x', intersect: false },
        plugins: {
          legend: { display: false },
          tooltip: {
            backgroundColor: INK, titleColor: '#EEEAE0', bodyColor: '#EEEAE0',
            cornerRadius: 0, padding: 14, boxPadding: 6, titleFont: { size: 19 }, bodyFont: { size: 18 },
            callbacks: {
              title: items => 'Ketinggian ' + Math.round(items[0].parsed.x).toLocaleString('en-US') + ' km',
              label: c => ` Total: ${c.parsed.y.toFixed(2)} µT`
            }
          }
        },
        scales: {
          x: {
            type: 'linear', min: 0, max: 12000,
            title: { display: true, text: 'Ketinggian (km)', color: MUTED },
            grid: { color: 'rgba(26,25,21,0.08)' },
            border: { color: INK },
            ticks: { color: MUTED, callback: v => Number(v).toLocaleString('en-US') }
          },
          y: {
            beginAtZero: true,
            title: { display: true, text: 'Medan total (µT)', color: MUTED },
            grid: { color: 'rgba(26,25,21,0.08)' },
            border: { color: INK },
            ticks: { color: MUTED }
          }
        }
      }
    });
  }

  // ---- Number formatting helpers ----
  const fmt = (x, d) => x.toFixed(d).replace('-', '−');
  const num = x => String(parseFloat(x.toFixed(2))).replace('-', '−');

  // ---- Inclination diagram (SVG) ----
  function renderDip() {
    const svg = document.getElementById('dip-svg');
    if (!svg) return;
    const Px = 200, Py = 170, L = 140;
    const INK = '#1A1915', MUT = '#5A564C', RUST = '#B8420F', TEAL = '#2F5D62';
    const I = state.inclination * Math.PI / 180;
    const hx = L * Math.cos(I), vy = L * Math.sin(I);       // vy > 0 means pointing down
    const ex = Px + hx, ey = Py + vy;
    const down = state.inclination >= 0;

    let hatch = '';
    for (let x = 40; x <= 500; x += 20) {
      hatch += `<line x1="${x}" y1="${Py}" x2="${x - 11}" y2="${Py + 11}" stroke="#CBC5B4" stroke-width="1"/>`;
    }
    const arrow = (x1, y1, x2, y2, c, w, m) =>
      `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${c}" stroke-width="${w}" marker-end="url(#${m})"/>`;

    let body = '';
    body += `<rect x="0" y="${Py}" width="520" height="${340 - Py}" fill="#E4DFD2"/>` + hatch;
    body += `<line x1="0" y1="${Py}" x2="520" y2="${Py}" stroke="${INK}" stroke-width="1.2"/>`;
    body += `<text class="mut" x="14" y="${Py - 8}">horizon lokal</text>`;
    body += `<text class="mut" x="14" y="${Py + 30}">tanah</text>`;
    body += `<text class="mut" x="506" y="${Py - 8}" text-anchor="end">menuju utara magnet →</text>`;

    if (hx > 30) {
      body += arrow(Px, Py, Px + hx - 2, Py, TEAL, 2, 'm-teal');
      body += `<text x="${Px + hx / 2}" y="${Py + (down ? -10 : 22)}" text-anchor="middle" fill="${TEAL}" style="fill:${TEAL}">H ${fmt(state.h, 2)}</text>`;
    }
    if (Math.abs(vy) > 8) {
      const y2 = ey - Math.sign(vy) * 2;
      body += arrow(Px + hx, Py, Px + hx, y2, RUST, 2, 'm-rust');
      if (Math.abs(vy) > 34) {
        body += `<text x="${Px + hx + 12}" y="${Py + vy / 2 + 4}" style="fill:${RUST}">V ${fmt(state.v, 2)}</text>`;
      }
    }
    // total
    const len = Math.hypot(hx, vy) || 1;
    body += arrow(Px, Py, ex - (hx / len) * 3, ey - (vy / len) * 3, INK, 3, 'm-ink');
    body += `<text x="${ex + 12}" y="${ey + (down ? 20 : -12)}" font-weight="500">B ${fmt(state.total, 2)}</text>`;

    // inclination arc
    if (Math.abs(state.inclination) > 0.5) {
      const r = 70, ax = Px + r * Math.cos(I), ay = Py + r * Math.sin(I);
      body += `<path d="M ${Px + r} ${Py} A ${r} ${r} 0 0 ${down ? 1 : 0} ${ax} ${ay}" fill="none" stroke="${INK}" stroke-width="1"/>`;
    }

    body += `<text x="14" y="${Py + 84}" font-weight="500">I = ${fmt(state.inclination, 1)}°</text>`;
    body += `<text class="mut" x="14" y="${Py + 106}">sudut medan terhadap tanah</text>`;
    body += `<circle cx="${Px}" cy="${Py}" r="4.5" fill="${INK}"/>`;
    body += `<text class="mut" x="${Px - 10}" y="${Py + (down ? -10 : 20)}" text-anchor="end">kamu</text>`;

    const marker = (id, c) =>
      `<marker id="${id}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="${c}"/></marker>`;
    svg.innerHTML = `<defs>${marker('m-ink', INK)}${marker('m-teal', TEAL)}${marker('m-rust', RUST)}</defs>` + body;

    // note + relation
    const a = Math.abs(state.inclination);
    let note;
    if (a < 5) note = 'Dekat ekuator magnet, medan hampir sejajar tanah, jadi jarum yang bebas miring tetap hampir mendatar.';
    else if (a > 85) note = down
      ? 'Dekat kutub utara, medan menukik hampir tegak lurus ke dalam tanah.'
      : 'Dekat kutub selatan, medan keluar hampir tegak lurus dari tanah.';
    else if (down) note = 'Belahan utara: medan menembus tanah ke bawah, jadi ujung jarum yang mencari utara menukik di bawah horizon.';
    else note = 'Belahan selatan: medan keluar dari tanah dengan sudut miring, jadi ujung jarum yang mencari utara menunjuk di atas horizon.';
    document.getElementById('dip-note').textContent = note;

    let eq;
    if (Math.abs(state.lat) > 89.99) {
      eq = `φ = ${fmt(state.lat, 1)}°  →  I = ${state.lat > 0 ? '+' : '−'}90°`;
    } else {
      const t = Math.tan(state.lat * Math.PI / 180);
      eq = `tan I = 2 tan φ = 2 × tan(${fmt(state.lat, 1)}°) = ${fmt(2 * t, 3)}  →  I = ${fmt(state.inclination, 2)}°`;
    }
    document.getElementById('dip-eq').textContent = eq;
  }

  // ---- Model vs real ----
  function renderReality() {
    const set = (id, t) => { const e = document.getElementById(id); if (e) e.textContent = t; };
    set('cmp-model-total', fmt(state.total, 2));
    set('cmp-model-inc', fmt(state.inclination, 1));
    const rt = parseFloat(document.getElementById('real-total').value);
    const ri = parseFloat(document.getElementById('real-inc').value);
    set('cmp-diff-total', isNaN(rt) ? '—' : fmt(state.total - rt, 2));
    set('cmp-diff-inc', isNaN(ri) ? '—' : fmt(state.inclination - ri, 1));
    let note = 'Isi nilai nyata untuk melihat seberapa jauh model meleset.';
    if (!isNaN(ri)) {
      const eff = Math.atan(Math.tan(ri * Math.PI / 180) / 2) * 180 / Math.PI;
      note = `Inklinasi nyata ${fmt(ri, 1)}° setara dengan berada di lintang magnetik ${fmt(eff, 1)}° pada model dipol, sedangkan lintang yang kamu masukkan ${fmt(state.lat, 1)}°. Selisih ini mencerminkan sumbu miring dan bagian non-dipol.`;
    }
    set('cmp-note', note);
  }

  // ---- Worked calculation ----
  function renderSteps() {
    const el = document.getElementById('steps');
    if (!el) return;
    const R = 6371, lat = state.lat, alt = state.alt;
    const r = R + alt, f = Math.pow(R / r, 3);
    const ff = f.toFixed(4);
    const items = [
      ['Jarak dari pusat',
       `r = R + h = ${R} + ${num(alt)} = ${num(r)} km`,
       'Model mengukur dari pusat Bumi, bukan dari tanah.'],
      ['Pelemahan karena jarak',
       `(R / r)³ = (${R} / ${num(r)})³ = ${ff}`,
       'Medan dipol melemah sebanding pangkat tiga jarak. Jarak dua kali lipat berarti medan tinggal seperdelapan.'],
      ['Bagian horizontal',
       `H = B₀ · (R/r)³ · cos φ = 30 × ${ff} × cos(${fmt(lat, 1)}°) = ${fmt(state.h, 2)} µT`,
       'Terkuat di ekuator, karena cos 0° = 1, dan nol di kutub.'],
      ['Bagian vertikal',
       `V = 2B₀ · (R/r)³ · sin φ = 2 × 30 × ${ff} × sin(${fmt(lat, 1)}°) = ${fmt(state.v, 2)} µT`,
       'Angka 2 membuat medan di kutub dua kali lebih kuat daripada di ekuator. Positif berarti menunjuk ke bawah.'],
      ['Kuat total',
       `B = √(H² + V²) = √(${fmt(state.h, 2)}² + (${fmt(state.v, 2)})²) = ${fmt(state.total, 2)} µT`,
       'H dan V saling tegak lurus, jadi digabung dengan Pythagoras.'],
      ['Inklinasi',
       `I = atan2(V, H) = ${fmt(state.inclination, 2)}°`,
       'Kemiringan medan terhadap horizontal, persis sudut yang digambar di diagram.']
    ];
    el.innerHTML = items.map((it, i) =>
      `<li><span class="step-name">${i + 1}. ${it[0]}</span><code class="eq">${it[1]}</code><span class="why">${it[2]}</span></li>`
    ).join('');
  }

  // ---- Update chart + 3D on calc ----
  function updateEverything(focus3d = false) {
    const inputs = readInputs();
    state.lat = inputs.lat;
    state.lon = inputs.lon;
    state.alt = inputs.alt;

    const r = calcField(state.lat, state.alt);
    state.h = r.h; state.v = r.v; state.total = r.total; state.inclination = r.inc;

    // Readout
    document.getElementById('total-value').textContent = r.total.toFixed(2);
    document.getElementById('value-horizontal').textContent = r.h.toFixed(2);
    document.getElementById('value-vertical').textContent = r.v.toFixed(2);
    document.getElementById('value-inclination').textContent = r.inc.toFixed(2);
    document.getElementById('location-summary').textContent =
      `${state.lat}°, ${state.lon}° · ${state.alt} km di atas permukaan`;

    // Chart curves
    if (state.chart) {
      const lats = state.chart.data.labels;
      const H = [], V = [], T = [];
      for (const l of lats) {
        const rr = calcField(l, state.alt);
        H.push(rr.h); V.push(rr.v); T.push(rr.total);
      }
      state.chart.data.datasets[0].data = H;
      state.chart.data.datasets[1].data = V;
      state.chart.data.datasets[2].data = T;
      state.chart.data.datasets[3].data = [{ x: state.lat, y: r.h }];
      state.chart.data.datasets[4].data = [{ x: state.lat, y: r.v }];
      state.chart.data.datasets[5].data = [{ x: state.lat, y: r.total }];
      state.chart.update('none');
    }

    // Altitude chart
    if (state.chart2) {
      const xmax = state.alt <= 12000 ? 12000 : Math.ceil(state.alt / 5000) * 5000;
      const pts = [];
      for (let i = 0; i <= 60; i++) {
        const a = xmax * i / 60;
        pts.push({ x: a, y: calcField(state.lat, a).total });
      }
      state.chart2.options.scales.x.max = xmax;
      state.chart2.data.datasets[0].data = pts;
      state.chart2.data.datasets[1].data = [{ x: state.alt, y: r.total }];
      state.chart2.update('none');
    }

    // Explanations
    renderDip();
    renderSteps();
    renderReality();

    // 3D sync (if initialized)
    if (window.__sync3d) window.__sync3d(state.lat, state.lon, state.alt, focus3d);
  }

  // ---- Inline status message ----
  function flash(text, isError) {
    const el = document.getElementById('msg');
    el.textContent = text;
    el.classList.toggle('err', !!isError);
    clearTimeout(flash._t);
    flash._t = setTimeout(() => { el.textContent = ''; }, 4000);
  }

  // ---- Wire up buttons ----
  document.getElementById('btn-calc').addEventListener('click', () => {
    try { updateEverything(); }
    catch (e) { flash(e.message, true); }
  });

  document.getElementById('btn-save').addEventListener('click', async () => {
    try {
      const inputs = readInputs();
      const res = await fetch('/api/save', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(inputs)
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || 'Gagal menyimpan');
      flash(data.message, false);
    } catch (e) { flash(e.message, true); }
  });

  // ---- Tab switching ----
  document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('tab-active'));
      btn.classList.add('tab-active');
      const tab = btn.dataset.tab;
      ['2d', '3d', 'explain', 'reality', 'analysis'].forEach(t =>
        document.getElementById('tab-' + t).classList.toggle('hidden', tab !== t));

      if (tab === '3d') {
        if (window.__init3d) window.__init3d();
        setTimeout(() => { if (window.__resize3d) window.__resize3d(); }, 60);
      }
    });
  });

  // ---- Init ----
  // ---- Sliders and live inputs ----
  const ALT_MAX = 40000;   // slider is square-root scaled: fine steps near the ground
  const altToSlider = a => Math.round(1000 * Math.sqrt(Math.min(Math.max(a, 0), ALT_MAX) / ALT_MAX));
  const sliderToAlt = s => Math.round(ALT_MAX * Math.pow(s / 1000, 2));

  function liveUpdate() {
    try { updateEverything(); } catch (e) { /* ignore half-typed values */ }
  }

  function wireControls() {
    const $ = id => document.getElementById(id);
    $('range-lat').addEventListener('input', e => { $('input-lat').value = e.target.value; liveUpdate(); });
    $('range-alt').addEventListener('input', e => { $('input-alt').value = sliderToAlt(Number(e.target.value)); liveUpdate(); });
    $('input-lat').addEventListener('input', e => {
      const v = parseFloat(e.target.value);
      if (!isNaN(v)) $('range-lat').value = Math.min(90, Math.max(-90, v));
      liveUpdate();
    });
    $('input-alt').addEventListener('input', e => {
      const v = parseFloat(e.target.value);
      if (!isNaN(v)) $('range-alt').value = altToSlider(v);
      liveUpdate();
    });
    $('range-lon').addEventListener('input', e => { $('input-lon').value = e.target.value; liveUpdate(); });
    $('input-lon').addEventListener('input', e => {
      const v = parseFloat(e.target.value);
      if (!isNaN(v)) $('range-lon').value = Math.min(180, Math.max(-180, v));
      liveUpdate();
    });
    ['real-total', 'real-inc'].forEach(id => $(id).addEventListener('input', renderReality));
    $('range-lat').value = parseFloat($('input-lat').value) || 0;
    $('range-lon').value = parseFloat($('input-lon').value) || 0;
    $('range-alt').value = altToSlider(parseFloat($('input-alt').value) || 0);
  }

  window.addEventListener('DOMContentLoaded', () => {
    buildChart();
    buildChartAlt();
    wireControls();
    updateEverything();
  });
  </script>

  <!-- ============== THREE.JS 3D MODULE ============== -->
  
  <script>
  (function () {
    const svg = document.getElementById('theory-svg');
    if (!svg) return;
    const cx = 200, cy = 165, R = 52, S = 52;   // S = piksel per jari-jari Bumi
    const INK = '#1A1915', RUST = '#B8420F', TEAL = '#2F5D62';
    let out = '';
    // garis medan: r = L sin^2(theta), theta = kolatitude
    [1.6, 2.2, 3.0].forEach((L, k) => {
      [1, -1].forEach(side => {
        let d = '';
        for (let i = 0; i <= 80; i++) {
          const th = 0.16 + (Math.PI - 0.32) * i / 80;
          const r = L * Math.pow(Math.sin(th), 2);
          const x = cx + side * r * Math.sin(th) * S;
          const y = cy - r * Math.cos(th) * S;
          d += (i ? 'L' : 'M') + x.toFixed(1) + ' ' + y.toFixed(1);
        }
        out += `<path d="${d}" fill="none" stroke="${k === 1 ? TEAL : RUST}" stroke-width="1.4" opacity="${1 - k * 0.2}"/>`;
      });
    });
    out += `<line x1="${cx}" y1="${cy - 150}" x2="${cx}" y2="${cy + 150}" stroke="#5A564C" stroke-dasharray="4 4"/>`;
    out += `<circle cx="${cx}" cy="${cy}" r="${R}" fill="#E4DFD2" stroke="${INK}" stroke-width="1.4"/>`;
    out += `<rect x="${cx - 9}" y="${cy - 26}" width="18" height="26" fill="${RUST}"/><rect x="${cx - 9}" y="${cy}" width="18" height="26" fill="${TEAL}"/>`;
    out += `<text x="${cx + 14}" y="${cy - 150}" font-size="14" fill="#5A564C" font-family="IBM Plex Mono, monospace">sumbu dipol</text>`;
    out += `<text x="${cx}" y="${cy + 150}" font-size="14" text-anchor="middle" fill="#5A564C" font-family="IBM Plex Mono, monospace">masuk di utara · keluar di selatan</text>`;
    svg.innerHTML = out;
  })();
  </script>

  
  <script>
  (function () {
    const $ = id => document.getElementById(id);
    function showSim(el) {
      $('intro').classList.add('hidden');
      $('sim-app').classList.remove('hidden');
      if (el && el.dataset.lat !== undefined) {
        $('input-lat').value = el.dataset.lat;
        $('input-lon').value = el.dataset.lon;
        $('input-alt').value = el.dataset.alt;
        $('range-lat').value = el.dataset.lat;
        $('range-lon').value = el.dataset.lon;
        $('range-alt').value = altToSlider(parseFloat(el.dataset.alt));
      }
      window.scrollTo(0, 0);
      try { updateEverything(!!(el && el.dataset.lat !== undefined)); } catch (e) {}
      requestAnimationFrame(() => {
        if (state.chart) state.chart.resize();
        if (state.chart2) state.chart2.resize();
        window.dispatchEvent(new Event('resize'));
      });
    }
    function showIntro() {
      $('sim-app').classList.add('hidden');
      $('intro').classList.remove('hidden');
      window.scrollTo(0, 0);
    }
    document.querySelectorAll('[data-start]').forEach(b => b.addEventListener('click', () => showSim(b)));
    $('btn-intro').addEventListener('click', showIntro);
    window.__showSim = showSim;
  })();
  </script>

  
  <script>
  (function () {
    const $ = id => document.getElementById(id);
    const CITIES = [['Jakarta', -6.2, 106.8], ['Tokyo', 35.7, 139.7], ['London', 51.5, -0.1], ['Nairobi', -1.3, 36.8],
                    ['Sydney', -33.9, 151.2], ['Anchorage', 61.2, -149.9], ['Quito', -0.2, -78.5], ['Cape Town', -33.9, 18.4]];
    $('val-table').innerHTML = '<thead><tr><th>Lokasi</th><th>Lintang</th><th>Bujur</th><th>X utara (nT)</th><th>Y timur (nT)</th><th>Z bawah (nT)</th></tr></thead><tbody>' +
      CITIES.map((c, i) => `<tr><td>${c[0]}</td><td>${c[1]}</td><td>${c[2]}</td>` +
        ['x', 'y', 'z'].map(k => `<td><input id="v-${k}${i}" type="number" step="any"></td>`).join('') + '</tr>').join('') + '</tbody>';

    async function getJson(url, opt) {
      const r = await fetch(url, opt); const d = await r.json();
      if (!r.ok) throw new Error(d.error || 'Gagal');
      return d;
    }
    const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
    let placesChart = null;
    function analysisHtml(d) {
      const q = d.params;
      return `<table class="cmp"><thead><tr><th>Model</th><th>RMSE (nT)</th><th>Galat rata-rata F (%)</th></tr></thead><tbody>` +
        [['A: dipol sederhana', 'A'], ['B: IGRF-13 derajat 1', 'B'], ['C: hasil regresi dari data ini', 'C']]
          .map(r => `<tr><td>${r[0]}</td><td>${fmt(d.rmse[r[1]], 0)}</td><td>${fmt(d.mape[r[1]], 1)}</td></tr>`).join('') + '</tbody></table>' +
        `<p class="why">Regresi dari ${d.n} tempat: g₁⁰ = ${fmt(d.coef[0], 0)}, g₁¹ = ${fmt(d.coef[1], 0)}, h₁¹ = ${fmt(d.coef[2], 0)} nT, sehingga B₀ = ${fmt(q.B0_nT / 1000, 2)} µT, sumbu miring ${fmt(q.tilt_deg, 1)}°, kutub geomagnetik di ${fmt(q.pole_lat, 1)}° LU, ${fmt(q.pole_lon, 1)}° BT. ` +
        `Model dengan RMSE terkecil paling dekat dengan data nyata.</p>`;
    }
    $('btn-places').addEventListener('click', async () => {
      const names = $('places-input').value.split(/\n|;/).map(s => s.trim()).filter(Boolean);
      $('places-msg').textContent = 'Mencari lokasi dan menghitung…';
      try {
        const d = await getJson('/api/places', { method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ queries: names, alt: parseFloat($('places-alt').value) || 0, year: parseFloat($('places-year').value) || 2020 }) });
        const ok = d.results.filter(r => !r.error), bad = d.results.filter(r => r.error);
        const real = ok.length > 0 && ok.every(r => r.R);
        const pct = (m, r) => fmt((m - r.R.F) / r.R.F * 100, 1) + '%';
        $('places-table').innerHTML = real
          ? '<thead><tr><th>Tempat</th><th>Lintang</th><th>Bujur</th><th>F nyata (µT)</th><th>F model A</th><th>Galat A</th><th>F model B</th><th>Galat B</th><th>I nyata (°)</th><th>I A</th><th>I B</th></tr></thead><tbody>' +
            ok.map(r => `<tr><td>${esc(r.name)}</td><td>${fmt(r.lat, 2)}</td><td>${fmt(r.lon, 2)}</td><td>${fmt(r.R.F, 2)}</td><td>${fmt(r.A.F, 2)}</td><td>${pct(r.A.F, r)}</td><td>${fmt(r.B.F, 2)}</td><td>${pct(r.B.F, r)}</td><td>${fmt(r.R.I, 1)}</td><td>${fmt(r.A.I, 1)}</td><td>${fmt(r.B.I, 1)}</td></tr>`).join('') + '</tbody>'
          : '<thead><tr><th>Tempat</th><th>Lintang</th><th>Bujur</th><th>F model A (µT)</th><th>F model B (µT)</th><th>I model A (°)</th><th>I model B (°)</th><th>D model B (°)</th><th>Sumber</th></tr></thead><tbody>' +
            ok.map(r => `<tr><td>${esc(r.name)}</td><td>${fmt(r.lat, 2)}</td><td>${fmt(r.lon, 2)}</td><td>${fmt(r.A.F, 2)}</td><td>${fmt(r.B.F, 2)}</td><td>${fmt(r.A.I, 1)}</td><td>${fmt(r.B.I, 1)}</td><td>${fmt(r.B.D, 2)}</td><td>${esc(r.source)}</td></tr>`).join('') + '</tbody>';
        let msg = '';
        if (d.real_msg) msg += esc(d.real_msg) + ' ';
        if (ok.length > 1) {
          const key = real ? (r => r.R.F) : (r => r.B.F);
          const s = [...ok].sort((a, b) => key(b) - key(a));
          msg += `Medan ${real ? 'nyata' : 'model B'} terkuat di ${esc(s[0].name)} (${fmt(key(s[0]), 2)} µT), terlemah di ${esc(s[s.length - 1].name)} (${fmt(key(s[s.length - 1]), 2)} µT). `;
        }
        if (bad.length) msg += 'Gagal: ' + bad.map(b => `${esc(b.query)} (${esc(b.error)})`).join('; ');
        $('places-msg').innerHTML = msg + (d.analysis ? analysisHtml(d.analysis) : (real ? '<br>Isi minimal 3 tempat agar RMSE dan regresi dihitung.' : ''));
        const sets = [{ label: 'Model A (dipol sederhana)', data: ok.map(r => r.A.F), backgroundColor: '#2F5D62' },
                      { label: 'Model B (IGRF miring)', data: ok.map(r => r.B.F), backgroundColor: '#B8420F' }];
        if (real) sets.unshift({ label: 'Data nyata (IGRF penuh)', data: ok.map(r => r.R.F), backgroundColor: '#1A1915' });
        if (placesChart) placesChart.destroy();
        placesChart = new Chart($('chart-places'), { type: 'bar', data: { labels: ok.map(r => r.name), datasets: sets },
          options: { responsive: true, maintainAspectRatio: false,
            scales: { y: { beginAtZero: true, title: { display: true, text: 'Medan total (µT)' } } } } });
      } catch (e) { $('places-msg').textContent = e.message; }
    });
    $('btn-compare').addEventListener('click', async () => {
      try {
        const d = await getJson(`/api/compare?lat=${state.lat}&lon=${state.lon}&alt=${state.alt}`);
        const rows = [['Utara X (µT)', 'X'], ['Timur Y (µT)', 'Y'], ['Vertikal Z (µT)', 'Z'], ['Horizontal H (µT)', 'H'],
                      ['Total F (µT)', 'F'], ['Inklinasi I (°)', 'I'], ['Deklinasi D (°)', 'D']];
        $('cmp-ab').innerHTML = '<thead><tr><th></th><th>Model A (sederhana)</th><th>Model B (IGRF miring)</th></tr></thead><tbody>' +
          rows.map(r => `<tr><td>${r[0]}</td><td>${fmt(d.A[r[1]], 2)}</td><td>${fmt(d.B[r[1]], 2)}</td></tr>`).join('') + '</tbody>';
      } catch (e) { $('cmp-ab').innerHTML = '<tbody><tr><td>' + e.message + '</td></tr></tbody>'; }
    });
    $('btn-analyze').addEventListener('click', async () => {
      const rows = CITIES.map((c, i) => {
        const v = k => { const n = parseFloat($(`v-${k}${i}`).value); return isNaN(n) ? null : n; };
        return { name: c[0], lat: c[1], lon: c[2], x: v('x'), y: v('y'), z: v('z') };
      });
      try {
        const d = await getJson('/api/analyze', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ rows }) });
        const q = d.params;
        $('val-result').innerHTML =
          `<table class="cmp"><thead><tr><th>Model</th><th>RMSE (nT)</th></tr></thead><tbody>` +
          `<tr><td>A: dipol sederhana</td><td>${fmt(d.rmse.A, 0)}</td></tr>` +
          `<tr><td>B: IGRF-13 derajat 1</td><td>${fmt(d.rmse.B, 0)}</td></tr>` +
          `<tr><td>C: hasil regresi data kamu</td><td>${fmt(d.rmse.C, 0)}</td></tr></tbody></table>` +
          `<p class="why">Regresi dari ${d.n} lokasi: g₁⁰ = ${fmt(d.coef[0], 0)}, g₁¹ = ${fmt(d.coef[1], 0)}, h₁¹ = ${fmt(d.coef[2], 0)} nT. ` +
          `Maka B₀ = ${fmt(q.B0_nT / 1000, 2)} µT, sumbu miring ${fmt(q.tilt_deg, 1)}°, kutub geomagnetik di ${fmt(q.pole_lat, 1)}° LU, ${fmt(q.pole_lon, 1)}° BT.</p>` +
          `<table class="cmp"><thead><tr><th>Lokasi</th><th>F nyata (nT)</th><th>Selisih A</th><th>Selisih B</th><th>Selisih C</th></tr></thead><tbody>` +
          d.points.map(p => `<tr><td>${p.name}</td><td>${fmt(p.F_obs, 0)}</td><td>${fmt(p.dA, 0)}</td><td>${fmt(p.dB, 0)}</td><td>${fmt(p.dC, 0)}</td></tr>`).join('') + '</tbody></table>';
      } catch (e) { $('val-result').textContent = e.message; }
    });
    $('btn-hist').addEventListener('click', async () => {
      try {
        const d = await getJson('/api/history');
        $('hist-result').textContent = `${d.n} baris tersimpan. Medan total rata-rata ${fmt(d.mean, 2)} µT (simpangan baku ${fmt(d.std, 2)}), minimum ${fmt(d.min, 2)}, maksimum ${fmt(d.max, 2)} µT, lintang ${fmt(d.lat_min, 1)}° sampai ${fmt(d.lat_max, 1)}°.`;
      } catch (e) { $('hist-result').textContent = e.message; }
    });
  })();
  </script>

  
  <script>
  (function () {
    const $ = id => document.getElementById(id);

    /* ---- Kuis ---- */
    const QUIZ = [
      { q: 'Di model dipol, di mana medan magnet total paling kuat di permukaan?', o: ['Ekuator magnet', 'Lintang 45°', 'Kutub magnet', 'Sama di mana-mana'], a: 2, e: 'B = B₀√(1 + 3 sin²φ) mencapai maksimum 2B₀ = 60 µT di kutub.' },
      { q: 'Jarak dari pusat Bumi dijadikan dua kali lipat. Medan dipol menjadi…', o: ['1/2', '1/4', '1/8', 'Tetap'], a: 2, e: 'Medan dipol turun sebagai 1/r³, jadi (1/2)³ = 1/8.' },
      { q: 'Berapa inklinasi di ekuator magnet?', o: ['0°', '45°', '90°', '−90°'], a: 0, e: 'tan I = 2 tan φ. Untuk φ = 0, I = 0°: medan sejajar tanah.' },
      { q: 'Komponen mana yang bernilai nol di kutub magnet?', o: ['Vertikal Z', 'Horizontal H', 'Total F', 'Tidak ada'], a: 1, e: 'H = B₀ f cos φ dan cos 90° = 0, sehingga medan tegak lurus tanah.' },
      { q: 'Mengapa model dipol sederhana (A) memiliki galat terbesar?', o: ['Karena satuannya nT', 'Sumbu dianggap lurus dan bagian non-dipol diabaikan', 'Karena memakai data tahun 2020', 'Karena ketinggian selalu 0'], a: 1, e: 'Sumbu dipol Bumi miring sekitar 9,4° dan ada bagian non-dipol, misalnya Anomali Atlantik Selatan.' },
    ];
    let score = 0, answered = 0;
    function buildQuiz() {
      score = 0; answered = 0; $('quiz-score').textContent = 'Skor: 0 / 5';
      $('quiz').innerHTML = QUIZ.map((x, i) => `<div class="qz"><p><b>${i + 1}.</b> ${x.q}</p><div class="qo">` +
        x.o.map((t, j) => `<button type="button" data-q="${i}" data-o="${j}">${t}</button>`).join('') + '</div><p class="qe"></p></div>').join('');
    }
    $('quiz').addEventListener('click', e => {
      const b = e.target.closest('button'); if (!b) return;
      const x = QUIZ[+b.dataset.q], card = b.closest('.qz');
      if (card.dataset.done) return; card.dataset.done = 1;
      const right = +b.dataset.o === x.a;
      b.classList.add(right ? 'ok' : 'bad');
      if (!right) card.querySelectorAll('button')[x.a].classList.add('ok');
      card.querySelector('.qe').textContent = (right ? 'Benar. ' : 'Belum tepat. ') + x.e;
      score += right ? 1 : 0; answered++;
      $('quiz-score').textContent = `Skor: ${score} / 5` + (answered === 5 ? ' · selesai' : '');
    });
    $('quiz-reset').addEventListener('click', buildQuiz);
    buildQuiz();

    /* ---- Status sistem ---- */
    $('btn-status').addEventListener('click', async () => {
      try {
        const d = await (await fetch('/api/status')).json();
        $('status-out').textContent = `Server aktif (${d.time}). NumPy ${d.numpy}. Data nyata IGRF: ${d.igrf ? 'aktif' : 'belum aktif (pip install pyIGRF14)'}. Baris CSV tersimpan: ${d.csv_rows}.`;
      } catch (e) { $('status-out').textContent = 'Server tidak merespons.'; }
    });

    /* ---- Panduan interaktif ---- */
    const STEPS = [
      { sel: '#input-lat', t: 'Masukkan lokasi', d: 'Ketik lintang, bujur, dan ketinggian. Hasil langsung diperbarui.' },
      { sel: '#range-lon', t: 'Atau geser slider', d: 'Slider lintang, bujur, dan ketinggian mengubah angka sambil Anda melihat hasilnya berubah.' },
      { sel: '#btn-calc', t: 'Hitung ulang', d: 'Menghitung ulang dan memperbarui semua grafik.' },
      { sel: '.total', t: 'Medan total', d: 'Kuat medan total (µT). Di bawahnya ada komponen horizontal, vertikal, dan inklinasi.' },
      { sel: '#sim-app .tabs', t: 'Tab visual', d: 'Grafik 2D, Globe 3D, Penjelasan langkah hitung, dan Validasi vs IGRF.' },
      { sel: '#btn-save', t: 'Simpan data', d: 'Simpan hasil ke CSV untuk laporan, lalu unduh.' },
      { tab: 'analysis', sel: '#btn-places', t: 'Bandingkan tempat', d: 'Ketik nama kota di tab Validasi vs IGRF untuk membandingkan model dengan data nyata IGRF.' },
      { sel: '#btn-intro', t: 'Kembali ke pengantar', d: 'Teori, rumus, kuis, dan pusat bantuan ada di halaman pengantar.' },
    ];
    let hl, box, ti = 0;
    function ensure() {
      if (hl) return;
      hl = document.createElement('div'); hl.id = 'tour-hl';
      box = document.createElement('div'); box.id = 'tour-box';
      document.body.append(hl, box);
      box.addEventListener('click', e => {
        const a = e.target.dataset.a; if (!a) return;
        if (a === 'x') closeTour(); else if (a === 'n') (ti + 1 < STEPS.length ? step(ti + 1) : closeTour()); else step(ti - 1);
      });
    }
    function closeTour() { hl.style.display = 'none'; box.style.display = 'none'; }
    function step(i) {
      ti = i; const s = STEPS[i];
      if (s.tab) document.querySelector(`[data-tab="${s.tab}"]`).click();
      const el = document.querySelector(s.sel);
      el.scrollIntoView({ block: 'center' });
      setTimeout(() => {
        const r = el.getBoundingClientRect(), pad = 8;
        hl.style.display = 'block';
        hl.style.left = (r.left - pad) + 'px'; hl.style.top = (r.top - pad) + 'px';
        hl.style.width = (r.width + 2 * pad) + 'px'; hl.style.height = (r.height + 2 * pad) + 'px';
        box.innerHTML = `<h4>${i + 1}/${STEPS.length} · ${s.t}</h4><p>${s.d}</p><div class="tb"><span></span>` +
          (i ? '<button class="btn btn-sm" data-a="p">Sebelumnya</button>' : '') +
          `<button class="btn btn-sm btn-primary" data-a="n">${i + 1 < STEPS.length ? 'Berikutnya' : 'Selesai'}</button><button class="btn btn-sm" data-a="x">Tutup</button></div>`;
        box.style.display = 'block';
        const bw = box.offsetWidth, bh = box.offsetHeight;
        let top = r.bottom + pad + 14;
        if (top + bh > innerHeight - 10) top = Math.max(10, r.top - pad - 14 - bh);
        box.style.top = top + 'px';
        box.style.left = Math.min(Math.max(10, r.left), innerWidth - bw - 10) + 'px';
      }, 180);
    }
    document.querySelectorAll('[data-tour]').forEach(b => b.addEventListener('click', () => { ensure(); window.__showSim(null); setTimeout(() => step(0), 200); }));

    /* ---- Bagikan: tautan dan kartu PNG ---- */
    $('btn-link').addEventListener('click', async () => {
      const u = `${location.origin}${location.pathname}?lat=${state.lat}&lon=${state.lon}&alt=${state.alt}`;
      try { await navigator.clipboard.writeText(u); $('msg').textContent = 'Tautan disalin: ' + u; }
      catch (e) { window.prompt('Salin tautan ini:', u); }
    });
    $('btn-card').addEventListener('click', () => {
      const c = document.createElement('canvas'); c.width = 1200; c.height = 630;
      const g = c.getContext('2d');
      g.fillStyle = '#F6F3EA'; g.fillRect(0, 0, 1200, 630);
      g.strokeStyle = '#1A1915'; g.lineWidth = 4; g.strokeRect(20, 20, 1160, 590);
      g.fillStyle = '#1A1915'; g.font = '500 28px monospace'; g.fillText('MEDAN MAGNET BUMI · MODEL DIPOL', 60, 85);
      g.font = '500 34px monospace'; g.fillText(`Lintang ${fmt(state.lat, 2)}°   Bujur ${fmt(state.lon, 2)}°   Tinggi ${fmt(state.alt, 0)} km`, 60, 150);
      g.fillStyle = '#B8420F'; g.font = '400 170px serif'; g.fillText(fmt(state.total, 2), 60, 340);
      g.fillStyle = '#5A564C'; g.font = '500 34px monospace'; g.fillText('µT (medan total)', 60, 395);
      g.fillStyle = '#1A1915'; g.font = '500 38px monospace';
      g.fillText(`Horizontal  ${fmt(state.h, 2)} µT`, 60, 480);
      g.fillText(`Vertikal    ${fmt(state.v, 2)} µT`, 60, 535);
      g.fillText(`Inklinasi   ${fmt(state.inclination, 2)}°`, 60, 590);
      const a = document.createElement('a'); a.download = 'medan-magnet.png'; a.href = c.toDataURL('image/png'); a.click();
    });

    /* ---- Buka simulasi dari tautan bersama ---- */
    window.addEventListener('load', () => {
      const q = new URLSearchParams(location.search);
      const lat = parseFloat(q.get('lat')), lon = parseFloat(q.get('lon')), alt = parseFloat(q.get('alt') || '0');
      if (isFinite(lat) && isFinite(lon) && isFinite(alt) && Math.abs(lat) <= 90 && Math.abs(lon) <= 180 && alt >= 0)
        window.__showSim({ dataset: { lat: String(lat), lon: String(lon), alt: String(alt) } });
    });
  })();
  </script>

  <script type="importmap">
  {
    "imports": {
      "three": "https://unpkg.com/three@0.160.0/build/three.module.js",
      "three/addons/": "https://unpkg.com/three@0.160.0/examples/jsm/"
    }
  }
  </script>

  <script type="module">
  import * as THREE from 'three';
  import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

  const container = document.getElementById('three-container');
  const statusEl  = document.getElementById('three-status');

  let scene, camera, renderer, controls;
  let earthGroup, globeMesh, continentsGroup, fieldGroup, particleObj, pulseGeo;
  let locationMarker, locationLabel, locationLabelCanvas, locationLabelTex, fieldArrow;
  let labelPanel;

  // ----- Constants -----
  const GLOBE_R = 0.94;
  const LINE_R  = 0.947;
  const FIELD_LINE_L = [1.28, 1.55, 1.90, 2.35, 2.75];
  const FIELD_LINE_PHI_STEPS = 10;
  const FIELD_LINE_THETA_STEPS = 160;
  const PARTICLES_PER_LINE = 3;

  let fieldPaths = [];       // [Vector3[]]
  let particlePositions;     // Float32Array
  let flowRunning = true;
  let spinning = false;
  let initialized = false;
  let t0 = performance.now();

  // ----- Helpers: coordinate transform to THREE (Y-up) -----
  // (x, y, z) original  ->  (x, z, -y) three.js
  function llToThree(lat, lon, r) {
    const latR = lat * Math.PI / 180;
    const lonR = lon * Math.PI / 180;
    const x = r * Math.cos(latR) * Math.cos(lonR);
    const y = r * Math.cos(latR) * Math.sin(lonR);
    const z = r * Math.sin(latR);
    return new THREE.Vector3(x, z, -y);
  }

  // ----- Build field-line geometry -----
  function buildFieldPaths() {
    const paths = [];
    for (const L of FIELD_LINE_L) {
      const thetaMin = Math.asin(Math.sqrt(1 / L));
      const thetaStart = Math.PI - thetaMin;  // south footpoint
      const thetaEnd   = thetaMin;            // north footpoint
      for (let i = 0; i < FIELD_LINE_PHI_STEPS; i++) {
        const phi = 2 * Math.PI * i / FIELD_LINE_PHI_STEPS;
        const pts = [];
        for (let j = 0; j < FIELD_LINE_THETA_STEPS; j++) {
          const theta = thetaStart + (thetaEnd - thetaStart) * j / (FIELD_LINE_THETA_STEPS - 1);
          const r = L * Math.sin(theta) ** 2;
          const x = r * Math.sin(theta) * Math.cos(phi);
          const y = r * Math.sin(theta) * Math.sin(phi);
          const z = r * Math.cos(theta);
          pts.push(new THREE.Vector3(x, z, -y));
        }
        paths.push(pts);
      }
    }
    return paths;
  }

  // ----- Circle sprite texture for particles -----
  function makeCircleTexture() {
    const c = document.createElement('canvas');
    c.width = c.height = 64;
    const ctx = c.getContext('2d');
    const grad = ctx.createRadialGradient(32, 32, 0, 32, 32, 32);
    grad.addColorStop(0, 'rgba(26,25,21,1)');
    grad.addColorStop(0.5, 'rgba(184,66,15,1)');
    grad.addColorStop(1, 'rgba(184,66,15,0)');
    ctx.fillStyle = grad;
    ctx.beginPath(); ctx.arc(32, 32, 32, 0, Math.PI * 2); ctx.fill();
    return new THREE.CanvasTexture(c);
  }

  // ----- Build continent line segments -----
  function buildContinents() {
    const group = new THREE.Group();
    const mat = new THREE.LineBasicMaterial({ color: 0x1A1915, transparent: true, opacity: 0.95 });
    for (const name in CONTINENTS) {
      const coords = CONTINENTS[name];
      let seg = [];
      const flush = () => {
        if (seg.length > 1) {
          const geo = new THREE.BufferGeometry().setFromPoints(seg);
          group.add(new THREE.Line(geo, mat));
        }
        seg = [];
      };
      for (const [lon, lat] of coords) {
        if (lon === null || lat === null) { flush(); continue; }
        seg.push(llToThree(lat, lon, LINE_R));
      }
      flush();
    }
    return group;
  }

  // ----- Build grid lines (lat/lon) -----
  function buildGrid() {
    const group = new THREE.Group();
    const mat = new THREE.LineBasicMaterial({ color: 0x1A1915, transparent: true, opacity: 0.12 });
    // Latitude circles every 30°
    for (let lat = -60; lat <= 60; lat += 30) {
      const pts = [];
      for (let lon = -180; lon <= 180; lon += 5) {
        pts.push(llToThree(lat, lon, 0.943));
      }
      group.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), mat));
    }
    // Longitude meridians every 30°
    for (let lon = -180; lon < 180; lon += 30) {
      const pts = [];
      for (let lat = -90; lat <= 90; lat += 5) {
        pts.push(llToThree(lat, lon, 0.943));
      }
      group.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), mat));
    }
    return group;
  }

  // ----- Build equator line -----
  function buildEquator() {
    const pts = [];
    for (let lon = -180; lon <= 180; lon += 2) {
      pts.push(llToThree(0, lon, 0.951));
    }
    const mat = new THREE.LineDashedMaterial({
      color: 0xB8420F, dashSize: 0.04, gapSize: 0.03, transparent: true, opacity: 0.7
    });
    const line = new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), mat);
    line.computeLineDistances();
    return line;
  }

  // ----- Build field lines -----
  function buildFieldLines() {
    const group = new THREE.Group();
    fieldPaths = buildFieldPaths();
    for (let p = 0; p < fieldPaths.length; p++) {
      const pts = fieldPaths[p];
      const L_idx = Math.floor(p / FIELD_LINE_PHI_STEPS);
      const L = FIELD_LINE_L[L_idx];
      const mat = new THREE.LineBasicMaterial({
        color: 0xB8420F,
        transparent: true,
        opacity: L > 1.9 ? 0.65 : 0.35,
        linewidth: 1,
      });
      const geo = new THREE.BufferGeometry().setFromPoints(pts);
      group.add(new THREE.Line(geo, mat));
    }
    return group;
  }

  // ----- Build particle system for field flow -----
  function buildParticles() {
    const n = fieldPaths.length * PARTICLES_PER_LINE;
    particlePositions = new Float32Array(n * 3);
    pulseGeo = new THREE.BufferGeometry();
    pulseGeo.setAttribute('position', new THREE.BufferAttribute(particlePositions, 3));

    const mat = new THREE.PointsMaterial({
      color: 0xFFFFFF,
      size: 0.055,
      map: makeCircleTexture(),
      transparent: true,
      depthWrite: false,
      blending: THREE.NormalBlending,
      sizeAttenuation: true,
    });

    const pts = new THREE.Points(pulseGeo, mat);
    return pts;
  }

  // ----- Label sprite (canvas) -----
  function makeLabelSprite() {
    locationLabelCanvas = document.createElement('canvas');
    locationLabelCanvas.width = 512;
    locationLabelCanvas.height = 128;
    locationLabelTex = new THREE.CanvasTexture(locationLabelCanvas);
    const mat = new THREE.SpriteMaterial({ map: locationLabelTex, transparent: true, depthTest: false });
    const sprite = new THREE.Sprite(mat);
    sprite.scale.set(0.75, 0.19, 1);
    return sprite;
  }

  function drawLabel(text) {
    const c = locationLabelCanvas;
    const ctx = c.getContext('2d');
    ctx.clearRect(0, 0, c.width, c.height);
    ctx.font = '500 46px "IBM Plex Mono", monospace';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.lineWidth = 6;
    ctx.strokeStyle = 'rgba(238,234,224,0.95)';
    ctx.fillStyle = '#1A1915';
    ctx.strokeText(text, c.width / 2, c.height / 2);
    ctx.fillText(text, c.width / 2, c.height / 2);
    locationLabelTex.needsUpdate = true;
  }

  // ----- Init Three.js -----
  function init3D() {
    if (initialized) return;
    initialized = true;

    const w = container.clientWidth || 900;
    const h = container.clientHeight || 620;

    scene = new THREE.Scene();

    camera = new THREE.PerspectiveCamera(45, w / h, 0.1, 100);
    camera.position.set(4.4, 3.0, 4.4);

    renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.setSize(w, h);
    renderer.toneMapping = THREE.NoToneMapping;
    renderer.toneMappingExposure = 1.1;
    container.appendChild(renderer.domElement);

    controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.08;
    controls.minDistance = 1.8;
    controls.maxDistance = 14;
    controls.autoRotateSpeed = 1.2;

    // Lights
    scene.add(new THREE.AmbientLight(0xffffff, 0.8));
    const dir = new THREE.DirectionalLight(0xffffff, 0.3);
    dir.position.set(5, 3, 4);
    scene.add(dir);
    const back = new THREE.DirectionalLight(0xffffff, 0.12);
    back.position.set(-4, -2, -4);
    scene.add(back);

    earthGroup = new THREE.Group();
    scene.add(earthGroup);

    // Globe
    const sphereGeo = new THREE.SphereGeometry(GLOBE_R, 72, 48);
    const sphereMat = new THREE.MeshStandardMaterial({
      color: 0xD9D2BF,
      emissive: 0x000000,
      emissiveIntensity: 0.0,
      roughness: 1.0,
      metalness: 0.0,
    });
    globeMesh = new THREE.Mesh(sphereGeo, sphereMat);
    earthGroup.add(globeMesh);

    // Continents + grid + equator
    continentsGroup = buildContinents();
    earthGroup.add(continentsGroup);
    earthGroup.add(buildGrid());
    earthGroup.add(buildEquator());

    // Field lines group
    fieldGroup = buildFieldLines();
    earthGroup.add(fieldGroup);

    // Particles
    particleObj = buildParticles();
    earthGroup.add(particleObj);

    // Location marker (small sphere)
    const markerGeo = new THREE.SphereGeometry(0.022, 16, 16);
    const markerMat = new THREE.MeshBasicMaterial({ color: 0x1A1915 });
    locationMarker = new THREE.Mesh(markerGeo, markerMat);
    earthGroup.add(locationMarker);

    // Halo ring around the marker
    const ringGeo = new THREE.RingGeometry(0.03, 0.045, 32);
    const ringMat = new THREE.MeshBasicMaterial({
      color: 0x1A1915, side: THREE.DoubleSide, transparent: true, opacity: 0.7
    });
    const ring = new THREE.Mesh(ringGeo, ringMat);
    locationMarker.add(ring);
    locationMarker.userData.ring = ring;

    // Label
    locationLabel = makeLabelSprite();
    earthGroup.add(locationLabel);
    drawLabel('(-6.2°, 106.8°)');

    // Field arrow (created empty, replaced on sync)
    fieldArrow = null;

    // Pole labels (small canvas sprites)
    makePoleLabel('N', new THREE.Vector3(0, 1.15, 0));
    makePoleLabel('S', new THREE.Vector3(0, -1.15, 0));

    // Set status
    statusEl.textContent = 'Seret untuk memutar, gulir untuk zoom';

    // Buttons
    document.getElementById('btn-spin').addEventListener('click', () => {
      spinning = !spinning;
      controls.autoRotate = spinning;
      document.getElementById('btn-spin').textContent = spinning ? 'Hentikan putaran' : 'Putar globe';
    });
    document.getElementById('btn-flow').addEventListener('click', () => {
      flowRunning = !flowRunning;
      document.getElementById('btn-flow').textContent = flowRunning ? 'Jeda aliran' : 'Lanjutkan aliran';
    });
    document.getElementById('btn-focus').addEventListener('click', () => {
      const latR = state.lat * Math.PI / 180;
      const lonR = state.lon * Math.PI / 180;
      const d = 3.6;
      camera.position.set(
        d * Math.cos(latR) * Math.cos(lonR),
        d * Math.sin(latR),
        -d * Math.cos(latR) * Math.sin(lonR)
      );
      controls.target.set(0, 0, 0);
      controls.update();
    });
    document.getElementById('btn-reset').addEventListener('click', () => {
      camera.position.set(4.4, 3.0, 4.4);
      controls.target.set(0, 0, 0);
      controls.update();
    });

    // Animation loop
    animate();

    // Resize
    window.addEventListener('resize', () => {
      if (!renderer) return;
      const w = container.clientWidth, h = container.clientHeight;
      renderer.setSize(w, h);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
    });
  }

  function makePoleLabel(text, pos) {
    const c = document.createElement('canvas');
    c.width = 256; c.height = 128;
    const ctx = c.getContext('2d');
    ctx.font = '500 64px "IBM Plex Mono", monospace';
    ctx.fillStyle = '#5A564C';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(text, 128, 64);
    const tex = new THREE.CanvasTexture(c);
    const mat = new THREE.SpriteMaterial({ map: tex, transparent: true, depthTest: false });
    const s = new THREE.Sprite(mat);
    s.position.copy(pos);
    s.scale.set(0.22, 0.11, 1);
    earthGroup.add(s);
  }

  // ----- Sync location marker, label, local field arrow -----
  function sync3D(lat, lon, alt, focusCamera = false) {
    if (!earthGroup) return;

    // Position marker slightly above surface
    const rPos = 0.958;
    const pos = llToThree(lat, lon, rPos);
    locationMarker.position.copy(pos);

    // Label position (a little above marker)
    locationLabel.position.copy(pos.clone().multiplyScalar(1.13));
    drawLabel(`(${lat.toFixed(1)}°, ${lon.toFixed(1)}°)`);

    // Local field vector
    const latR = lat * Math.PI / 180;
    const lonR = lon * Math.PI / 180;

    // North tangent (Three.js coords)
    const nHat = new THREE.Vector3(
      -Math.sin(latR) * Math.cos(lonR),
      Math.cos(latR),
      Math.sin(latR) * Math.sin(lonR)
    );
    // Radial outward (Three.js coords)
    const rHat = new THREE.Vector3(
      Math.cos(latR) * Math.cos(lonR),
      Math.sin(latR),
      -Math.cos(latR) * Math.sin(lonR)
    );

    // Recompute field here (matches backend)
    const R = 6371.0, Eq = 30.0;
    const d = R + alt;
    const factor = Math.pow(R / d, 3);
    const hh = Eq * factor * Math.cos(latR);
    const vv = 2 * Eq * factor * Math.sin(latR);

    const bVec = nHat.clone().multiplyScalar(hh).sub(rHat.clone().multiplyScalar(vv));
    if (bVec.length() > 1e-9) bVec.normalize().multiplyScalar(0.34);

    // Remove old arrow
    if (fieldArrow) {
      earthGroup.remove(fieldArrow);
      fieldArrow.traverse(o => {
        if (o.geometry) o.geometry.dispose();
        if (o.material) o.material.dispose();
      });
    }

    if (bVec.length() > 1e-6) {
      fieldArrow = new THREE.ArrowHelper(
        bVec.clone().normalize(), pos, 0.34, 0x2F5D62, 0.08, 0.045
      );
      earthGroup.add(fieldArrow);
    }

    if (focusCamera) {
      const dist = 3.6;
      camera.position.set(
        dist * Math.cos(latR) * Math.cos(lonR),
        dist * Math.sin(latR),
        -dist * Math.cos(latR) * Math.sin(lonR)
      );
      controls.target.set(0, 0, 0);
      controls.update();
    }
  }

  // ----- Animate -----
  function animate() {
    requestAnimationFrame(animate);

    if (flowRunning && fieldPaths.length) {
      const t = (performance.now() - t0) / 1000; // seconds
      // 40 index steps per second → full path in ~4s
      const step = t * 40;
      const nPaths = fieldPaths.length;
      for (let p = 0; p < nPaths; p++) {
        const path = fieldPaths[p];
        const pathLen = path.length;
        for (let k = 0; k < PARTICLES_PER_LINE; k++) {
          const idx = ((step + k * pathLen / PARTICLES_PER_LINE) % pathLen + pathLen) % pathLen;
          const i0 = Math.floor(idx);
          const pt = path[i0];
          const off = (p * PARTICLES_PER_LINE + k) * 3;
          particlePositions[off]     = pt.x;
          particlePositions[off + 1] = pt.y;
          particlePositions[off + 2] = pt.z;
        }
      }
      pulseGeo.attributes.position.needsUpdate = true;
    }

    // Pulse the marker ring
    if (locationMarker && locationMarker.userData.ring) {
      const t = (performance.now() - t0) / 1000;
      const s = 1 + 0.5 * Math.abs(Math.sin(t * 1.6));
      locationMarker.userData.ring.scale.setScalar(s);
      locationMarker.userData.ring.material.opacity = Math.max(0, 0.7 - (s - 1) * 1.4);
    }

    controls.update();
    renderer.render(scene, camera);
  }

  // ----- Exports -----
  window.__init3d  = init3D;
  window.__sync3d  = sync3D;
  window.__resize3d = () => {
    if (!renderer) return;
    const w = container.clientWidth, h = container.clientHeight;
    renderer.setSize(w, h);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
  };
  </script>
<script>
window.addEventListener('load', function () {
  if (location.hash !== '#validasi' || !window.__showSim) return;
  window.__showSim();
  var tab = document.querySelector('[data-tab="analysis"]');
  if (tab) { tab.click(); tab.scrollIntoView(); }
});
</script>
</body>
</html>
"""


# ==========================================
# FLASK ROUTES
# ==========================================
@app.route("/")
def index():
    return render_template_string(
        HTML_TEMPLATE,
        continents_json=json.dumps(_clean_continents())
    )



FLOWCHART_PAGE = """<!DOCTYPE html>
<html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Flowchart · Medan Magnet Bumi</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;1,6..72,400&display=swap" rel="stylesheet">

<style>
:root {
  --paper: #EEEAE0;
  --paper-2: #E4DFD2;
  --ink: #1A1915;
  --ink-2: #5A564C;
  --rule: #CBC5B4;
  --rust: #B8420F;
  --teal: #2F5D62;
  --dark: #14130F;
  --serif: 'Newsreader', 'Iowan Old Style', Georgia, serif;
  --mono: 'IBM Plex Mono', ui-monospace, Menlo, Consolas, monospace;
}
* { box-sizing: border-box; margin: 0; padding: 0; }
body { background: var(--paper); color: var(--ink); font: 17px/1.55 var(--mono, ui-monospace, Consolas, monospace); }
.wrap { max-width: 1400px; margin: 0 auto; padding: 0 4vw 70px; }
.top { display: flex; flex-wrap: wrap; gap: 12px; padding: 18px 0; border-bottom: 1px solid var(--ink); align-items: center; }
.top .eyebrow { margin-right: auto; font-size: 14px; text-transform: uppercase; letter-spacing: .14em; color: var(--ink-2, #5A564C); }
.btn { font: 500 15px var(--mono, monospace); text-transform: uppercase; letter-spacing: .08em; padding: 14px 20px; border: 1px solid var(--ink); color: var(--ink); text-decoration: none; background: none; }
.btn-primary { background: var(--ink); color: var(--paper); }
h1 { font-family: var(--serif, Georgia, serif); font-weight: 400; font-size: clamp(2.2rem, 5vw, 3.8rem); line-height: 1.05; margin: 40px 0 14px; letter-spacing: -.02em; }
h1 em { color: var(--rust, #B8420F); }
.lead { font-family: var(--serif, Georgia, serif); font-size: 1.5rem; color: var(--ink-2, #5A564C); max-width: 62ch; margin-bottom: 30px; }
figure { background: #fff; border: 1px solid var(--ink); padding: 14px; }
figure img { width: 100%; height: auto; display: block; }
figure svg { width: 100%; max-width: 860px; height: auto; display: block; margin: 0 auto; }
figcaption { font-family: var(--serif, Georgia, serif); font-style: italic; font-size: 1.15rem; color: var(--ink-2, #5A564C); margin-top: 10px; }
h2 { font-family: var(--serif, Georgia, serif); font-weight: 400; font-size: 2.2rem; margin: 46px 0 14px; }
ol { padding-left: 26px; font-family: var(--serif, Georgia, serif); font-size: 1.35rem; line-height: 1.5; }
li { margin-bottom: 10px; }
code { font-family: var(--mono, monospace); font-size: .85em; color: var(--rust, #B8420F); }
table { width: 100%; border-collapse: collapse; }
th, td { text-align: left; padding: 10px 12px; border-bottom: 1px solid var(--rule, #CFC9B8); font-size: 17px; }
th { font-size: 14px; text-transform: uppercase; letter-spacing: .1em; color: var(--ink-2, #5A564C); font-weight: 400; }
.note { margin-top: 26px; padding: 16px 20px; border-left: 3px solid var(--rust, #B8420F); background: rgba(0,0,0,.04); font-family: var(--serif, Georgia, serif); font-size: 1.25rem; }
</style></head><body><div class="wrap">
<div class="top"><span class="eyebrow">Perancangan algoritma</span>
<a class="btn" href="/flowchart.jpg" download="flowchart-medan-magnet-bumi.jpg">Unduh gambar</a>
<a class="btn btn-primary" href="/">&larr; Kembali ke aplikasi</a></div>
<h1>Diagram alir <em>perhitungan dan validasi</em> medan magnet Bumi</h1>
<p class="lead">Dua diagram: Diagram 1 untuk perhitungan medan di satu lokasi, Diagram 2 untuk validasi model dengan data IGRF.</p>
<figure><a href="/flowchart.jpg" target="_blank" rel="noopener"><img src="/flowchart.jpg" alt="Diagram alir kalkulasi dan visualisasi medan magnet Bumi"></a>
<figcaption>Diagram 1: perhitungan medan dengan model dipol sederhana. Klik gambar untuk ukuran penuh.</figcaption></figure>
<h2>Diagram 2: validasi dengan IGRF</h2>
<figure><svg viewBox="0 0 820 780" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Diagram alir validasi model dipol dengan IGRF"><defs><marker id="ar" markerWidth="10" markerHeight="8" refX="9" refY="4" orient="auto"><path d="M0,0 L10,4 L0,8 z" fill="#1A1915"/></marker></defs><rect width="820" height="780" fill="#FFFDF6"/><rect x="60.0" y="15.0" width="480" height="50" rx="25" fill="#A9BC8C" stroke="#1A1915" stroke-width="1.5"/><text x="300" y="45" text-anchor="middle" font-size="15" font-family="Arial, sans-serif" fill="#1A1915">Mulai: pengguna mengetik nama tempat</text><line x1="300" y1="65" x2="300" y2="98" stroke="#1A1915" stroke-width="1.5" marker-end="url(#ar)"/><rect x="60.0" y="98.0" width="480" height="64" rx="8" fill="#E7DCCF" stroke="#1A1915" stroke-width="1.5"/><text x="300" y="125" text-anchor="middle" font-size="15" font-family="Arial, sans-serif" fill="#1A1915">Cari koordinat setiap tempat</text><text x="300" y="145" text-anchor="middle" font-size="15" font-family="Arial, sans-serif" fill="#1A1915">(koordinat langsung, database lokal, OpenStreetMap)</text><line x1="300" y1="162" x2="300" y2="195" stroke="#1A1915" stroke-width="1.5" marker-end="url(#ar)"/><polygon points="300,195.0 410.0,245 300,295.0 190.0,245" fill="#F5D27A" stroke="#1A1915" stroke-width="1.5"/><text x="300" y="240" text-anchor="middle" font-size="15" font-family="Arial, sans-serif" fill="#1A1915">Koordinat</text><text x="300" y="260" text-anchor="middle" font-size="15" font-family="Arial, sans-serif" fill="#1A1915">ditemukan?</text><line x1="300" y1="295" x2="300" y2="333" stroke="#1A1915" stroke-width="1.5" marker-end="url(#ar)"/><text x="310" y="318" font-size="14" font-weight="700" font-family="Arial, sans-serif" fill="#1A1915">YA</text><line x1="410" y1="245" x2="550" y2="245" stroke="#1A1915" stroke-width="1.5" marker-end="url(#ar)"/><text x="428" y="237" font-size="14" font-weight="700" font-family="Arial, sans-serif" fill="#1A1915">TIDAK</text><rect x="550.0" y="213.0" width="220" height="64" rx="8" fill="#F3B6B8" stroke="#1A1915" stroke-width="1.5"/><text x="660" y="240" text-anchor="middle" font-size="15" font-family="Arial, sans-serif" fill="#1A1915">Tampilkan pesan gagal,</text><text x="660" y="260" text-anchor="middle" font-size="15" font-family="Arial, sans-serif" fill="#1A1915">lewati tempat itu</text><rect x="60.0" y="333.0" width="480" height="64" rx="8" fill="#E7DCCF" stroke="#1A1915" stroke-width="1.5"/><text x="300" y="360" text-anchor="middle" font-size="15" font-family="Arial, sans-serif" fill="#1A1915">Hitung model A (dipol sederhana) dan</text><text x="300" y="380" text-anchor="middle" font-size="15" font-family="Arial, sans-serif" fill="#1A1915">model B (IGRF-13 derajat 1) dengan NumPy</text><line x1="300" y1="397" x2="300" y2="423" stroke="#1A1915" stroke-width="1.5" marker-end="url(#ar)"/><rect x="60.0" y="423.0" width="480" height="64" rx="8" fill="#E7DCCF" stroke="#1A1915" stroke-width="1.5"/><text x="300" y="450" text-anchor="middle" font-size="15" font-family="Arial, sans-serif" fill="#1A1915">Ambil data nyata IGRF penuh (pyIGRF14)</text><text x="300" y="470" text-anchor="middle" font-size="15" font-family="Arial, sans-serif" fill="#1A1915">pada tahun dan ketinggian yang sama</text><line x1="300" y1="487" x2="300" y2="513" stroke="#1A1915" stroke-width="1.5" marker-end="url(#ar)"/><rect x="60.0" y="513.0" width="480" height="64" rx="8" fill="#E7DCCF" stroke="#1A1915" stroke-width="1.5"/><text x="300" y="540" text-anchor="middle" font-size="15" font-family="Arial, sans-serif" fill="#1A1915">Hitung galat F (%), RMSE model A dan B,</text><text x="300" y="560" text-anchor="middle" font-size="15" font-family="Arial, sans-serif" fill="#1A1915">serta regresi kuadrat terkecil (model C)</text><line x1="300" y1="577" x2="300" y2="603" stroke="#1A1915" stroke-width="1.5" marker-end="url(#ar)"/><rect x="60.0" y="603.0" width="480" height="64" rx="8" fill="#E7DCCF" stroke="#1A1915" stroke-width="1.5"/><text x="300" y="630" text-anchor="middle" font-size="15" font-family="Arial, sans-serif" fill="#1A1915">Tampilkan tabel, grafik batang, dan</text><text x="300" y="650" text-anchor="middle" font-size="15" font-family="Arial, sans-serif" fill="#1A1915">tempat dengan galat terbesar</text><line x1="300" y1="667" x2="300" y2="700" stroke="#1A1915" stroke-width="1.5" marker-end="url(#ar)"/><rect x="60.0" y="700.0" width="480" height="50" rx="25" fill="#9BB3CC" stroke="#1A1915" stroke-width="1.5"/><text x="300" y="730" text-anchor="middle" font-size="15" font-family="Arial, sans-serif" fill="#1A1915">Selesai: menjawab pertanyaan utama</text></svg><figcaption>Diagram 2: alur tab Validasi vs IGRF yang menjawab pertanyaan utama proyek. Jika paket IGRF belum terpasang, langkah pengambilan data nyata dilewati dan hanya model A dan B yang ditampilkan.</figcaption></figure>
<h2>Penjelasan Diagram 1</h2>
<ol>
<li>Program dimulai dan menampilkan form input.</li>
<li>Pengguna memasukkan lintang, bujur, dan ketinggian.</li>
<li>Input divalidasi. Jika tidak valid, muncul pesan kesalahan dan pengguna kembali ke form.</li>
<li>Sudut diubah dari derajat ke radian.</li>
<li>Faktor ketinggian dihitung: <code>f<sub>h</sub> = (R<sub>E</sub> / (R<sub>E</sub> + h))&sup3;</code>.</li>
<li>Komponen medan dihitung: <code>B<sub>H</sub> = B<sub>0</sub>&middot;f<sub>h</sub>&middot;cos &phi;</code> dan <code>B<sub>Z</sub> = 2&middot;B<sub>0</sub>&middot;f<sub>h</sub>&middot;sin &phi;</code>.</li>
<li>Medan total <code>B = &radic;(B<sub>H</sub>&sup2; + B<sub>Z</sub>&sup2;)</code> dan inklinasi <code>I = arctan(B<sub>Z</sub> / B<sub>H</sub>)</code> dihitung.</li>
<li>Hasil dan grafik ditampilkan. Pengguna memilih menyimpan ke CSV atau tidak, lalu memilih membuat perhitungan baru atau selesai.</li>
</ol>
<h2>Keterangan simbol</h2>
<table><thead><tr><th>Simbol</th><th>Arti</th><th>Nilai atau satuan</th></tr></thead><tbody>
<tr><td>&phi;, &lambda;</td><td>Lintang dan bujur</td><td>derajat</td></tr>
<tr><td>h</td><td>Ketinggian di atas permukaan</td><td>km</td></tr>
<tr><td>R<sub>E</sub></td><td>Jari-jari Bumi</td><td>6371 km</td></tr>
<tr><td>B<sub>0</sub></td><td>Medan di ekuator pada permukaan</td><td>30 &micro;T</td></tr>
<tr><td>f<sub>h</sub></td><td>Faktor pelemahan akibat ketinggian</td><td>tanpa satuan</td></tr>
<tr><td>B<sub>H</sub>, B<sub>Z</sub></td><td>Komponen horizontal dan vertikal</td><td>&micro;T</td></tr>
<tr><td>B, I</td><td>Medan total dan inklinasi</td><td>&micro;T dan derajat</td></tr>
</tbody></table>
<p class="note">Pada kode, inklinasi dihitung dengan <code>atan2(B<sub>Z</sub>, B<sub>H</sub>)</code> supaya tetap benar di kutub, tempat B<sub>H</sub> = 0. Diagram ini menggambarkan model dipol sederhana (model A). Perbandingan dengan model dipol miring IGRF dan regresi ada di tab Analisis lanjut.</p>
</div></body></html>"""


@app.route("/flowchart")
def flowchart_page():
    return FLOWCHART_PAGE


@app.route("/flowchart.jpg")
def flowchart_image():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "flowchart.jpg")
    if not os.path.exists(path):
        return "File flowchart.jpg tidak ditemukan. Letakkan di folder yang sama dengan file Python ini.", 404
    return send_file(path, mimetype="image/jpeg")


@app.route("/api/save", methods=["POST"])
def api_save():
    try:
        data = request.get_json(force=True)
        # terima kunci pendek (lat/lon/alt dari JavaScript) maupun kunci panjang
        pick = lambda *keys: next((data[k] for k in keys if k in data), None)
        lat, lon, alt = pick("lat", "latitude"), pick("lon", "longitude"), pick("alt", "altitude")
        if lat is None or lon is None or alt is None:
            return jsonify({"error": "Data lintang, bujur, atau ketinggian tidak lengkap."}), 400
        lat, lon, alt = float(lat), float(lon), float(alt)

        if not (-90 <= lat <= 90):
            return jsonify({"error": "Lintang harus antara -90 dan 90."}), 400
        if not (-180 <= lon <= 180):
            return jsonify({"error": "Bujur harus antara -180 dan 180."}), 400
        if alt < 0:
            return jsonify({"error": "Ketinggian tidak boleh negatif."}), 400

        h, v, total, inc = calculate_field(lat, alt)

        file_exists = os.path.exists(CSV_FILE)
        try:
            f = open(CSV_FILE, "a", newline="", encoding="utf-8")
        except PermissionError:
            return jsonify({"error": "File CSV sedang dibuka di program lain (mis. Excel). Tutup dulu lalu coba lagi."}), 500
        with f:
            writer = csv.writer(f)
            if not file_exists:
                writer.writerow([
                    "Date", "Latitude", "Longitude", "Altitude_km",
                    "Horizontal_uT", "Vertical_uT", "Total_uT", "Inclination_degree"
                ])
            writer.writerow([
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                lat, lon, alt,
                round(h, 4), round(v, 4), round(total, 4), round(inc, 4)
            ])

        return jsonify({
            "success": True,
            "message": f"Data disimpan ke {os.path.basename(CSV_FILE)}"
        })
    except Exception as e:
        return jsonify({"error": f"Kesalahan server: {e}"}), 500



# ==========================================
# PENCARIAN TEMPAT (nama -> lintang, bujur)
# ==========================================
CITY_DB = {
    "jakarta": (-6.21, 106.85), "bandung": (-6.91, 107.61), "surabaya": (-7.25, 112.75),
    "medan": (3.59, 98.67), "makassar": (-5.15, 119.43), "denpasar": (-8.65, 115.22),
    "jayapura": (-2.53, 140.72), "singapore": (1.35, 103.82), "kuala lumpur": (3.14, 101.69),
    "bangkok": (13.76, 100.50), "manila": (14.60, 120.98), "tokyo": (35.68, 139.69),
    "beijing": (39.90, 116.41), "seoul": (37.57, 126.98), "delhi": (28.61, 77.21),
    "mumbai": (19.08, 72.88), "dubai": (25.20, 55.27), "moscow": (55.76, 37.62),
    "istanbul": (41.01, 28.98), "cairo": (30.04, 31.24), "nairobi": (-1.29, 36.82),
    "lagos": (6.52, 3.38), "cape town": (-33.92, 18.42), "johannesburg": (-26.20, 28.05),
    "london": (51.51, -0.13), "paris": (48.86, 2.35), "berlin": (52.52, 13.40),
    "madrid": (40.42, -3.70), "rome": (41.90, 12.50), "reykjavik": (64.15, -21.94),
    "oslo": (59.91, 10.75), "tromso": (69.65, 18.96), "new york": (40.71, -74.01),
    "los angeles": (34.05, -118.24), "mexico city": (19.43, -99.13), "anchorage": (61.22, -149.90),
    "honolulu": (21.31, -157.86), "quito": (-0.18, -78.47), "lima": (-12.05, -77.04),
    "sao paulo": (-23.55, -46.63), "buenos aires": (-34.60, -58.38), "santiago": (-33.45, -70.67),
    "sydney": (-33.87, 151.21), "melbourne": (-37.81, 144.96), "auckland": (-36.85, 174.76),
}
_GEO_CACHE = {}


def _norm(text):
    t = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", t).strip().lower()


def geocode(query):
    """Nama tempat -> dict(name, lat, lon, source). Urutan: koordinat langsung, database lokal, OpenStreetMap."""
    q = query.strip()
    m = re.match(r"^(-?\d+(?:\.\d+)?)\s*[,;\s]\s*(-?\d+(?:\.\d+)?)$", q)
    if m:
        lat, lon = float(m.group(1)), float(m.group(2))
        if -90 <= lat <= 90 and -180 <= lon <= 180:
            return {"name": f"{lat}, {lon}", "lat": lat, "lon": lon, "source": "koordinat"}
        raise ValueError("Koordinat di luar rentang (lintang -90..90, bujur -180..180).")
    key = _norm(q)
    base = key.split(",")[0].strip()
    if base in CITY_DB:
        lat, lon = CITY_DB[base]
        return {"name": base.title(), "lat": lat, "lon": lon, "source": "database lokal"}
    if key in _GEO_CACHE:
        return _GEO_CACHE[key]
    url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode({"q": q, "format": "json", "limit": 1})
    req = urllib.request.Request(url, headers={"User-Agent": "EarthMagneticFieldVisualizer/1.0 (student project)"})
    try:
        time.sleep(1.0)   # kebijakan Nominatim: maksimal 1 permintaan per detik
        with urllib.request.urlopen(req, timeout=8) as r:
            data = json.load(r)
    except Exception:
        raise ConnectionError("Tidak ada di database lokal dan koneksi internet untuk pencarian tidak tersedia.")
    if not data:
        raise ValueError("Tempat tidak ditemukan. Coba tulis lebih lengkap, mis. 'Paris, France'.")
    parts = [s.strip() for s in data[0]["display_name"].split(",")]
    res = {"name": parts[0] + (", " + parts[-1] if len(parts) > 1 else ""), "lat": float(data[0]["lat"]),
           "lon": float(data[0]["lon"]), "source": "OpenStreetMap"}
    _GEO_CACHE[key] = res
    return res


@app.route("/api/places", methods=["POST"])
def api_places():
    body = request.get_json(silent=True) or {}
    queries = [str(q) for q in body.get("queries", []) if str(q).strip()][:10]
    try:
        alt = max(0.0, float(body.get("alt", 0)))
    except (TypeError, ValueError):
        return jsonify({"error": "Ketinggian tidak valid."}), 400
    if not queries:
        return jsonify({"error": "Ketik minimal satu nama tempat."}), 400
    try:
        year = float(body.get("year", 2020))
    except (TypeError, ValueError):
        return jsonify({"error": "Tahun tidak valid."}), 400
    real_msg = None
    try:
        igrf_real(0.0, 0.0, 0.0, year)
    except ImportError:
        real_msg = "Data nyata belum aktif. Pasang paket IGRF dengan perintah: pip install pyIGRF14, lalu jalankan ulang server."
    except Exception as exc:
        real_msg = f"Data IGRF tidak tersedia untuk tahun {year:g}: {exc}"
    out, pts = [], []
    for q in queries:
        try:
            g = geocode(q)
        except (ValueError, ConnectionError) as e:
            out.append({"query": q, "error": str(e)})
            continue
        h, v, t, i = calculate_field(g["lat"], alt)
        b = {k: float(val) / 1000 if k not in ("I", "D") else float(val)
             for k, val in tilted_dipole(g["lat"], g["lon"], alt, *IGRF13).items()}
        item = {"query": q, **g, "A": {"F": t, "H": h, "Z": v, "I": i}, "B": b}
        if real_msg is None:
            r = igrf_real(g["lat"], g["lon"], alt, year)
            item["R"] = {k: (val / 1000 if k in ("F", "H", "X", "Y", "Z") else val) for k, val in r.items()}
            pts.append((g["name"], g["lat"], g["lon"], r["X"], r["Y"], r["Z"]))
        out.append(item)
    resp = {"alt": alt, "year": year, "results": out, "real_msg": real_msg}
    if len(pts) >= 3:
        names = [p_[0] for p_ in pts]
        cols = [np.array([p_[k] for p_ in pts], float) for k in range(1, 6)]
        resp["analysis"] = analyze_points(names, *cols, alt=alt)
    return jsonify(resp)


@app.route("/api/compare")
def api_compare():
    try:
        lat, lon, alt = (float(request.args[k]) for k in ("lat", "lon", "alt"))
    except (KeyError, ValueError):
        return jsonify({"error": "Parameter lat, lon, alt tidak valid."}), 400
    h, v, t, i = calculate_field(lat, alt)
    a = {"X": h, "Y": 0.0, "Z": v, "H": h, "F": t, "I": i, "D": 0.0}
    b = {k: float(val) / 1000 if k not in ("I", "D") else float(val)
         for k, val in tilted_dipole(lat, lon, alt, *IGRF13).items()}
    return jsonify({"A": a, "B": b})


def igrf_real(lat, lon, alt_km, year):
    """Nilai IGRF penuh (derajat 13/14) dari paket pyIGRF14 atau pyIGRF. Satuan nT dan derajat."""
    try:
        import pyIGRF14 as mod
    except ImportError:
        import pyIGRF as mod          # ImportError diteruskan ke pemanggil
    d, i, h, x, y, z, f = mod.igrf_value(lat, lon, alt_km, year)
    return {"D": d, "I": i, "H": h, "X": x, "Y": y, "Z": z, "F": f}


def analyze_points(names, lat, lon, x, y, z, alt=0.0):
    """Bandingkan model A, B, dan hasil regresi C terhadap data nyata (x, y, z dalam nT)."""
    obs = np.concatenate([x, y, z])
    f = (EARTH_RADIUS / (EARTH_RADIUS + alt)) ** 3
    phi = np.radians(lat)
    A = {"X": EQUATOR_FIELD * 1000 * f * np.cos(phi), "Y": np.zeros_like(phi),
         "Z": 2 * EQUATOR_FIELD * 1000 * f * np.sin(phi)}
    B = tilted_dipole(lat, lon, alt, *IGRF13)
    coef, *_ = np.linalg.lstsq(design_matrix(lat, lon) * f, obs, rcond=None)
    C = tilted_dipole(lat, lon, alt, *coef)
    f_obs = np.sqrt(x ** 2 + y ** 2 + z ** 2)
    f_of = lambda m: np.sqrt(m["X"] ** 2 + m["Y"] ** 2 + m["Z"] ** 2)
    rmse = lambda m: float(np.sqrt(np.mean(np.concatenate([m["X"] - x, m["Y"] - y, m["Z"] - z]) ** 2)))
    mape = lambda m: float(np.mean(np.abs(f_of(m) - f_obs) / f_obs) * 100)
    return {
        "n": len(names),
        "rmse": {"A": rmse(A), "B": rmse(B), "C": rmse(C)},
        "mape": {"A": mape(A), "B": mape(B), "C": mape(C)},
        "coef": [float(c) for c in coef], "params": dipole_params(*coef),
        "points": [{"name": names[i], "F_obs": float(f_obs[i]), "dA": float(f_of(A)[i] - f_obs[i]),
                    "dB": float(f_of(B)[i] - f_obs[i]), "dC": float(f_of(C)[i] - f_obs[i])}
                   for i in range(len(names))],
    }


@app.route("/api/analyze", methods=["POST"])
def api_analyze():
    rows = (request.get_json(silent=True) or {}).get("rows", [])
    ok = [r for r in rows if all(isinstance(r.get(k), (int, float)) for k in ("lat", "lon", "x", "y", "z"))]
    if len(ok) < 3:
        return jsonify({"error": "Isi minimal 3 lokasi dengan X, Y, Z lengkap."}), 400
    arr = {k: np.array([r[k] for r in ok], float) for k in ("lat", "lon", "x", "y", "z")}
    return jsonify(analyze_points([r.get("name", "") for r in ok], arr["lat"], arr["lon"], arr["x"], arr["y"], arr["z"]))


@app.route("/api/status")
def api_status():
    try:
        igrf_real(0.0, 0.0, 0.0, 2020.0)
        igrf = True
    except Exception:
        igrf = False
    rows = 0
    if os.path.exists(CSV_FILE):
        with open(CSV_FILE, encoding="utf-8") as f:
            rows = max(sum(1 for _ in f) - 1, 0)
    return jsonify({"numpy": np.__version__, "igrf": igrf, "csv_rows": rows,
                    "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")})


@app.route("/api/history")
def api_history():
    if not os.path.exists(CSV_FILE):
        return jsonify({"error": "Belum ada data tersimpan. Tekan Simpan ke CSV dulu."}), 404
    with open(CSV_FILE, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    tot = np.array([float(r["Total_uT"]) for r in rows])
    lat = np.array([float(r["Latitude"]) for r in rows])
    return jsonify({"n": len(rows), "mean": float(tot.mean()), "std": float(tot.std()),
                    "min": float(tot.min()), "max": float(tot.max()),
                    "lat_min": float(lat.min()), "lat_max": float(lat.max())})


@app.route("/download")
def download():
    if os.path.exists(CSV_FILE):
        return send_file(CSV_FILE, as_attachment=True,
                         download_name="earth_magnetic_field_results.csv")
    return "Belum ada data tersimpan. Tekan Simpan ke CSV dulu, lalu coba unduh lagi.", 404


# ==========================================
# MAIN
# ==========================================
if __name__ == "__main__":
    print("=" * 62)
    print("  Visualisasi Medan Magnet Bumi")
    print("  → http://127.0.0.1:5000")
    print("=" * 62)
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False, threaded=True)
    
    