"""Perhitungan murni (tanpa GUI). Sumber persamaan: tilted_dipole() proyek asal."""
import math

R, B0 = 6371.0, 30.0                              # km, µT
G10, G11, H11 = -29404.8, -1450.9, 4652.5         # nT, IGRF-13 epoch 2020.0
M = math.sqrt(G10**2 + G11**2 + H11**2)           # kuat dipol ekuator (nT)
TILT = math.degrees(math.acos(-G10 / M))          # kemiringan sumbu (derajat)
POLE_LAT = 90 - TILT
POLE_LON = (math.degrees(math.atan2(H11, G11)) + 360) % 360 - 180


def validasi(lat, lon, h):
    try:
        v = [float(str(s).strip().replace(",", ".")) for s in (lat, lon, h)]
    except ValueError:
        raise ValueError("Semua input wajib diisi dengan angka.")
    if not all(map(math.isfinite, v)):
        raise ValueError("Input harus bernilai berhingga.")
    if not -90 <= v[0] <= 90:
        raise ValueError("Lintang harus di antara -90° dan 90°.")
    if not -180 <= v[1] <= 180:
        raise ValueError("Bujur harus di antara -180° dan 180°.")
    if not -R < v[2] <= 1e6:
        raise ValueError("Ketinggian harus > -6371 km dan ≤ 1.000.000 km.")
    return v


def model_a(lat, lon, h):
    p, f = math.radians(lat), (R / (R + h))**3
    bh, bz = B0 * f * math.cos(p), 2 * B0 * f * math.sin(p)
    if abs(lat) == 90:
        bh = 0.0
    return {"f": f, "BH": bh, "BZ": bz, "B": math.hypot(bh, bz),
            "I": math.degrees(math.atan2(bz, bh))}


def model_b(lat, lon, h):
    """Hasil medan dalam µT, sudut dalam derajat. D = None bila H praktis nol."""
    th, la = math.radians(90 - lat), math.radians(lon)
    f = (R / (R + h))**3
    s = G11 * math.cos(la) + H11 * math.sin(la)
    br = 2 * f * (G10 * math.cos(th) + s * math.sin(th))
    bt = f * (G10 * math.sin(th) - s * math.cos(th))
    bp = f * (G11 * math.sin(la) - H11 * math.cos(la))
    x, y, z = -bt, bp, -br
    hz = math.hypot(x, y)
    return {"f": f, "s": s, "Br": br, "Bt": bt, "Bp": bp,
            "X": x / 1000, "Y": y / 1000, "Z": z / 1000, "H": hz / 1000,
            "F": math.hypot(hz, z) / 1000,
            "I": math.degrees(math.atan2(z, hz)),
            "D": None if hz <= 1e-9 * abs(z) else math.degrees(math.atan2(y, x))}


def sudut(d):
    return "tidak terdefinisi (H ≈ 0)" if d is None else f"{d:.4f}°"


def hasil_a(r):
    return (f"B_H = {r['BH']:.4f} µT\nB_Z = {r['BZ']:.4f} µT\n"
            f"B   = {r['B']:.4f} µT\nI   = {r['I']:.4f}°")


def hasil_b(r):
    return "\n".join([f"{k} = {r[k]:.4f} µT" for k in "XYZHF"]
                     + [f"I = {r['I']:.4f}°", f"D = {sudut(r['D'])}"])


def langkah_a(lat, lon, h):
    r = model_a(lat, lon, h)
    return f"""MODEL A: DIPOL SEDERHANA (sumbu magnetik = sumbu rotasi; bujur tidak berpengaruh)
1) Faktor ketinggian  f = (R/(R+h))³ = (6371/(6371+({h:g})))³ = {r['f']:.6f}
2) Horizontal  B_H = B₀·f·cos φ = 30 × {r['f']:.6f} × cos({lat:g}°)
                   = 30 × {r['f']:.6f} × {math.cos(math.radians(lat)):.6f} = {r['BH']:.4f} µT
3) Vertikal    B_Z = 2·B₀·f·sin φ = 2 × 30 × {r['f']:.6f} × ({math.sin(math.radians(lat)):.6f})
                   = {r['BZ']:.4f} µT
4) Total       B = √(B_H² + B_Z²) = √({r['BH']:.4f}² + ({r['BZ']:.4f})²) = {r['B']:.4f} µT
5) Inklinasi   I = atan2(B_Z, B_H) = atan2({r['BZ']:.4f}, {r['BH']:.4f}) = {r['I']:.4f}°
"""


def langkah_b(lat, lon, h):
    r = model_b(lat, lon, h)
    th, la = 90 - lat, lon
    t, l = math.radians(th), math.radians(la)
    D = "tidak terdefinisi karena H ≈ 0" if r["D"] is None else \
        f"atan2({r['Y']:.4f}, {r['X']:.4f}) = {r['D']:.4f}°"
    return f"""MODEL B: DIPOL MIRING (hanya koefisien derajat 1 IGRF-13, bukan IGRF penuh)
g10 = {G10}, g11 = {G11}, h11 = {H11} nT
1) θ = 90° − φ = {th:g}°,  λ = {la:g}°,  f = (6371/(6371+({h:g})))³ = {r['f']:.6f}
2) s = g11·cos λ + h11·sin λ
     = ({G11})({math.cos(l):.6f}) + ({H11})({math.sin(l):.6f}) = {r['s']:.3f} nT
3) B_r = 2f(g10·cos θ + s·sin θ)
       = 2({r['f']:.6f})[({G10})({math.cos(t):.6f}) + ({r['s']:.3f})({math.sin(t):.6f})] = {r['Br']:.3f} nT
4) B_θ = f(g10·sin θ − s·cos θ)
       = ({r['f']:.6f})[({G10})({math.sin(t):.6f}) − ({r['s']:.3f})({math.cos(t):.6f})] = {r['Bt']:.3f} nT
5) B_φ = f(g11·sin λ − h11·cos λ)
       = ({r['f']:.6f})[({G11})({math.sin(l):.6f}) − ({H11})({math.cos(l):.6f})] = {r['Bp']:.3f} nT
6) Konversi (1 µT = 1000 nT):
   X = −B_θ = {r['X']:.4f} µT (utara);  Y = B_φ = {r['Y']:.4f} µT (timur);  Z = −B_r = {r['Z']:.4f} µT (bawah)
7) H = √(X² + Y²) = √(({r['X']:.4f})² + ({r['Y']:.4f})²) = {r['H']:.4f} µT
8) F = √(H² + Z²) = √({r['H']:.4f}² + ({r['Z']:.4f})²) = {r['F']:.4f} µT
9) I = atan2(Z, H) = atan2({r['Z']:.4f}, {r['H']:.4f}) = {r['I']:.4f}°
10) D = atan2(Y, X): {D}
"""
