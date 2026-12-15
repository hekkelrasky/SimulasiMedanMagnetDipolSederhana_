"""Kalkulator Medan Magnet Bumi: model dipol dan validasi IGRF (aplikasi desktop, Tkinter)."""
import webbrowser
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

import core

# ===================== IDENTITAS (ubah di sini) =====================
JUDUL = "Simulasi Interaktif Medan Magnet Bumi: Model Dipol dan Validasi IGRF"
MATKUL = "Proyek Algoritma dan Pemrograman · Program Studi Fisika · Kode B04"
KELOMPOK = [("Ketua", "(Christopher Alexander K)"), ("Anggota", "(Hekkel Rasky MF)"), ("Anggota", "(Ghaisan Naufal Arliansyah)"),  ("Anggota", "(Najib Ahmad Al-Ghifari)")]
GITHUB = "https://github.com/hekkelrasky/SimulasiMedanMagnetDipolSederhana_"
WEBSITE = "https://hekkelrasky.github.io/SimulasiMedanMagnetDipolSederhana_/"
# ====================================================================

BG, INK, RUST = "#EEEAE0", "#1A1915", "#B8420F"
KOLOM = {"Latitude": "Lintang (°)", "Longitude": "Bujur (°)", "Altitude_km": "Tinggi (km)", "Total_uT": "Medan acuan (µT)",
         "Model_A_uT": "Model A (µT)", "Model_B_uT": "Model B (µT)", "Galat_A_pct": "Galat A (%)", "Galat_B_pct": "Galat B (%)",
         "Inclination_degree": "Inklinasi (°)", "Kelas": "Kelas"}
DEFAULT = {"alt": "0", "year": "2020", "step": "10", "t1": "35", "t2": "50"}
KOTA = {"Jakarta": (-6.2, 106.8), "Tokyo": (35.7, 139.7), "London": (51.5, -0.1), "Nairobi": (-1.3, 36.8),
        "Quito": (-0.2, -78.5), "Reykjavik": (64.1, -21.9), "Sao Paulo": (-23.5, -46.6)}

INTRO = ("Aplikasi ini menghitung seberapa kuat dan ke arah mana medan magnet Bumi di seluruh dunia, memakai model dipol "
         "(Bumi dianggap sebagai magnet batang), lalu membandingkannya dengan data referensi IGRF. "
         "Tujuannya: melihat seberapa akurat model sederhana dan di mana ia paling meleset.")
LANGKAH = ["1.  Tekan tombol MULAI di atas. Aplikasi membuat titik di seluruh dunia lalu menghitungnya (beberapa detik).",
           "2.  Buka tab \"2. Hasil\" untuk membaca ringkasan dan melihat grafik.",
           "3.  Buka tab \"3. Cek Lokasi\" untuk memasukkan lintang dan bujur sebuah tempat.",
           "Fitur lanjutan (tabel data, statistik, machine learning, pengaturan) ada di tab \"Lanjutan\"."]

HELP = [
("Panduan", """CARA MENGGUNAKAN
1. Tab \"1. Mulai\": tekan MULAI. Aplikasi menghitung medan magnet di titik-titik seluruh dunia.
   Punya data sendiri? Tekan \"muat data sendiri\" (CSV atau Excel dengan kolom Latitude dan Longitude;
   file hasil aplikasi web proyek ini juga bisa dibuka).
2. Tab \"2. Hasil\": ringkasan dalam bahasa sederhana dan grafik. Pilih jenis grafik di kotak pilihan.
3. Tab \"3. Cek Lokasi\": isi lintang, bujur, ketinggian (atau pilih contoh kota), lalu tekan Cek.
4. Tab \"Lanjutan\": tabel data, statistik dan fisika, machine learning (Decision Tree), dan pengaturan
   (ketinggian, tahun, resolusi, batas kelas).

PINTASAN
Ctrl+O muat data | Ctrl+S simpan data | F5 hitung ulang | F1 panduan | Ctrl+Q keluar"""),
("Istilah & Parameter", """ISTILAH
Medan total (F)   : kekuatan medan magnet, satuan mikrotesla (µT).
Horizontal (H)    : komponen sejajar tanah, yang ditunjuk jarum kompas.
Vertikal (Z)      : komponen tegak lurus tanah, positif ke bawah.
Inklinasi (I)     : sudut kemiringan garis medan terhadap tanah.
Model A           : dipol sederhana (sumbu lurus).  Model B: dipol miring (suku pertama IGRF).
Data acuan        : IGRF penuh bila paket pyIGRF14 terpasang; jika tidak, sementara memakai Model B.
Galat (%)         : selisih model terhadap data acuan, dalam persen.

KELAS MEDAN
Lemah  : F di bawah batas pertama (standar 35 µT).   Sedang : antara batas pertama dan kedua.
Kuat   : F di atas batas kedua (standar 50 µT). Batas hanyalah pengelompokan, bukan standar baku.

PARAMETER (tab Lanjutan > Pengaturan)
Ketinggian (km), Tahun IGRF (2020 sebanding dengan Model B), Resolusi grid (2 sampai 30 derajat), dan dua batas kelas."""),
("Fisika & Algoritma", """MODEL
f = (R / (R + h))^3
Model A: H = B0 f cos(phi) ; Z = 2 B0 f sin(phi) ; F = sqrt(H^2 + Z^2) ; tan I = 2 tan(phi) ; B0 = 30 µT
Model B: suku derajat 1 IGRF-13 (g10 = -29404.8, g11 = -1450.9, h11 = 4652.5 nT)

ALGORITMA
Buat atau muat data -> hitung data acuan -> hitung model A dan B -> hitung galat dan RMSE -> beri label kelas ->
regresi kuadrat terkecil untuk g10, g11, h11 -> Decision Tree (fitur: lintang, bujur, ketinggian; uji 20% per kelas)
dibandingkan dengan baseline."""),
]


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Kalkulator Medan Magnet Bumi: Model Dipol dan Validasi IGRF")
        self.geometry("1180x780"); self.minsize(980, 640); self.configure(bg=BG)
        self.raw = self.df = self.res = None
        self.src, self.p, self.mode = "", {}, "grid"
        self._gaya(); self._vars(); self._menu(); self._status(); self._tabs(); self._keys()
        self.set_status("Siap. Tekan tombol MULAI untuk menghitung.")

    # ---------- dasar ----------
    def _gaya(self):
        s = ttk.Style(self); s.theme_use("clam")
        s.configure(".", background=BG, foreground=INK, font=("Segoe UI", 10))
        s.configure("TNotebook", background=BG)
        s.configure("TNotebook.Tab", padding=(18, 9), font=("Segoe UI", 11, "bold"))
        s.map("TNotebook.Tab", background=[("selected", "#FFFFFF")], foreground=[("selected", RUST)])
        s.configure("TButton", padding=(12, 6))
        s.configure("Accent.TButton", background=INK, foreground="white", padding=(14, 6))
        s.configure("Besar.TButton", background=INK, foreground="white", font=("Segoe UI", 14, "bold"), padding=(26, 14))
        for n in ("Accent.TButton", "Besar.TButton"):
            s.map(n, background=[("active", RUST)])
        s.configure("Judul.TLabel", font=("Segoe UI", 24, "bold"))
        s.configure("Judul2.TLabel", font=("Segoe UI", 15, "bold"))
        s.configure("Isi.TLabel", font=("Segoe UI", 11))
        s.configure("Kes.TLabel", font=("Segoe UI", 12, "bold"), foreground=RUST)
        s.configure("Kecil.TLabel", font=("Segoe UI", 9, "bold"), foreground="#5A564C")
        s.configure("Treeview", rowheight=24, font=("Segoe UI", 10))
        s.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))

    def _vars(self):
        self.v = {k: tk.StringVar(value=x) for k, x in DEFAULT.items()}
        self.filter = tk.StringVar(value="Semua")
        self.grafik = tk.StringVar(value=core.GRAFIK[0])
        self.kota = tk.StringVar(value="Jakarta")
        self.pv = {k: tk.StringVar(value=x) for k, x in (("lat", "-6.2"), ("lon", "106.8"), ("alt", "0"))}

    def cmd(self, fn):
        def run(*_):
            try:
                self.config(cursor="watch"); self.update_idletasks(); fn()
            except Exception as e:
                messagebox.showerror("Terjadi kesalahan", str(e))
            finally:
                self.config(cursor="")
        return run

    def set_status(self, t):
        self.status.config(text=t)

    def isi_teks(self, w, t):
        w.config(state="normal"); w.delete("1.0", "end"); w.insert("end", t); w.config(state="disabled")

    def teks(self, parent, **kw):
        fr = ttk.Frame(parent); sb = ttk.Scrollbar(fr)
        t = tk.Text(fr, wrap="word", font=("Segoe UI", 11), bg="white", relief="flat", padx=10, pady=8,
                    yscrollcommand=sb.set, state="disabled", **kw)
        sb.config(command=t.yview); sb.pack(side="right", fill="y"); t.pack(side="left", fill="both", expand=True)
        return fr, t

    # ---------- antarmuka ----------
    def _menu(self):
        mb = tk.Menu(self); self.config(menu=mb); c = self.cmd

        def cas(label, items):
            m = tk.Menu(mb, tearoff=0); mb.add_cascade(label=label, menu=m)
            for it in items:
                if it is None:
                    m.add_separator()
                else:
                    m.add_command(label=it[0], command=it[1], accelerator=it[2] if len(it) > 2 else "")
        cas("File", [("Muat Data Sendiri...", c(self.muat), "Ctrl+O"), ("Simpan Data (CSV)...", c(self.ekspor_csv), "Ctrl+S"),
                     ("Simpan Grafik (PNG)...", c(lambda: self.simpan_gambar(self.fig_g))), None, ("Keluar", self.destroy, "Ctrl+Q")])
        cas("Bantuan", [("Panduan Penggunaan", lambda: self.bantuan(0), "F1"), ("Istilah dan Parameter", lambda: self.bantuan(1)),
                        ("Fisika dan Algoritma", lambda: self.bantuan(2)), None,
                        ("Buka Website Proyek", lambda: webbrowser.open(WEBSITE)), ("Buka Repositori GitHub", lambda: webbrowser.open(GITHUB)),
                        None, ("Tentang Aplikasi", self.tentang)])

    def _status(self):
        self.status = ttk.Label(self, anchor="w", padding=(10, 4), relief="sunken"); self.status.pack(side="bottom", fill="x")

    def _tabs(self):
        self.nb = ttk.Notebook(self); self.nb.pack(fill="both", expand=True, padx=10, pady=10)
        f1, f2, f3, f4 = (ttk.Frame(self.nb, padding=14) for _ in range(4))
        for f, n in ((f1, "1. Mulai"), (f2, "2. Hasil"), (f3, "3. Cek Lokasi"), (f4, "Lanjutan")):
            self.nb.add(f, text=n)
        self._tab_mulai(f1); self._tab_hasil(f2); self._tab_cek(f3); self._tab_lanjutan(f4)

    def _tab_mulai(self, f):
        f.configure(padding=30)
        ttk.Label(f, text="Kalkulator Medan Magnet Bumi", style="Judul.TLabel").pack(anchor="w")
        ttk.Label(f, text=INTRO, style="Isi.TLabel", wraplength=1000, justify="left").pack(anchor="w", pady=(8, 22))
        ttk.Button(f, text="▶   MULAI: hitung medan magnet seluruh dunia", style="Besar.TButton", command=self.cmd(self.grid_analisis)).pack(anchor="w")
        ttk.Button(f, text="atau muat data sendiri (CSV / Excel)", command=self.cmd(self.muat)).pack(anchor="w", pady=(10, 0))
        box = ttk.LabelFrame(f, text="Cara menggunakan", padding=16); box.pack(fill="x", pady=(30, 0))
        for t in LANGKAH:
            ttk.Label(box, text=t, style="Isi.TLabel", wraplength=1000, justify="left").pack(anchor="w", pady=3)

    def _tab_hasil(self, f):
        fr, self.t_ring = self.teks(f, height=10); fr.pack(fill="x")
        self.isi_teks(self.t_ring, "Belum ada hasil. Kembali ke tab \"1. Mulai\" lalu tekan MULAI.")
        row = ttk.Frame(f); row.pack(fill="x", pady=8)
        ttk.Label(row, text="Grafik:").pack(side="left")
        cg = ttk.Combobox(row, textvariable=self.grafik, values=core.GRAFIK, state="readonly", width=28); cg.pack(side="left", padx=6)
        cg.bind("<<ComboboxSelected>>", lambda e: self.gambar())
        ttk.Button(row, text="Simpan grafik (PNG)", command=self.cmd(lambda: self.simpan_gambar(self.fig_g))).pack(side="left", padx=6)
        ttk.Button(row, text="Simpan data (CSV)", command=self.cmd(self.ekspor_csv)).pack(side="left")
        self.fig_g = Figure(figsize=(8, 4.6), dpi=100)
        self.cv_g = FigureCanvasTkAgg(self.fig_g, master=f); self.cv_g.get_tk_widget().pack(fill="both", expand=True)

    def _tab_cek(self, f):
        ttk.Label(f, text="Cek medan magnet di sebuah lokasi", style="Judul2.TLabel").pack(anchor="w")
        form = ttk.Frame(f); form.pack(fill="x", pady=(10, 6))
        ttk.Label(form, text="Contoh kota:").grid(row=0, column=0, padx=(0, 4))
        ck = ttk.Combobox(form, textvariable=self.kota, values=list(KOTA), state="readonly", width=12); ck.grid(row=0, column=1, padx=(0, 18))
        ck.bind("<<ComboboxSelected>>", lambda e: self.pilih_kota())
        for i, (k, lab) in enumerate((("lat", "Lintang (°)"), ("lon", "Bujur (°)"), ("alt", "Ketinggian (km)"))):
            ttk.Label(form, text=lab).grid(row=0, column=2 + i * 2, padx=(0, 4)); ttk.Entry(form, textvariable=self.pv[k], width=9).grid(row=0, column=3 + i * 2, padx=(0, 14))
        ttk.Button(form, text="Cek medan", style="Accent.TButton", command=self.cmd(self.prediksi)).grid(row=0, column=8, padx=6)
        self.lbl_kes = ttk.Label(f, text="Isi lokasi lalu tekan Cek medan. Lintang utara positif, selatan negatif. Bujur timur positif, barat negatif.",
                                 style="Kes.TLabel", wraplength=1050, justify="left"); self.lbl_kes.pack(anchor="w", pady=(10, 8))
        fr, self.t_pred = self.teks(f); fr.pack(fill="both", expand=True)

    def _tab_lanjutan(self, f):
        ln = ttk.Notebook(f); ln.pack(fill="both", expand=True)
        a, b, c, d = (ttk.Frame(ln, padding=8) for _ in range(4))
        for fr, n in ((a, "Tabel Data"), (b, "Statistik & Fisika"), (c, "Machine Learning"), (d, "Pengaturan")):
            ln.add(fr, text=n)
        # tabel
        top = ttk.Frame(a); top.pack(fill="x", pady=(0, 6))
        ttk.Label(top, text="Tampilkan kelas:").pack(side="left")
        cb = ttk.Combobox(top, textvariable=self.filter, values=["Semua"] + core.KELAS, state="readonly", width=10); cb.pack(side="left", padx=6)
        cb.bind("<<ComboboxSelected>>", lambda e: self.isi_tabel())
        self.lbl_tab = ttk.Label(top, text="Belum ada data."); self.lbl_tab.pack(side="left", padx=10)
        tf = ttk.Frame(a); tf.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(tf, columns=list(KOLOM), show="headings")
        for k, lab in KOLOM.items():
            self.tree.heading(k, text=lab); self.tree.column(k, width=105, anchor="center")
        sb = ttk.Scrollbar(tf, command=self.tree.yview); self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y"); self.tree.pack(fill="both", expand=True)
        # statistik
        fr, self.t_stat = self.teks(b); fr.pack(fill="both", expand=True)
        self.isi_teks(self.t_stat, "Belum ada hasil.")
        # ML
        row = ttk.Frame(c); row.pack(fill="x", pady=(0, 6))
        ttk.Button(row, text="Latih Decision Tree", style="Accent.TButton", command=self.cmd(self.latih)).pack(side="left")
        ttk.Button(row, text="Simpan hasil uji (CSV)", command=self.cmd(self.ekspor_ml)).pack(side="left", padx=6)
        ttk.Button(row, text="Simpan grafik (PNG)", command=self.cmd(lambda: self.simpan_gambar(self.fig_m, self.res))).pack(side="left")
        ttk.Label(row, text="  Memprediksi kelas medan (Lemah, Sedang, Kuat) dari lintang, bujur, dan ketinggian.").pack(side="left")
        pw = ttk.PanedWindow(c, orient="vertical"); pw.pack(fill="both", expand=True)
        fr, self.t_ml = self.teks(pw, height=12); pw.add(fr, weight=1)
        self.isi_teks(self.t_ml, "Jalankan MULAI dulu, lalu tekan Latih Decision Tree.")
        gf = ttk.Frame(pw); pw.add(gf, weight=2)
        self.fig_m = Figure(figsize=(8, 3.4), dpi=100)
        self.cv_m = FigureCanvasTkAgg(self.fig_m, master=gf); self.cv_m.get_tk_widget().pack(fill="both", expand=True)
        # pengaturan
        ttk.Label(d, text="Pengaturan perhitungan (boleh dibiarkan standar)", style="Judul2.TLabel").grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 10))
        for i, (k, lab, hint) in enumerate((("alt", "Ketinggian (km)", "Ketinggian titik di atas permukaan Bumi."),
                                            ("year", "Tahun IGRF", "2020 paling sebanding dengan Model B."),
                                            ("step", "Resolusi grid (°)", "Jarak antartitik, 2 sampai 30. Makin kecil makin banyak titik."),
                                            ("t1", "Batas Lemah|Sedang (µT)", "Medan di bawah angka ini masuk kelas Lemah."),
                                            ("t2", "Batas Sedang|Kuat (µT)", "Medan di atas angka ini masuk kelas Kuat."))):
            ttk.Label(d, text=lab).grid(row=i + 1, column=0, sticky="w", pady=4)
            ttk.Entry(d, textvariable=self.v[k], width=9).grid(row=i + 1, column=1, padx=12)
            ttk.Label(d, text=hint, style="Kecil.TLabel").grid(row=i + 1, column=2, sticky="w")
        bt = ttk.Frame(d); bt.grid(row=7, column=0, columnspan=3, sticky="w", pady=16)
        ttk.Button(bt, text="Terapkan dan hitung ulang", style="Accent.TButton", command=self.cmd(self.terapkan)).pack(side="left")
        ttk.Button(bt, text="Kembalikan standar", command=self.reset_param).pack(side="left", padx=8)

    def _keys(self):
        for k, fn in (("<Control-o>", self.muat), ("<Control-s>", self.ekspor_csv), ("<F5>", self.terapkan)):
            self.bind_all(k, self.cmd(fn))
        self.bind_all("<F1>", lambda e: self.bantuan(0)); self.bind_all("<Control-q>", lambda e: self.destroy())

    # ---------- logika ----------
    def params(self):
        try:
            p = {k: float(v.get()) for k, v in self.v.items()}
        except ValueError:
            raise ValueError("Semua pengaturan harus berupa angka.")
        if p["alt"] < 0:
            raise ValueError("Ketinggian tidak boleh negatif.")
        if not 2 <= p["step"] <= 30:
            raise ValueError("Resolusi grid harus antara 2 dan 30 derajat.")
        if p["t1"] >= p["t2"]:
            raise ValueError("Batas Lemah|Sedang harus lebih kecil dari batas Sedang|Kuat.")
        return p

    def buat_grid(self):
        p = self.params()
        self.raw, self.src = core.make_grid(p["step"], p["alt"], p["year"]); self.mode = "grid"; self.res = None

    def grid_analisis(self):
        self.set_status("Menghitung, mohon tunggu..."); self.update_idletasks()
        self.buat_grid(); self.analisis()

    def terapkan(self):
        if self.mode == "file" and self.raw is not None:
            self.analisis()
        else:
            self.grid_analisis()

    def muat(self):
        path = filedialog.askopenfilename(title="Muat data", filetypes=[("Excel/CSV", "*.xlsx *.xls *.csv"), ("Semua file", "*.*")])
        if not path:
            return
        self.raw, self.src = core.load_table(path, self.params()["year"]); self.mode = "file"; self.res = None
        self.analisis(); self.set_status(f"{len(self.raw)} baris dimuat dari {path}")

    def analisis(self):
        p = self.params()
        if self.raw is None:
            self.buat_grid()
        self.p = p
        self.df = core.analyze(self.raw, p["t1"], p["t2"]); self.res = None
        fit = core.dipole_fit(self.df)
        self.isi_teks(self.t_ring, core.ringkasan(self.df, p, self.src))
        self.isi_teks(self.t_stat, core.stats_text(self.df, p, self.src, fit))
        self.isi_tabel(); self.gambar()
        self.nb.select(1); self.set_status(f"Selesai: {len(self.df)} titik. Sumber data acuan: {self.src}")

    def isi_tabel(self):
        self.tree.delete(*self.tree.get_children())
        if self.df is None:
            return
        d = self.df if self.filter.get() == "Semua" else self.df[self.df.Kelas == self.filter.get()]
        for _, r in d.head(1000).iterrows():
            self.tree.insert("", "end", values=[r[c] if c == "Kelas" else f"{r[c]:.2f}" for c in KOLOM])
        self.lbl_tab.config(text=f"{len(d)} baris" + (" (ditampilkan 1000 pertama)" if len(d) > 1000 else ""))

    def gambar(self):
        if self.df is None:
            return
        core.draw_chart(self.fig_g, self.df, self.grafik.get(), self.p); self.cv_g.draw()

    def latih(self):
        if self.df is None:
            raise ValueError("Tekan MULAI dulu di tab \"1. Mulai\".")
        self.res = core.train_ml(self.df)
        self.isi_teks(self.t_ml, self.res["text"]); core.draw_ml(self.fig_m, self.res); self.cv_m.draw()
        self.set_status("Decision Tree selesai dilatih.")

    def pilih_kota(self):
        lat, lon = KOTA[self.kota.get()]
        self.pv["lat"].set(str(lat)); self.pv["lon"].set(str(lon)); self.pv["alt"].set("0")

    def prediksi(self):
        try:
            lat, lon, alt = (float(self.pv[k].get()) for k in ("lat", "lon", "alt"))
        except ValueError:
            raise ValueError("Lintang, bujur, dan ketinggian harus berupa angka.")
        if abs(lat) > 90 or abs(lon) > 180 or alt < 0:
            raise ValueError("Lintang -90..90, bujur -180..180, ketinggian 0 atau lebih.")
        kes, rinci = core.predict_point(lat, lon, alt, self.params(), self.res)
        self.lbl_kes.config(text=kes); self.isi_teks(self.t_pred, rinci)

    def reset_param(self):
        for k, x in DEFAULT.items():
            self.v[k].set(x)
        self.set_status("Pengaturan dikembalikan ke standar. Tekan \"Terapkan dan hitung ulang\".")

    def ekspor_csv(self):
        if self.df is None:
            raise ValueError("Belum ada data. Tekan MULAI dulu.")
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")])
        if path:
            self.df.to_csv(path, index=False); self.set_status(f"Tersimpan: {path}")

    def ekspor_ml(self):
        if self.res is None:
            raise ValueError("Latih Decision Tree dulu.")
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")])
        if path:
            self.res["test"].to_csv(path, index=False); self.set_status(f"Tersimpan: {path}")

    def simpan_gambar(self, fig, ada=True):
        if (self.df if fig is self.fig_g else ada) is None:
            raise ValueError("Belum ada grafik untuk disimpan.")
        path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG", "*.png")])
        if path:
            fig.savefig(path, dpi=150); self.set_status(f"Tersimpan: {path}")

    def bantuan(self, idx=0):
        w = tk.Toplevel(self); w.title("Bantuan"); w.geometry("820x560"); nb = ttk.Notebook(w); nb.pack(fill="both", expand=True, padx=8, pady=8)
        for nama, isi in HELP:
            fr, t = self.teks(nb); nb.add(fr, text=nama); self.isi_teks(t, isi)
        nb.select(idx)

    def tentang(self):
        w = tk.Toplevel(self); w.title("Tentang Aplikasi"); w.geometry("580x520"); w.configure(bg=BG); w.resizable(False, False)
        f = ttk.Frame(w, padding=24); f.pack(fill="both", expand=True)
        ttk.Label(f, text=JUDUL, style="Judul2.TLabel", wraplength=520, justify="left").pack(anchor="w")
        ttk.Label(f, text=MATKUL, style="Isi.TLabel", wraplength=520, justify="left").pack(anchor="w", pady=(6, 14))
        ttk.Label(f, text="DIBUAT OLEH", style="Kecil.TLabel").pack(anchor="w")
        for peran, nama in KELOMPOK:
            ttk.Label(f, text=f"{peran}: {nama}", style="Isi.TLabel").pack(anchor="w", pady=1)
        ttk.Label(f, text="TENTANG APLIKASI", style="Kecil.TLabel").pack(anchor="w", pady=(16, 0))
        ttk.Label(f, text=INTRO, style="Isi.TLabel", wraplength=520, justify="left").pack(anchor="w", pady=(2, 0))
        ttk.Label(f, text="Dibuat dengan Python: Tkinter, pandas, NumPy, scikit-learn, Matplotlib. Rujukan: IGRF (IAGA/NOAA) dan Britannica, Magnetism.",
                  style="Isi.TLabel", wraplength=520, justify="left").pack(anchor="w", pady=(10, 0))
        bt = ttk.Frame(f); bt.pack(anchor="w", pady=18)
        ttk.Button(bt, text="Buka Website Proyek", command=lambda: webbrowser.open(WEBSITE)).pack(side="left")
        ttk.Button(bt, text="Buka Repositori GitHub", command=lambda: webbrowser.open(GITHUB)).pack(side="left", padx=8)
        ttk.Button(bt, text="Tutup", command=w.destroy).pack(side="left")


if __name__ == "__main__":
    App().mainloop()
