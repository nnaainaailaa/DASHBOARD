from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from utilitas import baca_data, ruang, angka, rupiah_juta

ROOT = Path(__file__).resolve().parent.parent
HASIL_PATH = ROOT / "hasil_pemodelan.joblib"


def tampilkan():
    """Menampilkan hasil pelatihan dan evaluasi model pada halaman Streamlit."""
    train = baca_data("Training")
    test = baca_data("Testing")
    a, b, c = st.columns(3)
    a.metric("Data pelatihan", angka(len(train)))
    b.metric("Data pengujian", angka(len(test)))
    c.metric("Prediktor", "8")

    if not HASIL_PATH.exists():
        ruang("Perbandingan model regresi",
              "Model belum dilatih. Jalankan `python latih_model.py` dari folder utama dashboard, lalu muat ulang halaman ini.")
        return

    hasil = joblib.load(HASIL_PATH)
    st.subheader("Ringkasan model terbaik")
    st.success(f"Model terbaik berdasarkan MAE cross-validation: **{hasil['model_terbaik']}**")
    cv = hasil["cv"].copy()
    evaluasi = hasil["evaluasi_testing"]
    m1, m2, m3 = st.columns(3)
    m1.metric("MAE Testing", rupiah_juta(evaluasi["MAE"], 2))
    m2.metric("RMSE Testing", rupiah_juta(evaluasi["RMSE"], 2))
    m3.metric("R² Testing", f"{evaluasi['R2']:.3f}")
    st.caption("MAE dan RMSE ditampilkan dalam juta rupiah. Target model tetap disimpan dalam rupiah.")

    st.subheader("Perbandingan tiga model")
    tampilan_cv = cv.rename(columns={
        "Model": "Model", "CV MAE": "MAE CV (Rp)",
        "CV RMSE": "RMSE CV (Rp)", "CV R²": "R² CV",
        "Simpangan Baku MAE": "Simpangan baku MAE"
    })
    st.dataframe(tampilan_cv.style.format({
        "MAE CV (Rp)": "Rp {:,.0f}", "RMSE CV (Rp)": "Rp {:,.0f}",
        "R² CV": "{:.3f}", "Simpangan baku MAE": "{:,.0f}"
    }), hide_index=True, width="stretch")
    fig_cv = px.bar(cv, x="Model", y="CV MAE", color="Model",
                    title="MAE rata-rata cross-validation (lebih rendah lebih baik)",
                    labels={"CV MAE": "MAE (rupiah)"},
                    color_discrete_sequence=["#657754", "#B64B39", "#C58D54"])
    st.plotly_chart(fig_cv, width="stretch")

    pred = hasil["prediksi_testing"].copy()
    opsi = ["Seluruh data testing", "Tanpa baris yang overlap dengan training"]
    pilihan = st.radio("Dasar tampilan diagnostik", opsi, horizontal=True, key="pemodelan_filter_overlap")
    if pilihan == opsi[1]:
        pred = pred.loc[~pred["Overlap Training"]].copy()
    st.caption(f"Jumlah observasi pada grafik: {angka(len(pred))}")

    kiri, kanan = st.columns(2)
    with kiri:
        fig = px.scatter(pred, x="Harga Aktual", y="Harga Prediksi",
                         title="Harga aktual vs harga prediksi",
                         labels={"Harga Aktual": "Harga aktual (Rp)",
                                 "Harga Prediksi": "Harga prediksi (Rp)"},
                         opacity=0.65, color_discrete_sequence=["#657754"])
        batas = [min(pred["Harga Aktual"].min(), pred["Harga Prediksi"].min()),
                 max(pred["Harga Aktual"].max(), pred["Harga Prediksi"].max())]
        fig.add_trace(go.Scatter(x=batas, y=batas, mode="lines", name="Prediksi ideal",
                                 line={"color": "#B64B39", "dash": "dash"}))
        st.plotly_chart(fig, width="stretch")
    with kanan:
        fig_res = px.scatter(pred, x="Harga Prediksi", y="Residual",
                             title="Plot residual",
                             labels={"Harga Prediksi": "Harga prediksi (Rp)",
                                     "Residual": "Residual (Rp)"},
                             opacity=0.65, color_discrete_sequence=["#C58D54"])
        fig_res.add_hline(y=0, line_dash="dash", line_color="#B64B39")
        st.plotly_chart(fig_res, width="stretch")

    st.subheader("Distribusi kesalahan prediksi")
    fig_err = px.histogram(pred, x="Residual", nbins=30,
                           labels={"Residual": "Residual (Rp)"},
                           color_discrete_sequence=["#657754"])
    st.plotly_chart(fig_err, width="stretch")

    st.subheader("Kontribusi prediktor")
    imp = hasil["feature_importance"].sort_values("Penurunan Skor")
    fig_imp = px.bar(imp, x="Penurunan Skor", y="Fitur", orientation="h",
                     error_x="Simpangan Baku",
                     labels={"Penurunan Skor": "Penurunan skor negatif-MAE"},
                     color_discrete_sequence=["#657754"])
    st.plotly_chart(fig_imp, width="stretch")
    st.caption("Feature importance dihitung dengan permutation importance pada data testing; semakin besar penurunan skor saat fitur diacak, semakin penting fitur tersebut bagi prediksi model.")

    diag = hasil["diagnostik"]
    with st.expander("Catatan kualitas split dan potensi data leakage"):
        st.write(f"Duplikat persis yang dihapus dari data latih sebelum pemodelan: **{diag['duplikat_training_dihapus']}**.")
        st.write(f"Baris testing yang identik dengan data training: **{diag['testing_overlap_training']} dari {diag['jumlah_testing']}**.")
        st.write("Karena sebagian observasi testing juga muncul pada training, metrik seluruh testing berpotensi terlalu optimistis. Gunakan pilihan 'Tanpa baris yang overlap' sebagai pemeriksaan tambahan. Untuk penelitian final, idealnya deduplikasi dilakukan sebelum pembagian train-test dan pembagian diulang secara terencana.")
        if hasil["evaluasi_testing_tanpa_overlap"]:
            bersih = hasil["evaluasi_testing_tanpa_overlap"]
            st.write(f"Evaluasi testing tanpa overlap — MAE: {rupiah_juta(bersih['MAE'], 2)}, RMSE: {rupiah_juta(bersih['RMSE'], 2)}, R²: {bersih['R2']:.3f}.")
