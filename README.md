# Dokumentasi Proyek B04
## Simulasi Interaktif Medan Magnet Bumi: Model Dipol dan Validasi IGRF

**Bidang:** Fisika Kebumian  
**Jenis proyek:** Algoritma dan Pemrograman (ALPRO)  
**Tahun:** 2026

### Anggota kelompok
1. Christopher Alexander K
2. Ghaisan Naufal Arliansyah
3. Hekkel Rasky MF
4. Najib Ahmad Al-Ghifari

## 1. Deskripsi proyek
Proyek ini merupakan media pembelajaran interaktif untuk mempelajari medan magnet Bumi. Pengguna dapat memasukkan lintang, bujur, dan ketinggian untuk menghitung serta mengamati komponen medan magnet. Hasil model dipol sederhana dapat dibandingkan dengan referensi International Geomagnetic Reference Field (IGRF).

Aplikasi menyediakan antarmuka web berbasis Flask dan visualisasi menggunakan Three.js serta Chart.js. Proyek juga menyertakan aplikasi desktop pada folder `desktop/`.

## 2. Tujuan
- Memvisualisasikan perubahan medan magnet Bumi berdasarkan lokasi dan ketinggian.
- Menghitung komponen medan magnet menggunakan pendekatan dipol.
- Membandingkan pendekatan dipol dengan model referensi IGRF.
- Menampilkan hasil dalam bentuk angka, grafik, globe 3D, dan tabel analisis.
- Menyediakan sarana eksplorasi konsep geomagnetisme untuk pelajar dan mahasiswa.

## 3. Dasar teori: model dipol sederhana
Bumi didekati sebagai sebuah dipol magnetik yang berpusat di dalam Bumi. Pada implementasi model sederhana, digunakan jari-jari Bumi `R = 6371 km` dan medan acuan ekuator `B₀ = 30 µT`.

Dengan:
- `φ`: lintang geografis;
- `h`: ketinggian dari permukaan Bumi;
- `R`: jari-jari Bumi;
- `B₀`: medan acuan di ekuator.

Faktor perubahan medan terhadap ketinggian dan komponen medan dihitung dengan:

```text
f   = (R / (R + h))³
B_H = B₀ · f · cos(φ)
B_Z = 2 · B₀ · f · sin(φ)
B   = √(B_H² + B_Z²)
I   = atan2(B_Z, B_H)
```

Sudut inklinasi `I` pada program dikonversi ke derajat. Model ini merupakan pendekatan ideal; medan magnet Bumi sebenarnya memiliki kontribusi non-dipol sehingga hasilnya dapat berbeda dari IGRF.

## 4. Model dipol miring dan koefisien Gauss
Implementasi juga memuat pendekatan dipol miring berdasarkan tiga koefisien Gauss derajat satu IGRF-13 (epoch 2020.0):
- `g10 = -29404.8 nT`
- `g11 = -1450.9 nT`
- `h11 = 4652.5 nT`

Koefisien tersebut digunakan untuk menghitung komponen medan pada koordinat lintang dan bujur. Fungsi `tilted_dipole()` mengembalikan komponen `X`, `Y`, `Z`, medan horizontal `H`, medan total `F`, inklinasi `I`, dan deklinasi `D`. Fungsi `dipole_params()` menurunkan parameter dipol seperti besar momen relatif, kemiringan, dan perkiraan lokasi kutub dari koefisien tersebut.

Catatan: koefisien derajat satu merupakan pendekatan dipol, bukan keseluruhan harmonik IGRF. Jika paket `pyIGRF14` tersedia, aplikasi dapat menggunakan referensi IGRF penuh pada bagian yang mendukungnya.

## 5. Dokumentasi bagian program
### `calculate_field(latitude, altitude)`
Menghitung komponen horizontal, vertikal, besar medan total, dan inklinasi pada model dipol sederhana. Ketinggian memengaruhi besar medan melalui faktor pangkat tiga `R / (R + h)`.

### `tilted_dipole(lat, lon, alt, g10, g11, h11)`
Menghitung komponen medan dari model dipol miring dengan masukan koordinat lintang, bujur, ketinggian, dan koefisien Gauss. Hasilnya dikembalikan sebagai komponen medan dan sudut arah.

### `design_matrix(lat, lon)`
Menyusun matriks desain untuk hubungan linear antara komponen medan hasil pengamatan/model dan koefisien Gauss derajat satu. Matriks ini digunakan dalam proses estimasi/regresi koefisien.

### `dipole_params(g10, g11, h11)`
Menghitung parameter ringkas model dipol dari koefisien Gauss, termasuk besar koefisien gabungan, kemiringan sumbu, dan perkiraan koordinat kutub.

### `clean_continents()`
Membersihkan data koordinat garis pantai agar nilai pemisah atau nilai tidak valid tidak mengganggu pemrosesan data visualisasi.

### Data garis pantai (`CONTINENTS`)
Menyimpan kumpulan koordinat bujur dan lintang untuk garis pantai sejumlah kawasan/benua. Data ini digunakan sebagai konteks geografis pada visualisasi peta/globe, bukan sebagai data pengukuran medan magnet.

## 6. Alur kerja umum
1. Pengguna membuka aplikasi dan memasukkan lokasi (lintang dan bujur) serta ketinggian.
2. Program mengolah masukan menggunakan model medan yang tersedia.
3. Komponen medan dihitung dan diringkas menjadi besar medan total serta sudut arah.
4. Hasil dapat dibandingkan dengan referensi IGRF pada fitur validasi.
5. Aplikasi menampilkan hasil melalui visualisasi dan menyediakan fitur penyimpanan/analisis sesuai modul yang digunakan.

## 7. Input dan output
**Input utama:** lintang, bujur, ketinggian, koefisien Gauss, serta data referensi/lokasi jika digunakan oleh fitur analisis.

**Output:** komponen medan magnet, medan horizontal, medan vertikal, medan total, inklinasi, deklinasi (pada model yang menghitungnya), grafik, visualisasi globe 3D, dan tabel analisis.

## 8. Teknologi
- Python dan Flask: logika aplikasi web dan layanan API.
- NumPy: operasi numerik.
- pyIGRF14: akses perhitungan referensi IGRF penuh jika tersedia.
- HTML, CSS, dan JavaScript: antarmuka web.
- Three.js: visualisasi globe 3D.
- Chart.js: grafik.
- Tkinter, Matplotlib, pandas, dan scikit-learn: komponen aplikasi desktop (lihat `desktop/`).

## 9. Menjalankan aplikasi web
Pastikan Python telah terpasang. Dari direktori proyek:

```bash
python -m pip install -r requirements.txt
python main.py
```

Kemudian buka `http://127.0.0.1:5000` pada browser.

## 10. Menjalankan aplikasi desktop
Petunjuk lebih lanjut tersedia pada [`desktop/README_Desktop.md`](desktop/README_Desktop.md). Secara umum:

```bash
python -m pip install -r desktop/requirements-desktop.txt
python desktop/GUI.py
```

## 11. Struktur berkas utama
```text
B04_Earth_Magnetic_Field/
├── main.py
├── index.html
├── flowchart.jpg
├── requirements.txt
├── README.md
└── desktop/
    ├── GUI.py
    ├── core.py
    ├── requirements-desktop.txt
    └── README_Desktop.md
```

## 12. Catatan penggunaan dan batasan
- Model dipol sederhana digunakan sebagai pendekatan pembelajaran, bukan pengganti pengukuran geomagnetik.
- Hasil bergantung pada model, koefisien, tahun referensi, dan ketersediaan paket IGRF.
- Data garis pantai berfungsi untuk konteks visual geografis.
- Perbandingan dengan IGRF perlu memperhatikan kesamaan koordinat, ketinggian, satuan, dan epoch.

---
**Proyek Algoritma dan Pemrograman B04 · Fisika Kebumian · 2026**
