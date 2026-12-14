"""Analisis Medan Magnet Bumi: model dipol dan validasi IGRF (aplikasi desktop, Tkinter)."""
import webbrowser
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

import core

GITHUB = "https://github.com/hekkelrasky/MedanMagnetDipolSederhana"
BG, INK, RUST = "#EEEAE0", "#1A1915", "#B8420F"
TABS = ["Data", "Statistik & Fisika", "Grafik", "Machine Learning", "Prediksi"]
KOLOM = ["Latitude", "Longitude", "Altitude_km", "Total_uT", "Model_A_uT", "Model_B_uT",
         "Galat_A_pct", "Galat_B_pct", "Inclination_degree", "Kelas"]
DEFAULT = {"alt": "0", "year": "2020", "step": "10", "t1": "35", "t2": "50"}

HELP = [
("Panduan", """ALUR PENGGUNAAN
1. Siapkan data: File > Buat Data Grid (titik di seluruh dunia) atau File > Muat Data (CSV/Excel dengan kolom
   Latitude dan Longitude; file hasil aplikasi web juga bisa dibuka).
2. Atur parameter di bagian atas: ketinggian, tahun, resolusi grid, dan batas kelas.
3. Klik Analisis (F5): model A dan B dihitung lalu dibandingkan dengan data acuan.
4. Tab Data: tabel hasil, bisa difilter per kelas.
5. Tab Statistik & Fisika: ringkasan, RMSE model, regresi dipol, distribusi kelas.
6. Tab Grafik: peta medan, medan vs lintang, histogram, galat model, jumlah per kelas.
7. Klik Latih ML (F6): Decision Tree memprediksi kelas medan dari lintang, bujur, dan ketinggian.
8. Tab Prediksi: isi lokasi lalu klik Klasifikasikan.

PINTASAN KEYBOARD
Ctrl+O muat data | F5 analisis | F6 latih ML | Ctrl+S ekspor CSV | F1 bantuan | Ctrl+Q keluar

CATATAN
- Mengubah ketinggian, tahun, atau resolusi grid: klik Buat Data Grid lagi.
- Mengubah batas kelas: klik Analisis lagi, lalu Latih ML lagi."""),
("Kelas Medan", """KETERANGAN KELAS MEDAN (berdasarkan medan total F data acuan)
Lemah  : F < batas pertama (standar 35 µT). Terutama sekitar ekuator dan Atlantik Selatan.
Sedang : batas pertama <= F < batas kedua (standar 50 µT). Umumnya lintang menengah.
Kuat   : F >= batas kedua. Dekat kutub magnet, tempat medan mencapai sekitar 60 µT.

Batas standar hanyalah pilihan pengelompokan dalam aplikasi ini, bukan standar baku."""),
("Parameter", """KETERANGAN PARAMETER
Ketinggian (km)   : ketinggian titik di atas permukaan Bumi. Medan dipol turun sebagai 1/r^3.
Tahun             : tahun data IGRF (paket pyIGRF14). Model B memakai koefisien 2020, jadi 2020 paling sebanding.
Resolusi grid (°) : jarak antartitik lintang dan bujur (2 sampai 30). Makin kecil, makin banyak titik.
Batas Lemah|Sedang (µT) : pemisah kelas Lemah dan Sedang.
Batas Sedang|Kuat (µT)  : pemisah kelas Sedang dan Kuat.

Input tab Prediksi: lintang (-90..90), bujur (-180..180), ketinggian (km)."""),
("Fisika & Algoritma", """MODEL
f = (R / (R + h))^3
Model A (dipol sederhana): H = B0 f cos(phi) ; Z = 2 B0 f sin(phi) ; F = sqrt(H^2 + Z^2) ; tan I = 2 tan(phi) ; B0 = 30 µT
Model B (dipol miring)   : suku derajat 1 IGRF-13 (g10 = -29404.8, g11 = -1450.9, h11 = 4652.5 nT)
Data acuan               : IGRF penuh lewat pyIGRF14; jika tidak terpasang, dipakai Model B (ditandai di kolom sumber)

ALGORITMA
Buat atau muat data -> hitung data acuan -> hitung model A dan B -> hitung galat (%) dan RMSE ->
beri label kelas dari medan total -> regresi kuadrat terkecil untuk g10, g11, h11 (B0, kemiringan, kutub) ->
Decision Tree (fitur: lintang, bujur, ketinggian; uji 20% per kelas) dibandingkan dengan baseline.

Momen dipol m = 4 pi R^3 B0 / mu0."""),
("Tentang", """ANALISIS MEDAN MAGNET BUMI: MODEL DIPOL DAN VALIDASI IGRF
Proyek Algoritma dan Pemrograman, kode B04 (Earth Magnetic Field).
Untuk pelajar SMA dan mahasiswa fisika.

Dibuat dengan Python (Tkinter, pandas, NumPy, scikit-learn, Matplotlib).
Rujukan: IGRF (IAGA/NOAA) dan Britannica, Magnetism.
Website proyek: """ + GITHUB),
]


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Analisis Medan Magnet Bumi: Model Dipol dan Validasi IGRF")
        self.geometry("1280x820"); self.minsize(1000, 650); self.configure(bg=BG)
        self.raw = self.df = self.res = None
        self.src, self.p = "", {}
        self._gaya(); self._vars(); self._menu(); self._toolbar(); self._params(); self._status(); self._tabs(); self._keys()
        self.set_status("Belum ada data. Klik Buat Data Grid atau Muat Data (Ctrl+O).")

    # ---------- dasar ----------
    def _gaya(self):
        s = ttk.Style(self); s.theme_use("clam")
        s.configure(".", background=BG, foreground=INK, font=("Segoe UI", 10))
        s.configure("TNotebook", background=BG)
        s.configure("TNotebook.Tab", padding=(16, 8), font=("Segoe UI", 10, "bold"))
        s.map("TNotebook.Tab", background=[("selected", "#FFFFFF")], foreground=[("selected", RUST)])
        s.configure("TButton", padding=(12, 6))
        s.configure("Accent.TButton", background=INK, foreground="white", padding=(14, 6))
        s.map("Accent.TButton", background=[("active", RUST)])
        s.configure("Treeview", rowheight=24, font=("Segoe UI", 10))
        s.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))

    def _vars(self):
        self.v = {k: tk.StringVar(value=x) for k, x in DEFAULT.items()}
        self.filter = tk.StringVar(value="Semua")
        self.grafik = tk.StringVar(value=core.GRAFIK[0])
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
        t = tk.Text(fr, wrap="word", font=("Consolas", 10), bg="white", relief="flat", yscrollcommand=sb.set, state="disabled", **kw)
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
        cas("File", [("Buat Data Grid", c(self.grid_analisis)), ("Muat Data...", c(self.muat), "Ctrl+O"),
                     ("Ekspor Hasil ke CSV...", c(self.ekspor_csv), "Ctrl+S"), ("Simpan Grafik (PNG)...", c(self.simpan_gambar)),
                     None, ("Keluar", self.destroy, "Ctrl+Q")])
        cas("Analisis", [("Jalankan Analisis", c(self.analisis), "F5"), None,
                         ("Preset batas kelas: standar (35 dan 50 µT)", lambda: self.preset("35", "50")),
                         ("Preset batas kelas: lebih sensitif (30 dan 45 µT)", lambda: self.preset("30", "45")),
                         ("Reset Semua Parameter", self.reset_param)])
        cas("Tampilan", [(f"Tab {n}", (lambda i=i: self.nb.select(i))) for i, n in enumerate(TABS)])
        cas("Machine Learning", [("Latih Model (Decision Tree)", c(self.latih), "F6"),
                                 ("Ekspor Hasil Pengujian ML (CSV)...", c(self.ekspor_ml)),
                                 ("Buka Form Prediksi", lambda: self.nb.select(4))])
        cas("Bantuan", [("Panduan Penggunaan", lambda: self.bantuan(0), "F1"), ("Keterangan Kelas Medan", lambda: self.bantuan(1)),
                        ("Keterangan Parameter", lambda: self.bantuan(2)), ("Fisika dan Algoritma", lambda: self.bantuan(3)), None,
                        ("Buka Website GitHub", lambda: webbrowser.open(GITHUB)), ("Tentang Aplikasi", lambda: self.bantuan(4))])

    def _toolbar(self):
        bar = ttk.Frame(self, padding=(10, 8)); bar.pack(fill="x"); c = self.cmd
        for txt, fn, st in (("Buat Data Grid", self.grid_analisis, "Accent.TButton"), ("Muat Data", self.muat, "TButton"),
                            ("Analisis", self.analisis, "TButton"), ("Latih ML", self.latih, "TButton"),
                            ("Ekspor CSV", self.ekspor_csv, "TButton")):
            ttk.Button(bar, text=txt, style=st, command=c(fn)).pack(side="left", padx=(0, 6))
        ttk.Button(bar, text="Bantuan (F1)", command=lambda: self.bantuan(0)).pack(side="right")

    def _params(self):
        fr = ttk.LabelFrame(self, text="Parameter", padding=(10, 6)); fr.pack(fill="x", padx=10, pady=(0, 6))
        for i, (k, lab) in enumerate((("alt", "Ketinggian (km)"), ("year", "Tahun IGRF"), ("step", "Resolusi grid (°)"),
                                      ("t1", "Batas Lemah|Sedang (µT)"), ("t2", "Batas Sedang|Kuat (µT)"))):
            ttk.Label(fr, text=lab).grid(row=0, column=i * 2, padx=(0, 4), sticky="e")
            ttk.Entry(fr, textvariable=self.v[k], width=7).grid(row=0, column=i * 2 + 1, padx=(0, 16))

    def _status(self):
        self.status = ttk.Label(self, anchor="w", padding=(10, 4), relief="sunken"); self.status.pack(side="bottom", fill="x")

    def _tabs(self):
        self.nb = ttk.Notebook(self); self.nb.pack(fill="both", expand=True, padx=10, pady=(0, 6))
        tabs = [ttk.Frame(self.nb, padding=8) for _ in TABS]
        for f, n in zip(tabs, TABS):
            self.nb.add(f, text=n)
        # Data
        top = ttk.Frame(tabs[0]); top.pack(fill="x", pady=(0, 6))
        ttk.Label(top, text="Tampilkan:").pack(side="left")
        cb = ttk.Combobox(top, textvariable=self.filter, values=["Semua"] + core.KELAS, state="readonly", width=10); cb.pack(side="left", padx=6)
        cb.bind("<<ComboboxSelected>>", lambda e: self.isi_tabel())
        self.lbl_tab = ttk.Label(top, text="Belum ada data."); self.lbl_tab.pack(side="left", padx=10)
        tf = ttk.Frame(tabs[0]); tf.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(tf, columns=KOLOM, show="headings")
        for k in KOLOM:
            self.tree.heading(k, text=k); self.tree.column(k, width=110, anchor="center")
        sb = ttk.Scrollbar(tf, command=self.tree.yview); self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y"); self.tree.pack(fill="both", expand=True)
        # Statistik
        fr, self.t_stat = self.teks(tabs[1]); fr.pack(fill="both", expand=True)
        self.isi_teks(self.t_stat, "Belum ada hasil. Klik Buat Data Grid atau Analisis.")
        # Grafik
        top = ttk.Frame(tabs[2]); top.pack(fill="x", pady=(0, 6))
        ttk.Label(top, text="Jenis grafik:").pack(side="left")
        cg = ttk.Combobox(top, textvariable=self.grafik, values=core.GRAFIK, state="readonly", width=28); cg.pack(side="left", padx=6)
        cg.bind("<<ComboboxSelected>>", lambda e: self.gambar())
        ttk.Button(top, text="Simpan PNG", command=self.cmd(self.simpan_gambar)).pack(side="left", padx=6)
        self.fig_g = Figure(figsize=(8, 5), dpi=100)
        self.cv_g = FigureCanvasTkAgg(self.fig_g, master=tabs[2]); self.cv_g.get_tk_widget().pack(fill="both", expand=True)
        # ML
        pw = ttk.PanedWindow(tabs[3], orient="vertical"); pw.pack(fill="both", expand=True)
        fr, self.t_ml = self.teks(pw, height=14); pw.add(fr, weight=1)
        self.isi_teks(self.t_ml, "Klik Latih ML (F6) setelah analisis.")
        gf = ttk.Frame(pw); pw.add(gf, weight=2)
        self.fig_m = Figure(figsize=(8, 3.6), dpi=100)
        self.cv_m = FigureCanvasTkAgg(self.fig_m, master=gf); self.cv_m.get_tk_widget().pack(fill="both", expand=True)
        # Prediksi
        form = ttk.LabelFrame(tabs[4], text="Input lokasi", padding=10); form.pack(fill="x")
        for i, (k, lab) in enumerate((("lat", "Lintang (°)"), ("lon", "Bujur (°)"), ("alt", "Ketinggian (km)"))):
            ttk.Label(form, text=lab).grid(row=0, column=i * 2, padx=(0, 4)); ttk.Entry(form, textvariable=self.pv[k], width=10).grid(row=0, column=i * 2 + 1, padx=(0, 16))
        ttk.Button(form, text="Klasifikasikan", style="Accent.TButton", command=self.cmd(self.prediksi)).grid(row=0, column=6, padx=6)
        ttk.Button(form, text="Reset Input", command=self.reset_prediksi).grid(row=0, column=7)
        fr, self.t_pred = self.teks(tabs[4]); fr.pack(fill="both", expand=True, pady=(8, 0))
        self.isi_teks(self.t_pred, "Isi lokasi lalu klik Klasifikasikan.")

    def _keys(self):
        for k, fn in (("<Control-o>", self.muat), ("<F5>", self.analisis), ("<F6>", self.latih), ("<Control-s>", self.ekspor_csv)):
            self.bind_all(k, self.cmd(fn))
        self.bind_all("<F1>", lambda e: self.bantuan(0)); self.bind_all("<Control-q>", lambda e: self.destroy())

    # ---------- logika ----------
    def params(self):
        try:
            p = {k: float(v.get()) for k, v in self.v.items()}
        except ValueError:
            raise ValueError("Semua parameter harus berupa angka.")
        if p["alt"] < 0:
            raise ValueError("Ketinggian tidak boleh negatif.")
        if not 2 <= p["step"] <= 30:
            raise ValueError("Resolusi grid harus antara 2 dan 30 derajat.")
        if p["t1"] >= p["t2"]:
            raise ValueError("Batas Lemah|Sedang harus lebih kecil dari batas Sedang|Kuat.")
        return p

    def buat_grid(self):
        p = self.params()
        self.raw, self.src = core.make_grid(p["step"], p["alt"], p["year"])
        self.res = None

    def grid_analisis(self):
        self.buat_grid(); self.analisis()

    def muat(self):
        path = filedialog.askopenfilename(title="Muat data", filetypes=[("Excel/CSV", "*.xlsx *.xls *.csv"), ("Semua file", "*.*")])
        if not path:
            return
        self.raw, self.src = core.load_table(path, self.params()["year"]); self.res = None
        messagebox.showinfo("Data dimuat", f"{len(self.raw)} baris dimuat. Sekarang klik Analisis (F5).")
        self.set_status(f"{len(self.raw)} baris dimuat dari {path}")

    def analisis(self):
        p = self.params()
        if self.raw is None:
            self.buat_grid()
        self.p = p
        self.df = core.analyze(self.raw, p["t1"], p["t2"]); self.res = None
        fit = core.dipole_fit(self.df)
        self.isi_tabel(); self.isi_teks(self.t_stat, core.stats_text(self.df, p, self.src, fit)); self.gambar()
        self.nb.select(1); self.set_status(f"Analisis selesai: {len(self.df)} titik. Sumber: {self.src}")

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
            raise ValueError("Jalankan analisis dulu (F5).")
        self.res = core.train_ml(self.df)
        self.isi_teks(self.t_ml, self.res["text"]); core.draw_ml(self.fig_m, self.res); self.cv_m.draw()
        self.nb.select(3); self.set_status("Model Decision Tree selesai dilatih.")

    def prediksi(self):
        try:
            lat, lon, alt = (float(self.pv[k].get()) for k in ("lat", "lon", "alt"))
        except ValueError:
            raise ValueError("Lintang, bujur, dan ketinggian harus berupa angka.")
        if abs(lat) > 90 or abs(lon) > 180 or alt < 0:
            raise ValueError("Lintang -90..90, bujur -180..180, ketinggian 0 atau lebih.")
        self.isi_teks(self.t_pred, core.predict_point(lat, lon, alt, self.params(), self.res))

    def reset_prediksi(self):
        for k, x in (("lat", "-6.2"), ("lon", "106.8"), ("alt", "0")):
            self.pv[k].set(x)
        self.isi_teks(self.t_pred, "Isi lokasi lalu klik Klasifikasikan.")

    def preset(self, a, b):
        self.v["t1"].set(a); self.v["t2"].set(b); self.set_status(f"Batas kelas: {a} dan {b} µT. Klik Analisis (F5) untuk menerapkan.")

    def reset_param(self):
        for k, x in DEFAULT.items():
            self.v[k].set(x)
        self.set_status("Parameter dikembalikan ke nilai awal. Klik Analisis (F5) untuk menerapkan.")

    def ekspor_csv(self):
        if self.df is None:
            raise ValueError("Belum ada hasil untuk diekspor.")
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")])
        if path:
            self.df.to_csv(path, index=False); self.set_status(f"Tersimpan: {path}")

    def ekspor_ml(self):
        if self.res is None:
            raise ValueError("Latih model dulu (F6).")
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")])
        if path:
            self.res["test"].to_csv(path, index=False); self.set_status(f"Tersimpan: {path}")

    def simpan_gambar(self):
        ml = self.nb.index(self.nb.select()) == 3
        if (self.res if ml else self.df) is None:
            raise ValueError("Belum ada grafik untuk disimpan.")
        path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG", "*.png")])
        if path:
            (self.fig_m if ml else self.fig_g).savefig(path, dpi=150); self.set_status(f"Tersimpan: {path}")

    def bantuan(self, idx=0):
        w = tk.Toplevel(self); w.title("Bantuan"); w.geometry("820x560"); nb = ttk.Notebook(w); nb.pack(fill="both", expand=True, padx=8, pady=8)
        for nama, isi in HELP:
            fr, t = self.teks(nb); nb.add(fr, text=nama); self.isi_teks(t, isi)
        nb.select(idx)
        ttk.Button(w, text="Buka Website GitHub", command=lambda: webbrowser.open(GITHUB)).pack(pady=(0, 8))


if __name__ == "__main__":
    App().mainloop()
