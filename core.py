"""Logika inti: model medan magnet Bumi, data, analisis, machine learning, dan grafik."""
import math
import numpy as np
import pandas as pd

R, B0 = 6371.0, 30.0                         # km, µT (model dipol sederhana)
IGRF13 = (-29404.8, -1450.9, 4652.5)         # g10, g11, h11 (nT), epoch 2020
KELAS = ["Lemah", "Sedang", "Kuat"]
FITUR = ["Latitude", "Longitude", "Altitude_km"]
GRAFIK = ["Peta medan total", "Medan total vs lintang", "Histogram medan total",
          "Galat model vs lintang", "Jumlah data per kelas"]
WARNA = {"Lemah": "#2F5D62", "Sedang": "#C9A227", "Kuat": "#B8420F"}
ALIAS = {"lat": ["latitude", "lat", "lintang"], "lon": ["longitude", "lon", "lng", "bujur"],
         "alt": ["altitude_km", "altitude", "alt", "ketinggian", "ketinggian_km"],
         "tot": ["total_ut", "total", "f", "medan_total"]}


def igrf_module():
    for name in ("pyIGRF14", "pyIGRF"):
        try:
            return __import__(name)
        except ImportError:
            pass
    return None


def model_a(lat, alt=0.0):
    p = np.radians(np.asarray(lat, float))
    f = (R / (R + np.asarray(alt, float))) ** 3
    h, z = B0 * f * np.cos(p), 2 * B0 * f * np.sin(p)
    return {"H": h, "Z": z, "F": np.hypot(h, z), "I": np.degrees(np.arctan2(z, h))}


def model_b(lat, lon, alt=0.0, coef=IGRF13):
    g10, g11, h11 = coef
    th, la = np.radians(90 - np.asarray(lat, float)), np.radians(np.asarray(lon, float))
    f = (R / (R + np.asarray(alt, float))) ** 3
    s = g11 * np.cos(la) + h11 * np.sin(la)
    br = 2 * f * (g10 * np.cos(th) + s * np.sin(th))
    bt = f * (g10 * np.sin(th) - s * np.cos(th))
    bp = f * (g11 * np.sin(la) - h11 * np.cos(la))
    x, y, z = -bt / 1000, bp / 1000, -br / 1000
    h = np.hypot(x, y)
    return {"X": x, "Y": y, "Z": z, "H": h, "F": np.sqrt(h ** 2 + z ** 2),
            "I": np.degrees(np.arctan2(z, h)), "D": np.degrees(np.arctan2(y, x))}


def real_field(lat, lon, alt, year):
    """IGRF penuh lewat pyIGRF14/pyIGRF. None jika paket belum terpasang."""
    m = igrf_module()
    if m is None:
        return None
    lat, lon, alt = np.broadcast_arrays(np.asarray(lat, float), np.asarray(lon, float), np.asarray(alt, float))
    out = np.array([m.igrf_value(float(a), float(b), float(c), float(year))
                    for a, b, c in zip(lat.ravel(), lon.ravel(), alt.ravel())], float)
    return {k: out[:, i].reshape(lat.shape) / (1000 if k in "HXYZF" else 1) for i, k in enumerate("DIHXYZF")}


def reference(lat, lon, alt, year):
    r = real_field(lat, lon, alt, year)
    if r is not None:
        return r, f"IGRF penuh (pyIGRF), tahun {year:g}"
    return model_b(lat, lon, alt), "Model B (IGRF-13 derajat 1). Pasang pyIGRF14 untuk data IGRF penuh"


def _frame(lat, lon, alt, ref):
    return pd.DataFrame({"Latitude": lat, "Longitude": lon, "Altitude_km": alt,
                         "X_uT": ref["X"], "Y_uT": ref["Y"], "Z_uT": ref["Z"], "Total_uT": ref["F"],
                         "Horizontal_uT": ref["H"], "Vertical_uT": ref["Z"], "Inclination_degree": ref["I"]})


def make_grid(step, alt, year):
    LON, LAT = np.meshgrid(np.arange(-180, 180, step), np.arange(-85, 85.01, step))
    lat, lon = LAT.ravel(), LON.ravel()
    alt_a = np.full_like(lat, float(alt))
    ref, src = reference(lat, lon, alt_a, year)
    return _frame(lat, lon, alt_a, ref), src


def load_table(path, year=2020.0):
    df = pd.read_excel(path) if path.lower().endswith((".xlsx", ".xls")) else pd.read_csv(path)
    low = {str(c).lower().strip(): c for c in df.columns}
    pick = lambda k: next((low[a] for a in ALIAS[k] if a in low), None)
    clat, clon, calt, ctot = pick("lat"), pick("lon"), pick("alt"), pick("tot")
    if clat is None or clon is None:
        raise ValueError("Kolom lintang dan bujur tidak ditemukan (Latitude, Longitude).")
    d = pd.DataFrame({"Latitude": pd.to_numeric(df[clat], errors="coerce"),
                      "Longitude": pd.to_numeric(df[clon], errors="coerce"),
                      "Altitude_km": pd.to_numeric(df[calt], errors="coerce").fillna(0) if calt else 0.0})
    ok = d.Latitude.abs().le(90) & d.Longitude.abs().le(180)
    d = d[ok]
    if d.empty:
        raise ValueError("Tidak ada baris valid (lintang -90..90, bujur -180..180).")
    ref, src = reference(d.Latitude.values, d.Longitude.values, d.Altitude_km.values, year)
    out = _frame(d.Latitude.values, d.Longitude.values, d.Altitude_km.values, ref)
    if ctot is not None:
        tot = pd.to_numeric(df.loc[d.index, ctot], errors="coerce").values
        out["Total_uT"] = np.where(np.isnan(tot), out["Total_uT"], tot)
        src = f"kolom {ctot} pada file (komponen lain dari {src})"
    return out.reset_index(drop=True), src


def analyze(df, t1, t2):
    d = df.copy()
    d["Model_A_uT"] = model_a(d.Latitude, d.Altitude_km)["F"]
    d["Model_B_uT"] = model_b(d.Latitude, d.Longitude, d.Altitude_km)["F"]
    for m in "AB":
        d[f"Galat_{m}_pct"] = (d[f"Model_{m}_uT"] - d.Total_uT) / d.Total_uT * 100
    d["Kelas"] = pd.cut(d.Total_uT, [-np.inf, t1, t2, np.inf], labels=KELAS, right=False).astype(str)
    return d


def dipole_fit(d):
    lat, lon, f = d.Latitude.values, d.Longitude.values, (R / (R + d.Altitude_km.values)) ** 3
    th, la = np.radians(90 - lat), np.radians(lon)
    A = np.vstack([np.column_stack([-np.sin(th), np.cos(th) * np.cos(la), np.cos(th) * np.sin(la)]),
                   np.column_stack([np.zeros_like(th), np.sin(la), -np.cos(la)]),
                   -2 * np.column_stack([np.cos(th), np.sin(th) * np.cos(la), np.sin(th) * np.sin(la)])]) * np.tile(f, 3)[:, None]
    obs = np.concatenate([d.X_uT, d.Y_uT, d.Z_uT]) * 1000
    (g10, g11, h11), *_ = np.linalg.lstsq(A, obs, rcond=None)
    b0 = math.sqrt(g10 ** 2 + g11 ** 2 + h11 ** 2)
    tilt = math.degrees(math.acos(-g10 / b0))
    return {"g10": g10, "g11": g11, "h11": h11, "B0": b0 / 1000, "tilt": tilt, "pole_lat": 90 - tilt,
            "pole_lon": (math.degrees(math.atan2(h11, g11)) + 360) % 360 - 180,
            "moment": (R * 1000) ** 3 * b0 * 1e-9 / 1e-7}


def stats_text(d, p, src, fit):
    rm = lambda c: float(np.sqrt(np.mean((d[c] - d.Total_uT) ** 2)))
    L = [f"Sumber data      : {src}", f"Jumlah titik     : {len(d)}",
         f"Medan total (µT) : min {d.Total_uT.min():.2f} | rata-rata {d.Total_uT.mean():.2f} | maks {d.Total_uT.max():.2f}",
         f"Ketinggian (km)  : {d.Altitude_km.min():g} sampai {d.Altitude_km.max():g}", "",
         "PERBANDINGAN MODEL TERHADAP DATA",
         f"Model A (dipol sederhana)   : RMSE {rm('Model_A_uT'):.2f} µT | galat rata-rata {d.Galat_A_pct.abs().mean():.1f}%",
         f"Model B (IGRF-13 derajat 1) : RMSE {rm('Model_B_uT'):.2f} µT | galat rata-rata {d.Galat_B_pct.abs().mean():.1f}%", "",
         f"Batas kelas: Lemah < {p['t1']:g} <= Sedang < {p['t2']:g} <= Kuat (µT)", "Distribusi kelas:"]
    cnt = d.Kelas.value_counts()
    L += [f"  {k:<7}: {int(cnt.get(k, 0))} ({cnt.get(k, 0) / len(d) * 100:.1f}%)" for k in KELAS]
    if fit:
        L += ["", "REGRESI DIPOL (kuadrat terkecil pada komponen X, Y, Z)",
              f"g10 = {fit['g10']:.0f} | g11 = {fit['g11']:.0f} | h11 = {fit['h11']:.0f} nT",
              f"B0 = {fit['B0']:.2f} µT | sumbu miring {fit['tilt']:.1f}° | kutub geomagnetik {fit['pole_lat']:.1f}° LU, {fit['pole_lon']:.1f}° BT",
              f"Momen dipol m = 4πR³B0/µ0 = {fit['moment']:.2e} A·m²"]
    return "\n".join(L)


def ringkasan(d, p, src):
    kuat, lemah = d.loc[d.Total_uT.idxmax()], d.loc[d.Total_uT.idxmin()]
    ga, gb = d.Galat_A_pct.abs().mean(), d.Galat_B_pct.abs().mean()
    L = [f"Medan magnet dihitung di {len(d)} titik di seluruh dunia (ketinggian rata-rata {d.Altitude_km.mean():g} km).", "",
         f"•  Medan terkuat: {kuat.Total_uT:.1f} µT, di sekitar lintang {kuat.Latitude:.0f}°, bujur {kuat.Longitude:.0f}°.",
         f"•  Medan terlemah: {lemah.Total_uT:.1f} µT, di sekitar lintang {lemah.Latitude:.0f}°, bujur {lemah.Longitude:.0f}°.",
         f"•  Model A (dipol sederhana) rata-rata meleset {ga:.1f}% dari data acuan.",
         f"•  Model B (dipol miring) rata-rata meleset {gb:.1f}%.", "",
         "Kesimpulan: " + ("model B (dipol miring)" if gb < ga else "model A (dipol sederhana)") + " paling dekat dengan data acuan."]
    if src.startswith("Model B"):
        L += ["", "Catatan: paket IGRF belum terpasang, sehingga data acuan sementara berasal dari Model B dan perbandingan model B belum bermakna.",
              "Pasang dengan: python -m pip install pyIGRF14"]
    return "\n".join(L)


def train_ml(d, seed=42):
    from sklearn.dummy import DummyClassifier
    from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
    from sklearn.tree import DecisionTreeClassifier, export_text
    rng = np.random.RandomState(seed)
    test_idx = []
    for k in KELAS:
        idx = d.index[d.Kelas == k].values.copy()
        if len(idx) >= 2:
            rng.shuffle(idx)
            test_idx += list(idx[:max(1, int(round(len(idx) * 0.2)))])
    te = d.loc[test_idx]
    tr = d.drop(index=test_idx)
    if tr.Kelas.nunique() < 2:
        raise ValueError("Data latih hanya punya satu kelas. Ubah batas kelas atau gunakan data yang lebih beragam.")
    m = DecisionTreeClassifier(max_depth=4, random_state=seed).fit(tr[FITUR], tr.Kelas)
    base = DummyClassifier(strategy="most_frequent").fit(tr[FITUR], tr.Kelas)
    res = {"model": m, "test": te.copy(), "train_n": len(tr), "imp": dict(zip(FITUR, m.feature_importances_)), "labels": [k for k in KELAS if k in set(d.Kelas)]}
    L = ["DECISION TREE (supervised learning)", f"Fitur: {', '.join(FITUR)}", f"Data: {len(d)} (latih {len(tr)}, uji {len(te)})"]
    if len(te):
        pred = m.predict(te[FITUR]); res["test"]["Prediksi"] = pred
        res["cm"] = confusion_matrix(te.Kelas, pred, labels=res["labels"])
        L += [f"Akurasi data uji : {accuracy_score(te.Kelas, pred):.3f}", f"F1-score macro   : {f1_score(te.Kelas, pred, average='macro', zero_division=0):.3f}",
              f"Akurasi baseline : {accuracy_score(te.Kelas, base.predict(te[FITUR])):.3f} (selalu menebak kelas terbanyak)", "",
              classification_report(te.Kelas, pred, zero_division=0)]
    else:
        L.append("Data uji belum cukup untuk metrik evaluasi.")
    L += ["CATATAN: label kelas dihitung dari medan total yang merupakan fungsi lintang, bujur, dan ketinggian,",
          "sehingga pohon belajar mengaproksimasi batas fisis tersebut, bukan menemukan pola baru.", "",
          "Struktur Decision Tree:", export_text(m, feature_names=FITUR, max_depth=3)]
    res["text"] = "\n".join(L)
    return res


def predict_point(lat, lon, alt, p, res=None):
    """Mengembalikan (kesimpulan singkat, rincian) untuk satu lokasi."""
    a, b = model_a(lat, alt), model_b(lat, lon, alt)
    ref, src = reference(lat, lon, alt, p["year"])
    kls = lambda v: KELAS[0] if v < p["t1"] else (KELAS[1] if v < p["t2"] else KELAS[2])
    f_ref, i_ref = float(ref["F"]), float(ref["I"])
    pa, pb = (float(a["F"]) - f_ref) / f_ref * 100, (float(b["F"]) - f_ref) / f_ref * 100
    arah = "ke bawah (menembus tanah dari atas)" if i_ref > 0 else "ke atas (keluar dari tanah)"
    kes = (f"Medan magnet di lokasi ini sekitar {f_ref:.1f} µT (kelas {kls(f_ref)}). Garis medan miring {abs(i_ref):.1f}° dan mengarah {arah}. "
           f"Model A meleset {pa:+.0f}% dan model B {pb:+.0f}% dari data acuan.")
    L = [f"Lokasi: lintang {lat:g}°, bujur {lon:g}°, ketinggian {alt:g} km", "",
         f"Model A (dipol sederhana)  : F {float(a['F']):.2f} µT | H {float(a['H']):.2f} | Z {float(a['Z']):.2f} | I {float(a['I']):.1f}°",
         f"Model B (dipol miring)     : F {float(b['F']):.2f} µT | H {float(b['H']):.2f} | Z {float(b['Z']):.2f} | I {float(b['I']):.1f}° | D {float(b['D']):.2f}°",
         f"Data acuan                 : F {f_ref:.2f} µT | I {i_ref:.1f}°   [{src}]", "",
         "Keterangan: F = medan total, H = horizontal, Z = vertikal (positif ke bawah), I = inklinasi, D = deklinasi."]
    if res is not None:
        L.append(f"Kelas prediksi Decision Tree: {res['model'].predict(pd.DataFrame([[lat, lon, alt]], columns=FITUR))[0]}")
    return kes, "\n".join(L)


def draw_chart(fig, d, jenis, p):
    fig.clear(); ax = fig.add_subplot(111)
    if jenis == GRAFIK[0]:
        sc = ax.scatter(d.Longitude, d.Latitude, c=d.Total_uT, s=30 if len(d) < 1500 else 9, cmap="viridis")
        fig.colorbar(sc, ax=ax, label="Medan total (µT)"); ax.set_xlabel("Bujur (°)"); ax.set_ylabel("Lintang (°)")
    elif jenis == GRAFIK[1]:
        ax.scatter(d.Latitude, d.Total_uT, s=8, alpha=.45, color="#2F5D62", label="Data acuan")
        L = np.linspace(-90, 90, 181); ax.plot(L, model_a(L, d.Altitude_km.mean())["F"], color="#B8420F", lw=2, label="Model A (dipol sederhana)")
        ax.set_xlabel("Lintang (°)"); ax.set_ylabel("Medan total (µT)"); ax.legend()
    elif jenis == GRAFIK[2]:
        ax.hist(d.Total_uT, bins=30, color="#2F5D62")
        for t in (p["t1"], p["t2"]): ax.axvline(t, color="#B8420F", ls="--")
        ax.set_xlabel("Medan total (µT)"); ax.set_ylabel("Jumlah titik")
    elif jenis == GRAFIK[3]:
        ax.scatter(d.Latitude, d.Galat_A_pct, s=8, alpha=.5, color="#B8420F", label="Model A")
        ax.scatter(d.Latitude, d.Galat_B_pct, s=8, alpha=.5, color="#2F5D62", label="Model B")
        ax.axhline(0, color="#1A1915", lw=1); ax.set_xlabel("Lintang (°)"); ax.set_ylabel("Galat terhadap data (%)"); ax.legend()
    else:
        c = d.Kelas.value_counts().reindex(KELAS).fillna(0)
        ax.bar(KELAS, c.values, color=[WARNA[k] for k in KELAS]); ax.set_ylabel("Jumlah titik")
    ax.set_title(jenis); fig.tight_layout()


def draw_ml(fig, res):
    fig.clear(); a1, a2 = fig.add_subplot(121), fig.add_subplot(122)
    if "cm" in res:
        cm, lab = res["cm"], res["labels"]
        a1.imshow(cm, cmap="Oranges"); a1.set_xticks(range(len(lab)), lab); a1.set_yticks(range(len(lab)), lab)
        for i in range(len(lab)):
            for j in range(len(lab)):
                a1.text(j, i, int(cm[i, j]), ha="center", va="center", color="white" if cm[i, j] > cm.max() / 2 else "black")
        a1.set_xlabel("Prediksi"); a1.set_ylabel("Aktual")
    a1.set_title("Confusion Matrix (data uji)")
    a2.barh(list(res["imp"]), list(res["imp"].values()), color="#2F5D62"); a2.set_title("Feature Importance")
    fig.tight_layout()
