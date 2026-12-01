import streamlit as st
import pandas as pd
import plotly.express as px
from utilitas import WARNA, angka, rupiah_juta


# Anggota 3 - Analisis Multivariat
def gabungan(df):
    st.subheader("Analisis Beberapa Karakteristik Kendaraan")
    st.write(
        "Mengeksplorasi hubungan simultan antara jarak tempuh, kapasitas mesin, "
        "tahun produksi, transmisi, bahan bakar, dan harga penawaran (juta rupiah)."
    )

    with st.expander("Filter Interaktif Analisis Multivariat", expanded=True):
        col1, col2, col3 = st.columns(3)

        semua_merek = sorted(df["brand"].dropna().unique())
        merek_populer = df["brand"].value_counts().head(8).index.tolist()
        with col1:
            pilih_merek = st.multiselect(
                "Pilih Merek Kendaraan:",
                options=semua_merek,
                default=merek_populer,
                key="mv_filter_merek"
            )

        with col2:
            pilih_transmisi = st.multiselect(
                "Pilih Transmisi:",
                options=sorted(df["transmisi"].dropna().unique()),
                default=sorted(df["transmisi"].dropna().unique()),
                format_func=lambda x: "Otomatis" if x == "Automatic" else "Manual",
                key="mv_filter_transmisi"
            )

        with col3:
            pilih_bbm = st.multiselect(
                "Pilih Bahan Bakar:",
                options=sorted(df["tipe_bahan_bakar"].dropna().unique()),
                default=sorted(df["tipe_bahan_bakar"].dropna().unique()),
                format_func=lambda x: {
                    "Petrol": "Bensin",
                    "Diesel": "Diesel",
                    "Hybrid": "Hibrida",
                    "Electric": "Listrik"
                }.get(x, x),
                key="mv_filter_bbm"
            )

        tahun_min, tahun_max = int(df["year"].min()), int(df["year"].max())
        rentang_tahun = st.slider(
            "Rentang Tahun Produksi:",
            min_value=tahun_min,
            max_value=tahun_max,
            value=(max(tahun_min, 2010), tahun_max),
            key="mv_filter_tahun"
        )

    df_filter = df[
        (df["brand"].isin(pilih_merek)) &
        (df["transmisi"].isin(pilih_transmisi)) &
        (df["tipe_bahan_bakar"].isin(pilih_bbm)) &
        (df["year"].between(rentang_tahun[0], rentang_tahun[1]))
    ].copy()

    if df_filter.empty:
        st.warning("Tidak ada kendaraan yang sesuai dengan kombinasi filter yang dipilih. Silakan ubah pilihan filter.")
        return

    df_filter["Transmisi_ID"] = df_filter["transmisi"].replace({"Automatic": "Otomatis", "Manual": "Manual"})
    df_filter["BBM_ID"] = df_filter["tipe_bahan_bakar"].replace({
        "Petrol": "Bensin",
        "Diesel": "Diesel",
        "Hybrid": "Hibrida",
        "Electric": "Listrik"
    })

    k1, k2, k3 = st.columns(3)
    k1.metric("Unit Terfilter", f"{angka(len(df_filter))} unit")
    k2.metric("Median Harga", rupiah_juta(df_filter["price"].median()))
    k3.metric("Rata-rata Jarak Tempuh", f"{angka(df_filter['mileage_km'].mean())} km")

    # 1. Diagram Gelembung (Bubble Chart)
    st.markdown("#### 1. Diagram Gelembung: Jarak Tempuh, Harga, Kapasitas Mesin & Merek")
    df_bubble = df_filter.dropna(subset=["engine_cc_clean"]).copy()

    if not df_bubble.empty:
        fig_bubble = px.scatter(
            df_bubble,
            x="mileage_km",
            y="price_juta",
            size="engine_cc_clean",
            color="brand",
            hover_name="model_clean",
            hover_data={
                "year": True,
                "Transmisi_ID": True,
                "BBM_ID": True,
                "engine_cc_clean": True,
                "price_juta": ":.1f",
                "mileage_km": ":,.0f",
                "brand": False
            },
            labels={
                "mileage_km": "Jarak Tempuh (km)",
                "price_juta": "Harga (Juta Rp)",
                "engine_cc_clean": "Kapasitas Mesin (cc)",
                "brand": "Merek",
                "year": "Tahun",
                "Transmisi_ID": "Transmisi",
                "BBM_ID": "Bahan Bakar"
            },
            size_max=32,
            opacity=0.75,
            color_discrete_sequence=WARNA
        )
        fig_bubble.update_layout(height=480, legend_title_text="Merek")
        st.plotly_chart(fig_bubble, use_container_width=True)
        st.caption("Catatan: Ukuran gelembung menunjukkan kapasitas mesin (cc). Unit listrik murni tidak tampil karena tidak memiliki kapasitas mesin.")
        st.info(
            "**Interpretasi Diagram Gelembung:** Sebagian besar unit mengelompok pada jarak tempuh di bawah 100.000 km dengan harga di bawah Rp 400 juta. "
            "Gelembung berukuran besar (kapasitas mesin > 2.000 cc, terutama pada merek premium seperti Mercedes-Benz dan BMW) menempati rentang harga tinggi, "
            "sedangkan peningkatan jarak tempuh cenderung disertai penurunan posisi harga penawaran."
        )
    else:
        st.info("Filter saat ini hanya memuat kendaraan listrik sehingga tidak memiliki kapasitas mesin (cc) untuk ukuran gelembung.")

    # 2. Perbandingan Pola Harga Berdasarkan Karakteristik Kendaraan
    st.markdown("#### 2. Perbandingan Pola Harga Berdasarkan Bahan Bakar, Transmisi & Merek")
    c_kiri, c_kanan = st.columns(2)

    with c_kiri:
        fig_box = px.box(
            df_filter,
            x="BBM_ID",
            y="price_juta",
            color="Transmisi_ID",
            labels={
                "BBM_ID": "Jenis Bahan Bakar",
                "price_juta": "Harga (Juta Rp)",
                "Transmisi_ID": "Transmisi"
            },
            title="Distribusi Harga per Bahan Bakar & Transmisi",
            color_discrete_sequence=WARNA
        )
        fig_box.update_layout(height=420, legend_title_text="Transmisi")
        st.plotly_chart(fig_box, use_container_width=True)

    with c_kanan:
        top_merek_filter = df_filter["brand"].value_counts().head(6).index
        df_group = (
            df_filter[df_filter["brand"].isin(top_merek_filter)]
            .groupby(["brand", "BBM_ID"], as_index=False)["price_juta"]
            .median()
        )
        fig_bar = px.bar(
            df_group,
            x="brand",
            y="price_juta",
            color="BBM_ID",
            barmode="group",
            labels={
                "brand": "Merek",
                "price_juta": "Median Harga (Juta Rp)",
                "BBM_ID": "Bahan Bakar"
            },
            title="Median Harga Merek Teratas per Bahan Bakar",
            color_discrete_sequence=WARNA
        )
        fig_bar.update_layout(height=420, legend_title_text="Bahan Bakar")
        st.plotly_chart(fig_bar, use_container_width=True)

    st.info(
        "**Interpretasi Pola Harga & Karakteristik:** Kendaraan bertransmisi otomatis memiliki median harga serta sebaran atas yang lebih tinggi dibanding transmisi manual. "
        "Berdasarkan bahan bakar, varian Hibrida (Hybrid) dan Diesel menunjukkan median harga lebih tinggi dibanding Bensin (Petrol), "
        "yang mencerminkan segmen kelas kendaraan lebih tinggi (seperti SUV/MPV bermesin besar maupun model hibrida tahun muda)."
    )


def korelasi(df):
    st.subheader("Peta Korelasi Variabel Numerik")
    st.write("Mengukur kekuatan hubungan linear antarvariabel spesifikasi kendaraan dan harga penawaran (juta rupiah).")

    col_opsi1, col_opsi2 = st.columns([2, 1])
    with col_opsi1:
        sertakan_dimensi = st.checkbox(
            "Sertakan variabel dimensi fisik (panjang, lebar, tinggi, jarak roda)",
            value=True,
            key="corr_sertakan_dimensi"
        )
    with col_opsi2:
        kecualikan_anomali = st.checkbox(
            "Kecualikan dimensi bermasalah (flag_dimensi)",
            value=True,
            key="corr_kecualikan_anomali"
        )

    df_corr = df.copy()
    jumlah_anomali = int(df_corr["flag_dimensi"].sum()) if "flag_dimensi" in df_corr.columns else 0

    if kecualikan_anomali and "flag_dimensi" in df_corr.columns:
        df_corr = df_corr[~df_corr["flag_dimensi"]]

    # Hindari kolom harga turunan (price, log_price)
    kolom_utama = {
        "price_juta": "Harga (Juta Rp)",
        "year": "Tahun Produksi",
        "mileage_km": "Jarak Tempuh (km)",
        "engine_cc_clean": "Kapasitas Mesin (cc)",
        "tangki_clean": "Kapasitas Tangki (L)",
        "kapasitas_kursi": "Kapasitas Kursi",
        "pintu": "Jumlah Pintu",
        "velg_depan_inci": "Ukuran Velg (inci)"
    }

    kolom_dimensi = {
        "panjang_mm": "Panjang (mm)",
        "lebar_mm": "Lebar (mm)",
        "tinggi_mm": "Tinggi (mm)",
        "jarak_roda_mm": "Jarak Roda (mm)"
    }

    peta_kolom = dict(kolom_utama)
    if sertakan_dimensi:
        peta_kolom.update(kolom_dimensi)

    kolom_ada = [k for k in peta_kolom if k in df_corr.columns]
    matriks_corr = df_corr[kolom_ada].rename(columns=peta_kolom).corr()

    fig_corr = px.imshow(
        matriks_corr,
        text_auto=".2f",
        aspect="auto",
        zmin=-1,
        zmax=1,
        color_continuous_scale="RdBu_r",
        labels=dict(color="Korelasi (r)")
    )
    fig_corr.update_layout(
        title="Matriks Korelasi Pearson Antarvariabel Numerik",
        height=560
    )
    st.plotly_chart(fig_corr, use_container_width=True)

    if jumlah_anomali > 0:
        st.caption(
            f"Catatan data: Terdapat {jumlah_anomali} unit dengan penanda dimensi bermasalah (`flag_dimensi = True`). "
            "Kolom turunan `price` dan `log_price` dikecualikan agar tidak menimbulkan redundansi dengan `price_juta`."
        )

    st.info(
        "**Interpretasi Peta Korelasi:**\n"
        "- **Korelasi Positif Terkuat dengan Harga:** Kapasitas mesin (`r = 0,64`), lebar bodi (`r = 0,49`), ukuran velg (`r = 0,46`), dan kapasitas tangki (`r = 0,40`) "
        "berkorelasi positif paling kuat dengan harga penawaran—semakin besar kelas mesin dan bodi mobil, semakin tinggi harganya.\n"
        "- **Korelasi Negatif dengan Harga:** Jumlah pintu (`r = -0,38`), jarak tempuh (`r = -0,29`), dan kapasitas kursi (`r = -0,26`) berkorelasi negatif, "
        "karena mobil mewah/sport umumnya berkonfigurasi 2–4 pintu dan kursi lebih sedikit, sedangkan mobil keluarga 7-seater dan unit berjarak tempuh tinggi berada pada segmen harga lebih terjangkau.\n"
        "- **Korelasi Antarspesifikasi Fisik:** Panjang, lebar, jarak roda, dan kapasitas tangki saling berkorelasi positif kuat karena sama-sama merepresentasikan dimensi kelas kendaraan."
    )
