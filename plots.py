"""Diagram dipol (bidang meridian) dan diagram vektor."""
import math
import numpy as np
from matplotlib.patches import Circle
import model

NAVY, LIGHT = "#0b2545", "#5fa8d3"


def dipol(ax, lat, lon, h, miring):
    t = math.radians(model.TILT if miring else 0)
    m = np.array([-math.sin(t), math.cos(t)])      # sumbu magnetik (ke utara)
    e = np.array([math.cos(t), math.sin(t)])       # arah tegak lurus sumbu
    ax.add_patch(Circle((0, 0), 1, fc="#dbeefa", ec=NAVY))
    lam = np.linspace(-1.5, 1.5, 300)
    for L in (1.5, 2.2, 3.2, 4.5):                 # garis medan: r = L cos²λ
        a = lam[L * np.cos(lam)**2 >= 1]
        r = L * np.cos(a)**2
        for sisi in (1, -1):
            p = np.outer(sisi * r * np.cos(a), e) + np.outer(r * np.sin(a), m)
            ax.plot(*p.T, color=LIGHT, lw=1)
            q = sisi * L * e                       # panah di ekuator: searah +m
            ax.annotate("", q + .12 * m, q - .12 * m,
                        arrowprops=dict(arrowstyle="-|>", color=LIGHT))
    ax.plot([0, 0], [-1.7, 1.7], "--", color="gray", label="Sumbu rotasi")
    ax.plot(*np.array([-1.5 * m, 1.5 * m]).T, color="#c0392b", label="Sumbu magnetik")
    for tanda, teks in ((1, "Kutub geomagnetik U"), (-1, "Kutub geomagnetik S")):
        ax.plot(*(tanda * m), "o", color="#c0392b")
        ax.annotate(teks, tanda * m * 1.65, ha="center", fontsize=7)
    # Lintang magnetik titik: sudut terhadap sumbu dipol
    la0, lo0, lap, lop = map(math.radians, (lat, lon, 90 - math.degrees(t), model.POLE_LON))
    sl = math.sin(la0) * math.sin(lap) + math.cos(la0) * math.cos(lap) * math.cos(lo0 - lop)
    lm = math.asin(max(-1, min(1, sl)))
    rhat = math.cos(lm) * e + math.sin(lm) * m
    radius = (model.R + h) / model.R
    P = min(radius, 4) * rhat
    B = -3 * math.sin(lm) * math.cos(lm) * e + (math.cos(lm)**2 - 2 * math.sin(lm)**2) * m
    B /= np.linalg.norm(B)
    ax.plot(*P, "o", color=NAVY, ms=8, zorder=5, label="Titik pengamatan")
    ax.annotate("", P + .9 * B, P, zorder=6,
                arrowprops=dict(arrowstyle="-|>", color="#e67e22", lw=2.5))
    info = f"lintang magnetik = {math.degrees(lm):.2f}°"
    if miring:
        info += (f"\nkemiringan {model.TILT:.2f}°; kutub U {model.POLE_LAT:.2f}° LU, "
                 f"{abs(model.POLE_LON):.2f}° BB")
    if radius > 4:
        info += "\n(jarak titik dipotong pada 4 R agar terlihat)"
    ax.set_title(("Model B: dipol miring\n" if miring else "Model A: dipol sederhana\n") + info,
                 fontsize=9, color=NAVY)
    ax.set(xlim=(-4.8, 4.8), ylim=(-3.2, 3.2), aspect="equal", xticks=[], yticks=[])
    ax.legend(fontsize=7, loc="lower right")


def vektor(ax, r, miring):
    X, Y, Z = (r["X"], r["Y"], r["Z"]) if miring else (r["BH"], 0.0, r["BZ"])
    H, F, D = math.hypot(X, Y), math.hypot(X, Y, Z), r["D"] if miring else 0.0
    # sumbu plot: (Timur, Utara, Bawah)
    for nama, v, nilai, warna in (("X utara", (0, X, 0), X, "#2e86de"),
                                  ("Y timur", (Y, 0, 0), Y, "#27ae60"),
                                  ("Z bawah", (0, 0, Z), Z, "#8e44ad"),
                                  ("H horizontal", (Y, X, 0), H, "#e67e22"),
                                  ("F total", (Y, X, Z), F, "#c0392b")):
        ax.quiver(0, 0, 0, *v, color=warna, lw=2, arrow_length_ratio=.1,
                  label=f"{nama} = {nilai:.3f} µT")
    s = 1.05 * max(F, 1e-12)
    ax.set(xlim=(-s, s), ylim=(-s, s), zlim=(s, -s),
           xlabel="Timur", ylabel="Utara", zlabel="Bawah")
    ax.set_title(f"Vektor Model {'B' if miring else 'A'}:  I = {r['I']:.2f}°,  D = "
                 + ("-" if D is None else f"{D:.2f}°"), fontsize=9, color=NAVY)
    ax.legend(fontsize=7, loc="upper left")
    ax.view_init(elev=20, azim=-35)


def gambar(fig, lat, lon, h, pilihan):
    fig.clear()
    n = len(pilihan)
    for i, k in enumerate(pilihan):
        miring = k == "B"
        dipol(fig.add_subplot(2, n, i + 1), lat, lon, h, miring)
        r = (model.model_b if miring else model.model_a)(lat, lon, h)
        vektor(fig.add_subplot(2, n, n + i + 1, projection="3d"), r, miring)
    fig.subplots_adjust(left=.02, right=.98, top=.93, bottom=.03, hspace=.15)
