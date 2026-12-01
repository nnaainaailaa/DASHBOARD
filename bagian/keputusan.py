# Anggota 5: Estimasi dan Rekomendasi
#
# KOORDINASI DENGAN ANGGOTA 4 (pemodelan):
# - latih_model.py (Anggota 4) menghasilkan dua file di folder utama dashboard:
#     model_terbaik.joblib     -> pipeline terlatih (preprocessing + model). Dipakai form estimasi di sini.
#     hasil_pemodelan.joblib   -> metrik evaluasi dan feature importance. Dipakai untuk ringkasan di tab Temuan Utama.
# - Input pipeline: 8 kolom FITUR di bawah (sama dengan latih_model.py). Output .predict() dalam rupiah.
# - Kedua file harus dibuat dengan versi scikit-learn yang sama dengan versi yang terpasang di komputer yang menjalankan dashboard.
# - Jika model_terbaik.joblib tidak ada, halaman ini mencari estimator di hasil_pemodelan.joblib, lalu model_harga.joblib,
#   lalu memakai model sementara untuk uji tampilan.
from pathlib import Path
import numpy as np
import pandas as pd
import streamlit as st
from utilitas import angka, rupiah_juta, baca_data

ROOT = Path(__file__).resolve().parent.parent
HASIL_PATH = ROOT / "hasil_pemodelan.joblib"
MODEL_TERBAIK_PATH = ROOT / "model_terbaik.joblib"   # pipeline terlatih dari latih_model.py (Anggota 4)
MODEL_PATH = ROOT / "model_harga.joblib"             # alternatif nama lain
TAMPILKAN_CATATAN_MODEL = True  # ubah ke False untuk menyembunyikan catatan model sementara
FITUR = ["brand", "year", "mileage_km", "transmisi", "tipe_bahan_bakar",
         "engine_cc_clean", "kapasitas_kursi", "velg_depan_inci"]
BAHAN_BAKAR = {"Petrol": "Bensin", "Diesel": "Diesel", "Hybrid": "Hibrida", "Electric": "Listrik"}
TRANSMISI = {"Automatic": "Otomatis", "Manual": "Manual"}


KUNCI_MODEL = ["estimator", "pipeline", "model_final", "model_pipeline", "pipeline_terbaik",
               "estimator_terbaik", "model"]
NAMA_FITUR = {"brand": "Merek", "year": "Tahun produksi", "mileage_km": "Jarak tempuh", "transmisi": "Transmisi",
              "tipe_bahan_bakar": "Bahan bakar", "engine_cc_clean": "Kapasitas mesin",
              "kapasitas_kursi": "Kapasitas kursi", "velg_depan_inci": "Ukuran velg"}


def _cari_estimator(v, nama):
    if hasattr(v, "predict"):
        return v
    if isinstance(v, dict):
        if nama in v and hasattr(v[nama], "predict"):
            return v[nama]
        kandidat = [x for x in v.values() if hasattr(x, "predict")]
        if len(kandidat) == 1:
            return kandidat[0]
    return None


def _ambil_model(hasil):
    if hasattr(hasil, "predict"):
        return hasil
    if not isinstance(hasil, dict):
        return None
    nama = hasil.get("model_terbaik")
    for k in KUNCI_MODEL + [k for k in hasil if k not in KUNCI_MODEL]:
        m = _cari_estimator(hasil.get(k), nama)
        if m is not None:
            return m
    return None


@st.cache_resource
def muat_model(versi=0):
    """Mengembalikan (model, sumber, hasil). sumber: 'hasil' | 'model_terlatih' | 'sementara'.
    Urutan: model_terbaik.joblib (Anggota 4), estimator di hasil_pemodelan.joblib, model_harga.joblib, lalu model sementara."""
    import joblib
    hasil = joblib.load(HASIL_PATH) if HASIL_PATH.exists() else None
    for path in (MODEL_TERBAIK_PATH, MODEL_PATH):
        if path.exists():
            return joblib.load(path), "model_terlatih", hasil
    m = _ambil_model(hasil) if hasil is not None else None
    if m is not None:
        return m, "hasil", hasil
    from sklearn.compose import ColumnTransformer
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import OneHotEncoder
    latih = baca_data("Training")
    pipe = Pipeline([
        ("prep", ColumnTransformer([("kat", OneHotEncoder(handle_unknown="ignore"),
                                     ["brand", "transmisi", "tipe_bahan_bakar"])], remainder="passthrough")),
        ("model", RandomForestRegressor(n_estimators=200, random_state=42, n_jobs=-1)),
    ])
    pipe.fit(latih[FITUR], latih["price"])
    return pipe, "sementara", hasil


def info_model():
    versi = max([p.stat().st_mtime_ns for p in (HASIL_PATH, MODEL_TERBAIK_PATH, MODEL_PATH) if p.exists()], default=0)
    return muat_model(versi)


def tabel_tampil(d):
    t = d[["brand", "model_clean", "year", "price_juta", "mileage_km", "transmisi", "tipe_bahan_bakar"]].rename(columns={
        "brand": "Merek", "model_clean": "Model", "year": "Tahun", "price_juta": "Harga (juta Rp)",
        "mileage_km": "Jarak tempuh (km)", "transmisi": "Transmisi", "tipe_bahan_bakar": "Bahan bakar"}).copy()
    t["Transmisi"] = t["Transmisi"].replace(TRANSMISI)
    t["Bahan bakar"] = t["Bahan bakar"].replace(BAHAN_BAKAR)
    return t


def cari_pembanding(df, ref, harga_juta, n=10, abaikan=None):
    """Kendaraan paling mirip: jarak terstandar pada tahun, jarak tempuh, kapasitas mesin, dan harga (log),
    ditambah penalti bila transmisi, bahan bakar, atau merek berbeda."""
    d = df if abaikan is None else df.drop(index=abaikan, errors="ignore")
    cc = d.engine_cc_clean.fillna(0)
    jarak = (
        ((d.year - ref["year"]) / d.year.std()) ** 2
        + ((d.mileage_km - ref["mileage_km"]) / d.mileage_km.std()) ** 2
        + ((cc - ref["engine_cc_clean"]) / cc.std()) ** 2
        + ((np.log(d.price_juta) - np.log(harga_juta)) / np.log(d.price_juta).std()) ** 2
    ) ** 0.5
    jarak = jarak + (d.transmisi != ref["transmisi"]) + (d.tipe_bahan_bakar != ref["tipe_bahan_bakar"]) + 0.5 * (d.brand != ref["brand"])
    return d.loc[jarak.sort_values().index[:n]]


def tampil_pembanding(p, harga_juta, label):
    st.dataframe(tabel_tampil(p), hide_index=True, width="stretch")
    a, b, c = st.columns(3)
    a.metric(label, rupiah_juta(harga_juta * 1e6, 1))
    b.metric("Median harga pembanding", rupiah_juta(p.price.median(), 1))
    c.metric("Rentang harga pembanding", f"{angka(p.price_juta.min())} - {angka(p.price_juta.max())} juta")


def estimasi_harga(df):
    st.subheader("Estimasi harga berdasarkan spesifikasi")
    model, sumber, hasil_model = info_model()
    if sumber == "sementara" and TAMPILKAN_CATATAN_MODEL:
        if hasil_model is not None:
            st.caption("Catatan: model_terbaik.joblib tidak ditemukan di folder utama, sehingga estimasi memakai model sementara. "
                       "Jalankan latih_model.py atau minta file itu dari Anggota 4.")
        else:
            st.caption("Catatan: estimasi memakai model sementara. Model final akan dipasang setelah pelatihan selesai.")
    merek_list = sorted(df.brand.unique())
    kursi_list = sorted(df.kapasitas_kursi.unique())
    velg_list = sorted(df.velg_depan_inci.unique())
    with st.form("form_estimasi"):
        a, b = st.columns(2)
        merek = a.selectbox("Merek", merek_list, index=merek_list.index("Toyota"), key="est_merek")
        tahun = b.number_input("Tahun produksi", int(df.year.min()), int(df.year.max()), 2018, key="est_tahun")
        km = a.number_input("Jarak tempuh (km)", 0, 500000, 60000, step=5000, key="est_km")
        transmisi = b.selectbox("Transmisi", list(TRANSMISI), format_func=TRANSMISI.get, key="est_transmisi")
        bbm = a.selectbox("Bahan bakar", list(BAHAN_BAKAR), format_func=BAHAN_BAKAR.get, key="est_bbm")
        cc = b.number_input("Kapasitas mesin (cc; diabaikan untuk mobil listrik)", 0, 6000, 1200, step=100, key="est_cc")
        kursi = a.selectbox("Kapasitas kursi", kursi_list, index=kursi_list.index(5), key="est_kursi")
        velg = b.selectbox("Ukuran velg depan (inci)", velg_list, index=velg_list.index(15), key="est_velg")
        kirim = st.form_submit_button("Estimasi harga")
    if kirim:
        cc = 0 if bbm == "Electric" else cc
        x = pd.DataFrame([[merek, tahun, km, transmisi, bbm, cc, kursi, velg]], columns=FITUR)
        try:
            kolom_model = list(getattr(model, "feature_names_in_", FITUR))
            harga = float(model.predict(x[kolom_model])[0])
            if harga < 1e6:
                st.warning("Keluaran model tampak bukan rupiah (terlalu kecil). Pastikan pipeline mengembalikan harga dalam rupiah.")
        except Exception as e:
            st.error(f"Model tidak bisa dipakai dengan input form ini. Cocokkan kolom FITUR dengan Anggota 4. Detail: {e}")
            st.session_state.pop("hasil_estimasi", None)
            return
        st.session_state["hasil_estimasi"] = {"harga": harga, "x": x.iloc[0].to_dict()}
    hasil = st.session_state.get("hasil_estimasi")
    if not hasil:
        st.info("Isi spesifikasi mobil lalu klik Estimasi harga.")
        return
    st.metric("Estimasi harga penawaran", rupiah_juta(hasil["harga"], 1))
    st.caption("Perkiraan harga penawaran di Carmudi, bukan harga transaksi. Kondisi fisik dan riwayat servis tidak ikut dihitung.")
    st.subheader("Kendaraan pembanding")
    st.write("Listing di data yang paling mirip dengan spesifikasi dan estimasi harga di atas.")
    p = cari_pembanding(df, hasil["x"], hasil["harga"] / 1e6)
    tampil_pembanding(p, hasil["harga"] / 1e6, "Estimasi model")


def cari_anggaran(df):
    st.subheader("Cari mobil sesuai anggaran")
    lo, hi = int(df.price_juta.min()), int(df.price_juta.max())
    anggaran = st.slider("Rentang anggaran (juta Rp)", lo, min(hi, 2000), (100, 200), step=5, key="cari_anggaran")
    a, b, c = st.columns(3)
    merek = a.multiselect("Merek (kosongkan untuk semua)", sorted(df.brand.unique()), key="cari_merek")
    transmisi = b.multiselect("Transmisi", list(TRANSMISI), format_func=TRANSMISI.get, key="cari_transmisi")
    bbm = c.multiselect("Bahan bakar", list(BAHAN_BAKAR), format_func=BAHAN_BAKAR.get, key="cari_bbm")
    d, e = st.columns(2)
    tahun_min = d.slider("Tahun produksi minimal", int(df.year.min()), int(df.year.max()), int(df.year.min()), key="cari_tahun")
    km_maks = e.slider("Jarak tempuh maksimal (km)", 0, int(df.mileage_km.max()), int(df.mileage_km.max()), step=5000, key="cari_km")
    urut = st.radio("Urutkan", ["Harga termurah", "Tahun terbaru", "Jarak tempuh terendah"], horizontal=True, key="cari_urut")
    f = df[df.price_juta.between(*anggaran) & (df.year >= tahun_min) & (df.mileage_km <= km_maks)]
    if merek: f = f[f.brand.isin(merek)]
    if transmisi: f = f[f.transmisi.isin(transmisi)]
    if bbm: f = f[f.tipe_bahan_bakar.isin(bbm)]
    st.metric("Kendaraan yang sesuai", angka(len(f)))
    if f.empty:
        st.info("Tidak ada kendaraan yang cocok. Longgarkan filter atau naikkan anggaran.")
        return
    f = {"Harga termurah": f.sort_values("price_juta"), "Tahun terbaru": f.sort_values("year", ascending=False),
         "Jarak tempuh terendah": f.sort_values("mileage_km")}[urut]
    st.dataframe(tabel_tampil(f), hide_index=True, width="stretch")


def pembanding(df):
    st.subheader("Cari kendaraan pembanding")
    st.write("Pilih satu listing sebagai acuan, lalu lihat kendaraan lain yang paling mirip.")
    a, b = st.columns(2)
    merek = a.selectbox("Merek", sorted(df.brand.unique()), key="pb_merek")
    dm = df[df.brand == merek]
    model_ = b.selectbox("Model", sorted(dm.model_clean.unique()), key="pb_model")
    dl = dm[dm.model_clean == model_].sort_values(["year", "mileage_km"], ascending=False)
    label = {i: f"{r.year} • {angka(r.mileage_km)} km • {angka(r.price_juta)} juta" for i, r in dl.iterrows()}
    idx = st.selectbox("Listing acuan", list(label), format_func=label.get, key="pb_listing")
    ref = df.loc[idx]
    ref_x = {"brand": ref.brand, "year": ref.year, "mileage_km": ref.mileage_km, "transmisi": ref.transmisi,
             "tipe_bahan_bakar": ref.tipe_bahan_bakar, "engine_cc_clean": 0 if pd.isna(ref.engine_cc_clean) else ref.engine_cc_clean}
    p = cari_pembanding(df, ref_x, ref.price_juta, abaikan=idx)
    tampil_pembanding(p, ref.price_juta, "Harga listing acuan")


def temuan(df):
    st.subheader("Temuan utama")
    oto = df[df.transmisi == "Automatic"].price.median()
    man = df[df.transmisi == "Manual"].price.median()
    per_merek = df.groupby("brand").price.agg(["median", "size"]).query("size >= 10").sort_values("median")
    murah, mahal = per_merek.index[:3], per_merek.index[-3:][::-1]
    r_th = df[["year", "price"]].corr(method="spearman").iloc[0, 1]
    r_km = df[["mileage_km", "price"]].corr(method="spearman").iloc[0, 1]
    seg = df.segmen_harga.value_counts()
    st.markdown(
        f"- Median harga **{rupiah_juta(df.price.median(), 1)}**, rata-rata **{rupiah_juta(df.price.mean(), 1)}**. "
        "Rata-rata jauh di atas median karena sebagian kecil mobil mewah sangat mahal.\n"
        f"- Segmen terbanyak: **{seg.index[0]}** ({angka(seg.iloc[0] / len(df) * 100, 1)}% listing).\n"
        f"- Median harga mobil otomatis **{rupiah_juta(oto, 1)}**, manual **{rupiah_juta(man, 1)}**.\n"
        f"- Merek (minimal 10 listing) dengan median termurah: **{', '.join(murah)}**; termahal: **{', '.join(mahal)}**.\n"
        f"- Korelasi Spearman harga dengan jarak tempuh **{angka(r_km, 2)}** dan dengan tahun produksi **{angka(r_th, 2)}**. "
        "Hubungan ini hanya pola dalam data, bukan bukti sebab-akibat."
    )
    st.subheader("Kesimpulan")
    st.write("Dashboard ini memberi estimasi harga penawaran mobil bekas dan daftar kendaraan pembanding dari data Carmudi. "
             "Hasilnya dipakai sebagai acuan awal sebelum membeli atau memasang harga, bukan sebagai harga pasti.")
    _, _, hasil_model = info_model()
    if isinstance(hasil_model, dict) and "evaluasi_testing" in hasil_model:
        ev = hasil_model["evaluasi_testing"]
        st.markdown(f"Model terbaik adalah **{hasil_model.get('model_terbaik', '-')}** dengan MAE testing "
                    f"**{rupiah_juta(ev['MAE'], 1)}**, RMSE **{rupiah_juta(ev['RMSE'], 1)}**, dan R² **{ev['R2']:.3f}**. "
                    f"Rata-rata selisih estimasi dengan harga penawaran sebenarnya sekitar {rupiah_juta(ev['MAE'], 1)}, "
                    f"atau sekitar {angka(ev['MAE'] / df.price.median() * 100, 0)}% dari median harga. "
                    f"Model menjelaskan sekitar {angka(ev['R2'] * 100, 0)}% variasi harga, jadi estimasinya cukup berguna sebagai gambaran "
                    "tetapi kurang akurat untuk mobil yang sangat mahal atau spesifikasinya jarang.")
        bersih = hasil_model.get("evaluasi_testing_tanpa_overlap")
        if bersih:
            st.markdown(f"Pada data testing tanpa baris yang overlap dengan training: MAE **{rupiah_juta(bersih['MAE'], 1)}**, "
                        f"RMSE **{rupiah_juta(bersih['RMSE'], 1)}**, R² **{bersih['R2']:.3f}**. "
                        "Angka ini lebih konservatif dan sebaiknya dipakai sebagai gambaran performa yang realistis.")
        fi = hasil_model.get("feature_importance")
        if fi is not None and len(fi):
            top = fi.sort_values("Penurunan Skor", ascending=False)["Fitur"].head(3).tolist()
            st.markdown("Prediktor paling berpengaruh menurut permutation importance: **"
                        + ", ".join(NAMA_FITUR.get(t, t) for t in top) + "**.")
    else:
        st.caption("Hasil evaluasi model akan muncul di sini setelah hasil_pemodelan.joblib tersedia.")
    st.subheader("Rekomendasi")
    a, b = st.columns(2)
    with a:
        st.markdown("**Untuk pembeli**\n"
                    "- Tentukan rentang anggaran dulu, lalu bandingkan beberapa listing yang mirip.\n"
                    "- Jika harga listing jauh di atas estimasi dan median pembanding, periksa alasannya atau negosiasi.\n"
                    "- Jika harga jauh di bawah estimasi, cek kondisi dan kelengkapan surat sebelum tertarik.")
    with b:
        st.markdown("**Untuk penjual**\n"
                    "- Pasang harga dengan acuan median kendaraan pembanding, bukan satu listing saja.\n"
                    "- Mobil dengan jarak tempuh rendah dan tahun lebih baru punya ruang harga lebih tinggi.\n"
                    "- Lengkapi spesifikasi di iklan agar mudah dibandingkan pembeli.")
    st.subheader("Keterbatasan data dan model")
    st.markdown("- Harga adalah **harga penawaran**, bukan harga transaksi.\n"
                f"- Data hanya dari Carmudi dengan {angka(len(df))} listing, belum tentu mewakili seluruh pasar.\n"
                "- Kondisi fisik, riwayat servis, warna, dan lokasi penjual tidak ada di data.\n"
                "- Merek atau model dengan sedikit listing (banyak merek hanya punya kurang dari 5 listing) membuat estimasi kurang andal.\n"
                "- Mobil listrik hanya sedikit sehingga estimasinya paling tidak pasti.")


def tampilkan(df):
    st.header("Estimasi Harga dan Rekomendasi")
    a, b, c, d = st.tabs(["Estimasi Harga", "Cari Mobil Sesuai Anggaran", "Kendaraan Pembanding", "Temuan Utama"])
    with a: estimasi_harga(df)
    with b: cari_anggaran(df)
    with c: pembanding(df)
    with d: temuan(df)
