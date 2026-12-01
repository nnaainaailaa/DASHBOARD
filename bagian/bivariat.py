import pandas as pd
import streamlit as st
import plotly.express as px
from utilitas import WARNA, angka

LABEL_TRANSMISI = {
    "Automatic": "Otomatis",
    "Manual": "Manual",
}

LABEL_BAHAN_BAKAR = {
    "Petrol": "Bensin",
    "Hybrid": "Hibrida",
    "Diesel": "Diesel",
    "Electric": "Listrik",
}


def merek(df):
    st.subheader("Perbandingan Distribusi Harga Antar Merek")
    st.caption(
        "Mengeksplorasi variasi harga penawaran (dalam juta rupiah) di berbagai merek "
        "serta perbandingan berdasarkan jenis transmisi dan bahan bakar."
    )

    data = df.copy()
    data["Transmisi"] = data["transmisi"].replace(LABEL_TRANSMISI)
    data["Bahan bakar"] = data["tipe_bahan_bakar"].replace(LABEL_BAHAN_BAKAR)

    col_f1, col_f2, col_f3 = st.columns([1.2, 1.8, 1])
    with col_f1:
        top_n = st.slider(
            "Jumlah merek terpopuler",
            min_value=5,
            max_value=20,
            value=10,
            step=1,
            key="biv_top_n_merek",
        )
    merek_teratas = data["brand"].value_counts().head(top_n).index.tolist()

    with col_f2:
        pilihan_merek = st.multiselect(
            "Pilih merek yang ditampilkan",
            options=sorted(data["brand"].unique()),
            default=merek_teratas,
            key="biv_pilih_merek",
        )
    with col_f3:
        skala_log = st.toggle(
            "Gunakan skala logaritmik",
            value=True,
            help="Skala log membantu memperjelas sebaran harga pada merek mass-market karena adanya outlier mobil mewah.",
            key="biv_log_merek",
        )

    df_merek = data[data["brand"].isin(pilihan_merek)] if pilihan_merek else data[data["brand"].isin(merek_teratas)]

    urutan_merek = (
        df_merek.groupby("brand")["price_juta"]
        .median()
        .sort_values(ascending=False)
        .index.tolist()
    )

    fig_merek = px.box(
        df_merek,
        x="brand",
        y="price_juta",
        color="brand",
        category_orders={"brand": urutan_merek},
        color_discrete_sequence=WARNA,
        log_y=skala_log,
        points="outliers",
        labels={
            "brand": "Merek Kendaraan",
            "price_juta": "Harga Penawaran (Juta Rp)",
        },
        title="Distribusi Harga Bekas per Merek (Diurutkan Berdasarkan Median)",
    )
    fig_merek.update_layout(
        showlegend=False,
        xaxis_tickangle=-30,
        height=460,
        margin=dict(t=55, b=40),
    )
    fig_merek.update_traces(
        hovertemplate="<b>%{x}</b><br>Harga: Rp %{y:,.1f} juta<extra></extra>"
    )
    st.plotly_chart(fig_merek, use_container_width=True)

    med_per_merek = (
        df_merek.groupby("brand")["price_juta"]
        .agg(jumlah="count", median="median", iqr=lambda s: s.quantile(0.75) - s.quantile(0.25))
        .sort_values("median", ascending=False)
    )

    merek_tertinggi = med_per_merek.index[0]
    med_tertinggi = med_per_merek.iloc[0]["median"]
    merek_terendah = med_per_merek.index[-1]
    med_terendah = med_per_merek.iloc[-1]["median"]

    st.info(
        f"**Interpretasi Distribusi Harga Antar Merek:**\n\n"
        f"- **Segmentasi pasar sangat kontras:** Dari {len(med_per_merek)} merek yang ditampilkan, "
        f"**{merek_tertinggi}** mencatat median harga tertinggi (**Rp {angka(med_tertinggi, 1)} juta**), "
        f"sedangkan **{merek_terendah}** berada di posisi terendah (**Rp {angka(med_terendah, 1)} juta**).\n"
        f"- **Merek mewah vs merek mass-market:** Merek Eropa/premium (seperti Mercedes-Benz, BMW, dan Lexus) "
        f"memiliki median tinggi sekaligus rentang interkuartil (IQR) yang lebar karena variasi kelas model dan tahun. "
        f"Sebaliknya, merek Jepang/volume tinggi (Toyota, Honda, Daihatsu, Suzuki) terkonsentrasi di segmen "
        f"menengah-bawah (sekitar Rp 150–300 juta) namun memiliki banyak *outlier* atas dari lini MPV/SUV premium."
    )

    st.divider()

    st.subheader("Perbandingan Harga Berdasarkan Transmisi dan Bahan Bakar")

    col_f4, col_f5 = st.columns(2)
    with col_f4:
        pilih_transmisi = st.multiselect(
            "Filter jenis transmisi",
            options=["Otomatis", "Manual"],
            default=["Otomatis", "Manual"],
            key="biv_filter_transmisi",
        )
    with col_f5:
        pilih_bbm = st.multiselect(
            "Filter jenis bahan bakar",
            options=["Bensin", "Hibrida", "Diesel", "Listrik"],
            default=["Bensin", "Hibrida", "Diesel", "Listrik"],
            key="biv_filter_bbm",
        )

    df_kat = data[
        data["Transmisi"].isin(pilih_transmisi if pilih_transmisi else ["Otomatis", "Manual"])
        & data["Bahan bakar"].isin(pilih_bbm if pilih_bbm else ["Bensin", "Hibrida", "Diesel", "Listrik"])
    ]

    kol_kiri, kol_kanan = st.columns(2)

    with kol_kiri:
        fig_trans = px.box(
            df_kat,
            x="Transmisi",
            y="price_juta",
            color="Transmisi",
            color_discrete_map={"Otomatis": WARNA[0], "Manual": WARNA[1]},
            log_y=True,
            points="outliers",
            labels={
                "Transmisi": "Jenis Transmisi",
                "price_juta": "Harga Penawaran (Juta Rp)",
            },
            title="Distribusi Harga Menurut Transmisi (Skala Log)",
        )
        fig_trans.update_layout(showlegend=False, height=410, margin=dict(t=55, b=30))
        st.plotly_chart(fig_trans, use_container_width=True)

        med_auto = data.loc[data["Transmisi"] == "Otomatis", "price_juta"].median()
        med_man = data.loc[data["Transmisi"] == "Manual", "price_juta"].median()
        pct_auto = (data["Transmisi"] == "Otomatis").mean() * 100
        st.info(
            f"**Interpretasi Transmisi:**\n\n"
            f"- Mobil bertransmisi **Otomatis** mendominasi pasar ({angka(pct_auto, 1)}% dari total listing) dan memiliki "
            f"median harga lebih tinggi (**Rp {angka(med_auto, 1)} juta**) dibandingkan **Manual** "
            f"(**Rp {angka(med_man, 1)} juta**).\n"
            f"- Hal ini dipicu oleh preferensi kenyamanan berkendara di perkotaan serta fakta bahwa hampir seluruh "
            f"mobil segmen menengah-atas dan mewah hanya tersedia dalam varian otomatis."
        )

    with kol_kanan:
        urutan_bbm = (
            df_kat.groupby("Bahan bakar")["price_juta"]
            .median()
            .sort_values(ascending=False)
            .index.tolist()
        )
        fig_bbm = px.box(
            df_kat,
            x="Bahan bakar",
            y="price_juta",
            color="Bahan bakar",
            category_orders={"Bahan bakar": urutan_bbm},
            color_discrete_sequence=WARNA,
            log_y=True,
            points="outliers",
            labels={
                "Bahan bakar": "Tipe Bahan Bakar",
                "price_juta": "Harga Penawaran (Juta Rp)",
            },
            title="Distribusi Harga Menurut Bahan Bakar (Skala Log)",
        )
        fig_bbm.update_layout(showlegend=False, height=410, margin=dict(t=55, b=30))
        st.plotly_chart(fig_bbm, use_container_width=True)

        med_bbm = data.groupby("Bahan bakar")["price_juta"].median().sort_values(ascending=False)
        ringkas_bbm = ", ".join([f"{k} (Rp {angka(v, 1)} jt)" for k, v in med_bbm.items()])
        st.info(
            f"**Interpretasi Bahan Bakar:**\n\n"
            f"- Urutan median harga dari tertinggi ke terendah adalah **{ringkas_bbm}**.\n"
            f"- Kendaraan **Diesel** dan **Hibrida** menempati median harga tertinggi karena banyak diisi unit "
            f"SUV/MPV besar maupun teknologi elektrifikasi keluaran lebih baru, sedangkan **Bensin** memiliki "
            f"sebaran paling lebar karena mencakup mulai dari LCGC ekonomis hingga mobil mewah."
        )


def spesifikasi(df):
    st.subheader("Hubungan Jarak Tempuh dan Kapasitas Mesin dengan Harga")
    st.caption(
        "Menganalisis pola keterkaitan jarak tempuh dan kapasitas mesin terhadap harga mobil bekas. "
        "Nilai NA pada kapasitas mesin kendaraan listrik tidak disertakan dalam grafik kapasitas mesin."
    )

    data = df.copy()
    data["Transmisi"] = data["transmisi"].replace(LABEL_TRANSMISI)
    data["Bahan bakar"] = data["tipe_bahan_bakar"].replace(LABEL_BAHAN_BAKAR)

    col_s1, col_s2, col_s3 = st.columns([1.4, 1.2, 1])
    with col_s1:
        filter_bbm_spek = st.multiselect(
            "Filter tipe bahan bakar",
            options=["Bensin", "Hibrida", "Diesel", "Listrik"],
            default=["Bensin", "Hibrida", "Diesel", "Listrik"],
            key="biv_spek_bbm",
        )
    with col_s2:
        tampil_tren = st.checkbox(
            "Tampilkan garis tren OLS",
            value=True,
            key="biv_spek_tren",
        )
    with col_s3:
        skala_log_spek = st.toggle(
            "Skala log pada sumbu harga",
            value=True,
            key="biv_spek_log",
        )

    df_spek = data[
        data["Bahan bakar"].isin(filter_bbm_spek if filter_bbm_spek else ["Bensin", "Hibrida", "Diesel", "Listrik"])
    ]

    st.markdown("#### 1. Hubungan Jarak Tempuh (`mileage_km`) dengan Harga")

    kol_km1, kol_km2 = st.columns([1.6, 1])

    with kol_km1:
        fig_km = px.scatter(
            df_spek,
            x="mileage_km",
            y="price_juta",
            color="Bahan bakar",
            color_discrete_sequence=WARNA,
            log_y=skala_log_spek,
            opacity=0.65,
            hover_data={"brand": True, "model_clean": True, "year": True},
            labels={
                "mileage_km": "Jarak Tempuh (km)",
                "price_juta": "Harga Penawaran (Juta Rp)",
                "Bahan bakar": "Bahan Bakar",
            },
            title="Sebaran Harga terhadap Jarak Tempuh",
        )
        fig_km.update_layout(height=420, margin=dict(t=55, b=35))
        st.plotly_chart(fig_km, use_container_width=True)

    with kol_km2:
        fig_dens_km = px.density_contour(
            df_spek,
            x="mileage_km",
            y="price_juta",
            log_y=skala_log_spek,
            color_discrete_sequence=[WARNA[0]],
            labels={
                "mileage_km": "Jarak Tempuh (km)",
                "price_juta": "Harga Penawaran (Juta Rp)",
            },
            title="Peta Kepadatan Jarak Tempuh & Harga",
        )
        fig_dens_km.update_traces(contours_coloring="fill", colorscale="Greens", showscale=False)
        fig_dens_km.update_layout(height=420, margin=dict(t=55, b=35))
        st.plotly_chart(fig_dens_km, use_container_width=True)

    kor_km = df_spek["mileage_km"].corr(df_spek["price_juta"], method="spearman")
    st.info(
        f"**Interpretasi Hubungan Jarak Tempuh dengan Harga:**\n\n"
        f"- Terdapat **hubungan negatif moderat** antara jarak tempuh dan harga bekas "
        f"(korelasi Spearman r_s = {angka(kor_km, 2)}): semakin tinggi kilometer pemakaian, "
        f"harga penawaran cenderung menurun akibat depresiasi dan keausan komponen.\n"
        f"- **Konsentrasi pasar:** Peta kepadatan menunjukkan mayoritas unit berada pada rentang jarak tempuh "
        f"**25.000–75.000 km** dengan harga **Rp 150–350 juta**. Unit berjarak tempuh rendah (< 20.000 km) "
        f"menunjukkan variasi harga sangat lebar karena mencakup mobil kompak baru hingga mobil mewah berharga miliaran."
    )

    st.divider()

    st.markdown("#### 2. Hubungan Kapasitas Mesin (`engine_cc_clean`) dengan Harga")

    df_mesin = df_spek.dropna(subset=["engine_cc_clean"]).copy()
    jumlah_na_listrik = df["engine_cc_clean"].isna().sum()

    st.caption(
        f"Catatan: Sebanyak {jumlah_na_listrik} unit kendaraan listrik (Electric) memiliki nilai NA pada "
        f"`engine_cc_clean` dan tidak disertakan dalam analisis kapasitas mesin di bawah ini."
    )

    if df_mesin.empty:
        st.warning("Tidak ada data kapasitas mesin untuk filter yang dipilih (kendaraan listrik tidak memiliki cc mesin).")
        return

    kol_cc1, kol_cc2 = st.columns([1.5, 1])

    with kol_cc1:
        fig_cc = px.scatter(
            df_mesin,
            x="engine_cc_clean",
            y="price_juta",
            color="Bahan bakar",
            color_discrete_sequence=WARNA,
            log_y=skala_log_spek,
            opacity=0.68,
            hover_data={"brand": True, "model_clean": True, "year": True},
            labels={
                "engine_cc_clean": "Kapasitas Mesin (cc)",
                "price_juta": "Harga Penawaran (Juta Rp)",
                "Bahan bakar": "Bahan Bakar",
            },
            title="Sebaran Harga terhadap Kapasitas Mesin (cc)",
        )
        if tampil_tren and len(df_mesin) > 2:
            import numpy as np
            x_val = df_mesin["engine_cc_clean"].to_numpy()
            y_val = df_mesin["price_juta"].to_numpy()
            slope, intercept = np.polyfit(x_val, y_val, 1)
            x_line = np.linspace(x_val.min(), x_val.max(), 100)
            y_line = np.maximum(slope * x_line + intercept, 1)
            fig_cc.add_scatter(
                x=x_line,
                y=y_line,
                mode="lines",
                name="Garis Tren",
                line=dict(color=WARNA[1], width=2.5, dash="dash"),
            )
        fig_cc.update_layout(height=420, margin=dict(t=55, b=35))
        st.plotly_chart(fig_cc, use_container_width=True)

    with kol_cc2:
        batas = [0, 1200, 1500, 2000, 3000, 10000]
        label_kelas = ["≤ 1.200 cc", "1.201–1.500 cc", "1.501–2.000 cc", "2.001–3.000 cc", "> 3.000 cc"]
        df_mesin["kelas_cc"] = pd.cut(df_mesin["engine_cc_clean"], bins=batas, labels=label_kelas)

        fig_box_cc = px.box(
            df_mesin,
            x="kelas_cc",
            y="price_juta",
            color="kelas_cc",
            category_orders={"kelas_cc": label_kelas},
            color_discrete_sequence=WARNA,
            log_y=skala_log_spek,
            labels={
                "kelas_cc": "Kelas Kapasitas Mesin",
                "price_juta": "Harga Penawaran (Juta Rp)",
            },
            title="Distribusi Harga per Kelas Kapasitas Mesin",
        )
        fig_box_cc.update_layout(showlegend=False, xaxis_tickangle=-20, height=420, margin=dict(t=55, b=35))
        st.plotly_chart(fig_box_cc, use_container_width=True)

    kor_cc = df_mesin["engine_cc_clean"].corr(df_mesin["price_juta"], method="spearman")
    st.info(
        f"**Interpretasi Hubungan Kapasitas Mesin dengan Harga:**\n\n"
        f"- Kapasitas mesin memiliki **korelasi positif yang kuat** dengan harga mobil bekas "
        f"(korelasi Spearman r_s = {angka(kor_cc, 2)}): kenaikan kapasitas mesin diikuti kenaikan kelas segmen dan harga kendaraan.\n"
        f"- **Pola per kelas mesin:** Segmen **≤ 1.200 cc** (didominasi LCGC & city car) memiliki median terendah, "
        f"kelas **1.201–1.500 cc** menjadi segmen paling padat (LMPV & LSUV populer), sedangkan kelas "
        f"**2.001–3.000 cc** dan **> 3.000 cc** (SUV besar, MPV mewah, serta mobil sport) melonjak tajam ke rentang ratusan juta hingga miliaran rupiah."
    )
    