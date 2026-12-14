import tkinter as tk
from tkinter import ttk, messagebox
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import model
import plots

NAVY, LIGHT = "#0b2545", "#d6ecfa"
ANGGOTA = ["Christopher Alexander K", "Ghaisan Naufal Arliansyah",
           "Hekkel Rasky MF", "Najib Ahmad Al-Ghifari"]


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Kalkulator Medan Magnet Bumi")
        self.geometry("1100x760")
        luar = tk.Canvas(self, bg="white", highlightthickness=0)
        bar = ttk.Scrollbar(self, command=luar.yview)
        luar.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        luar.pack(fill="both", expand=True)
        isi = tk.Frame(luar, bg="white")
        win = luar.create_window(0, 0, window=isi, anchor="nw")
        isi.bind("<Configure>", lambda e: luar.configure(scrollregion=luar.bbox("all")))
        luar.bind("<Configure>", lambda e: luar.itemconfigure(win, width=e.width))
        self.bind_all("<MouseWheel>", lambda e: luar.yview_scroll(-1 if e.delta > 0 else 1, "units"))
        self.bind_all("<Button-4>", lambda e: luar.yview_scroll(-3, "units"))
        self.bind_all("<Button-5>", lambda e: luar.yview_scroll(3, "units"))
        self.luar = luar

        kepala = tk.Frame(isi, bg=NAVY, pady=12)
        kepala.pack(fill="x")
        for teks, font in (("KALKULATOR MEDAN MAGNET BUMI", ("Segoe UI", 20, "bold")),
                           ("Perhitungan Medan Magnet Bumi Menggunakan Model Dipol Sederhana "
                            "dan Dipol Miring IGRF-13", ("Segoe UI", 11)),
                           ("Kontributor: " + "  •  ".join(ANGGOTA), ("Segoe UI", 9))):
            tk.Label(kepala, text=teks, font=font, fg="white", bg=NAVY).pack()

        form = self.bagian(isi, "1. Input Koordinat")
        self.input = []
        for i, teks in enumerate(("Lintang (°), −90 s.d. 90", "Bujur (°), −180 s.d. 180",
                                  "Ketinggian (km)")):
            tk.Label(form, text=teks, bg="white").grid(row=0, column=i, sticky="w", padx=6)
            e = ttk.Entry(form, width=22)
            e.grid(row=1, column=i, padx=6)
            e.bind("<Return>", lambda ev: self.hitung("AB"))
            self.input.append(e)
        tombol = tk.Frame(form, bg="white")
        tombol.grid(row=2, column=0, columnspan=3, pady=8, sticky="w")
        for teks, cmd in (("Model Dipol Sederhana", lambda: self.hitung("A")),
                          ("Model Dipol Miring IGRF-13", lambda: self.hitung("B")),
                          ("Hitung Semua", lambda: self.hitung("AB")),
                          ("Reset", self.reset)):
            tk.Button(tombol, text=teks, command=cmd, bg=NAVY, fg="white",
                      activebackground="#5fa8d3", padx=10).pack(side="left", padx=6)

        self.kartu = self.bagian(isi, "2. Hasil Perhitungan")
        vis = self.bagian(isi, "3. Visualisasi Medan Magnet")
        tk.Label(vis, bg="white", wraplength=1000, justify="left", text=
                 "Representasi matematis model, bukan pengukuran langsung. Penampang memuat sumbu "
                 "magnetik; titik diputar mengelilingi sumbu itu ke bidang gambar (dipol simetris, "
                 "sehingga lintang magnetik dan arah medan tetap). Panah jingga hanya menunjukkan "
                 "arah. Kutub geomagnetik utara secara fisika adalah kutub selatan magnet. "
                 "Diagram 3D dapat diputar dengan mouse.").pack(anchor="w")
        self.fig = Figure(figsize=(10, 8), dpi=100)
        self.kanvas = FigureCanvasTkAgg(self.fig, vis)
        self.kanvas.get_tk_widget().pack(fill="x")
        langkah = self.bagian(isi, "4. Langkah Perhitungan")
        self.teks = tk.Text(langkah, height=32, font=("Consolas", 10), wrap="word",
                            relief="flat", bg="#f4f9fd")
        self.teks.pack(fill="x")
        self.reset()

    def bagian(self, induk, judul):
        f = tk.LabelFrame(induk, text=judul, bg="white", fg=NAVY,
                          font=("Segoe UI", 12, "bold"), padx=10, pady=8)
        f.pack(fill="x", padx=16, pady=8)
        return f

    def tulis(self, isi):
        self.teks.configure(state="normal")
        self.teks.delete("1.0", "end")
        self.teks.insert("1.0", isi)
        self.teks.configure(state="disabled")

    def bersihkan_hasil(self, pesan="Belum ada hasil."):
        for w in self.kartu.winfo_children():
            w.destroy()
        tk.Label(self.kartu, text=pesan, bg="white").pack(anchor="w")
        self.fig.clear()
        self.kanvas.draw_idle()
        self.tulis("")

    def reset(self):
        for e in self.input:
            e.delete(0, "end")
        self.bersihkan_hasil()
        self.luar.yview_moveto(0)

    def hitung(self, pilihan):
        try:
            v = model.validasi(*(e.get() for e in self.input))
        except ValueError as err:
            self.bersihkan_hasil()
            messagebox.showerror("Input tidak valid", str(err))
            return
        self.bersihkan_hasil("")
        for w in self.kartu.winfo_children():
            w.destroy()
        for k in pilihan:
            nama, hitung, format_hasil = (
                ("Model A: Dipol Sederhana", model.model_a, model.hasil_a) if k == "A" else
                ("Model B: Dipol Miring (IGRF-13 derajat 1)", model.model_b, model.hasil_b))
            kartu = tk.Frame(self.kartu, bg=LIGHT, padx=16, pady=10)
            kartu.pack(side="left", fill="both", expand=True, padx=6)
            tk.Label(kartu, text=nama, bg=LIGHT, fg=NAVY, font=("Segoe UI", 11, "bold")).pack(anchor="w")
            tk.Label(kartu, text=format_hasil(hitung(*v)), bg=LIGHT, justify="left",
                     font=("Consolas", 11)).pack(anchor="w")
        plots.gambar(self.fig, *v, pilihan)
        self.kanvas.draw_idle()
        self.tulis("\n".join((model.langkah_a if k == "A" else model.langkah_b)(*v) for k in pilihan))


if __name__ == "__main__":
    App().mainloop()
