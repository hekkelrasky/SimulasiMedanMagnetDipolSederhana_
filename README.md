# Kalkulator Medan Magnet Bumi
Kontributor: Christopher Alexander K, Ghaisan Naufal Arliansyah, Hekkel Rasky MF, Najib Ahmad Al-Ghifari.

## Instalasi dan menjalankan (Python 3.9+)
    pip install -r requirements.txt     (sekali saja, perlu internet; setelahnya offline)
    python app.py
Tkinter sudah termasuk pada Python resmi Windows/macOS. Linux: `sudo apt install python3-tk`.

Penggunaan: isi lintang (+utara), bujur (+timur), ketinggian (km), lalu pilih Model A, Model B, atau Hitung Semua. Reset mengosongkan semuanya.

## Struktur
    app.py          antarmuka Tkinter
    model.py        persamaan, validasi, langkah perhitungan
    plots.py        diagram Matplotlib
    test_model.py   pengujian
    requirements.txt, README.md

## Persamaan
R = 6371 km, B0 = 30 µT, f = (R/(R+h))^3.

Model A: B_H = B0 f cos(φ); B_Z = 2 B0 f sin(φ); B = √(B_H² + B_Z²); I = atan2(B_Z, B_H).

Model B (g10 = -29404.8, g11 = -1450.9, h11 = 4652.5 nT; epoch 2020.0), θ = 90° - φ:
s = g11 cos λ + h11 sin λ; Br = 2f(g10 cos θ + s sin θ); Bθ = f(g10 sin θ - s cos θ);
Bφ = f(g11 sin λ - h11 cos λ); X = -Bθ; Y = Bφ; Z = -Br; H = √(X²+Y²); F = √(H²+Z²);
I = atan2(Z, H); D = atan2(Y, X).

Garis medan: r = L cos²(λm), λm = lintang magnetik.

## Batasan
- Model B hanya derajat 1, bukan IGRF penuh; tanpa variasi waktu setelah 2020.0.
- Lintang geografis diperlakukan sebagai geosentrik (Bumi bola).
- Ketinggian negatif diterima secara matematis, tetapi model tidak bermakna fisis jauh di dalam Bumi.

## Pengujian
    python -m unittest -v
Mencakup nilai analitik di ekuator dan kutub, hukum pangkat tiga, kutub geomagnetik, identitas vektor, dan validasi input.
