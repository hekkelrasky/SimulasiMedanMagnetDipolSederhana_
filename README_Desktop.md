# Aplikasi Desktop: Analisis Medan Magnet Bumi

Aplikasi Tkinter (tanpa server) untuk membuat data medan magnet di seluruh dunia, membandingkan model dipol dengan IGRF,
melatih Decision Tree, dan mengklasifikasikan lokasi.

## Menjalankan dari kode
```
python -m pip install -r requirements-desktop.txt
python GUI.py
```

## Membuat file .exe (Windows)
Klik dua kali `build_exe.bat` (atau jalankan isinya di terminal). Hasil: `dist\EarthMagneticFieldAnalyzer.exe`.
Ukuran sekitar 80 sampai 100 MB karena membawa pandas, scikit-learn, dan Matplotlib.

## Membagikan lewat GitHub
Repositori > Releases > Create a new release > lampirkan file .exe > Publish release.
Tombol "Unduh aplikasi" di index.html mengarah ke halaman release terbaru.

## Catatan
- Windows SmartScreen atau antivirus kadang memperingatkan .exe buatan sendiri. Itu umum untuk aplikasi PyInstaller yang tidak bertanda tangan.
- Data IGRF penuh butuh paket `pyIGRF14`. Tanpa paket itu, aplikasi memakai Model B (IGRF-13 derajat 1) dan menandainya di tab Statistik.
- File CSV hasil aplikasi web bisa dimuat lewat File > Muat Data.
