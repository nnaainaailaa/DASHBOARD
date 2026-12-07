import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from utilitas import BBM, TRANS, WARNA, angka, rupiah_juta, tabel, grafik, model, hasil_model


def fmt_id(nilai, desimal=0):
    if pd.isna(nilai):
        return "-"
    if desimal == 0:
        return f"{round(float(nilai)):,}".replace(",", ".")
    teks = f"{float(nilai):,.{desimal}f}"
    utama, pecahan = teks.split(".")
    return f"{utama.replace(',', '.')},{pecahan}"


def zona_harga(harga, batas_rendah, p25, p75):
    if not harga:
        return ('Masukkan harga penjual','Isi harga untuk melihat posisi penawaran.','#52647B','#FFFFFF')
    if harga < batas_rendah:
        return ('Zona Abu-abu','Harganya jauh lebih rendah dari penawaran pembanding. Pastikan angka tersebut harga penuh, bukan uang muka, dan cek kondisi mobil.','#52647B','#F1F5F9')
    if harga < p25:
        return ('Zona Hijau','Harganya lebih rendah dari sebagian besar pembanding. Tetap cek kondisi mobil dan riwayat servis sebelum membeli.','#227047','#E5F7EB')
    if harga <= p75:
        return ('Zona Biru','Harganya masih dalam rentang tengah pembanding. Kondisi dan kelengkapan mobil bisa jadi pertimbangan selanjutnya.','#176A9C','#E5F3FC')
    return ('Zona Pink','Harganya lebih tinggi dari sebagian besar pembanding. Cek apakah kondisi dan kelengkapannya sepadan dengan harga tersebut.','#A52B7F','#FCE8F6')

def kategori_kelas_mesin(row):
    if row.get("tipe_bahan_bakar") == "Electric":
        return "Mobil Listrik"
    cc = row.get("engine_cc_clean", np.nan)
    if pd.isna(cc):
        return "Kapasitas tidak diketahui"
    if cc < 1500:
        return "Mesin < 1.500 cc"
    if cc <= 2000:
        return "Mesin 1.500–2.000 cc"
    return "Mesin > 2.000 cc"


def cari_pembanding_fleksibel(df_sub, tahun_tengah, km, n=12):
    if df_sub.empty:
        return df_sub
    d = df_sub.copy()
    jarak = pd.Series(0.0, index=d.index)
    s_thn = max(float(d["year"].std(ddof=0)), 1.0)
    s_km = max(float(d["mileage_km"].std(ddof=0)), 10000.0)
    jarak += ((d["year"] - float(tahun_tengah)) / s_thn) ** 2 * 2.0
    jarak += ((d["mileage_km"] - float(km)) / s_km) ** 2
    return d.loc[jarak.sort_values().head(n).index]


FITUR=['brand','year','mileage_km','transmisi','tipe_bahan_bakar','engine_cc_clean','kapasitas_kursi','velg_depan_inci']

def cari_pembanding(df,ref,n=10):
    # Kemiripan spesifikasi saja, tidak menggunakan harga agar pembanding tidak bias ke hasil model.
    d=df[df.tipe_bahan_bakar.eq(ref['tipe_bahan_bakar'])].copy();d=d[d.brand.eq(ref['brand'])].copy()
    if d.empty:return d
    jarak=pd.Series(0.,index=d.index)
    for k in ['year','mileage_km','engine_cc_clean','kapasitas_kursi','velg_depan_inci']:
        s=d[k].fillna(0);scale=max(float(s.std(ddof=0)),1.);jarak+=((s-float(ref[k]))/scale)**2
    jarak+=(d.transmisi!=ref['transmisi']).astype(float);return d.loc[jarak.sort_values().head(n).index]

def tab_estimasi(df):
    a,b=st.columns([1,1.15]);
    with a:
        brands=sorted(df.brand.unique());m=st.selectbox('Merek',brands,index=brands.index('Toyota') if 'Toyota' in brands else 0,key='est_m');d=df[df.brand.eq(m)];fuels=sorted(d.tipe_bahan_bakar.unique());c1,c2=st.columns(2);f=c1.selectbox('Bahan bakar',fuels,format_func=lambda x:BBM.get(x,x),key='est_f');q=d[d.tipe_bahan_bakar.eq(f)];tr=c2.selectbox('Transmisi',sorted(q.transmisi.unique()),format_func=lambda x:TRANS.get(x,x),key='est_tr');q=q[q.transmisi.eq(tr)];c1,c2=st.columns(2);y=c1.number_input('Tahun produksi',int(df.year.min()),int(df.year.max()),int(q.year.median()),key='est_y');km=c2.number_input('Jarak tempuh (km)',0,int(df.mileage_km.max()),int(q.mileage_km.median()),step=1000,key='est_km');c1,c2,c3=st.columns(3);ccs=sorted(q.engine_cc_clean.dropna().unique().tolist()) or [0];cc=0 if f=='Electric' else c1.selectbox('Mesin (cc)',ccs,key='est_cc');
        if f=='Electric':c1.caption('Mesin cc tidak berlaku')
        kursi=c2.selectbox('Jumlah kursi',sorted(q.kapasitas_kursi.unique()),key='est_kursi');velg=c3.selectbox('Velg (inci)',sorted(q.velg_depan_inci.unique()),key='est_velg');st.caption('Pilihan berasal dari data merek dan bahan bakar terpilih. Pastikan spesifikasi sesuai mobil Anda.')
    ref=dict(zip(FITUR,[m,y,km,tr,f,cc,kursi,velg]));
    with b:
        st.markdown(f"**Hasil prediksi {hasil_model()['model_terbaik']}**")
        try: harga=float(model().predict(pd.DataFrame([ref])[FITUR])[0]);
        except Exception:st.error('Model tidak dapat dimuat atau digunakan. Hubungi tim pemodelan.');return
        if not np.isfinite(harga) or harga<=0:st.warning('Model tidak menghasilkan harga yang layak ditampilkan.');return
        st.metric('Perkiraan harga',rupiah_juta(harga));p=cari_pembanding(df,ref);st.caption(f"Rata-rata selisih perkiraan pada {hasil_model()['diagnostik']['jumlah_testing']} data uji: {rupiah_juta(hasil_model()['evaluasi_testing_tanpa_overlap']['MAE'],1)}. Bukan batas kesalahan untuk mobil ini.")
        if len(p)>=5:
            lo,hi=p.price_juta.quantile([.25,.75]);st.write(f'50% tengah harga {len(p)} kendaraan pembanding: **Rp {angka(lo)}–{angka(hi)} juta**.');st.caption('Kisaran pembanding bukan interval prediksi. Kemiripan dihitung dari spesifikasi, tidak dari harga.')
        else:st.info('Data pembanding terlalu sedikit untuk menyimpulkan kisaran harga.')
        st.caption('Gunakan sebagai acuan awal. Kondisi fisik, riwayat servis, dan negosiasi belum diperhitungkan. Prediksi belum divalidasi pada data eksternal.')
        with st.expander('Lihat kendaraan pembanding'):tabel(p,'est_pb',200)


def tampilkan(df):
    st.markdown('<div class="page-heading"><div class="eyebrow">03 / ESTIMASI & PENCARIAN</div><h1>Cek Harga Mobil.</h1></div>', unsafe_allow_html=True)
    st.caption('Perbandingan penawaran, prediksi harga, dan pencarian sesuai anggaran.')

    df_clean = df.copy()
    df_clean["Transmisi_ID"] = df_clean["transmisi"].map(TRANS).fillna(df_clean["transmisi"])
    df_clean["BBM_ID"] = df_clean["tipe_bahan_bakar"].map(BBM).fillna(df_clean["tipe_bahan_bakar"])
    df_clean["Kelas_Mobil"] = df_clean.apply(kategori_kelas_mesin, axis=1)

    semua_merek = sorted(df_clean["brand"].dropna().unique())
    urutan_kelas = [
        "Mesin < 1.500 cc",
        "Mesin 1.500–2.000 cc",
        "Mesin > 2.000 cc",
        "Mobil Listrik",
    ]
    semua_kelas = [k for k in urutan_kelas if k in df_clean["Kelas_Mobil"].unique()]
    opsi_trans_id = sorted(df_clean["Transmisi_ID"].dropna().unique())
    opsi_bbm_id = sorted(df_clean["BBM_ID"].dropna().unique())

    tahun_min_slider = int(df_clean["year"].min())
    tahun_max = int(df_clean["year"].max())

    menu = st.segmented_control(
        "Pilih layanan",
        options=["Cek harga penjual", "Prediksi harga", "Cari sesuai anggaran", "Rekomendasi"],
        default="Cek harga penjual",
        label_visibility="collapsed",
        key="menu_keputusan_final",
    ) or "Cek harga penjual"

    if menu == "Prediksi harga":
        tab_estimasi(df)
        return
    if menu == "Rekomendasi":
        st.markdown("**Sebelum jual atau beli mobil**")
        st.markdown('''<div class="advice-grid"><section class="advice-card"><h3 class="advice-blue">Untuk pembeli</h3><ul><li><b>Tentukan anggaran.</b> Sisakan dana untuk biaya tambahan.</li><li><b>Bandingkan mobil sejenis.</b> Perhatikan merek, tahun dan spesifikasi.</li><li><b>Perhatikan kilometer.</b> Kilometer rendah belum tentu menjamin kondisi baik.</li><li><b>Periksa mobil langsung.</b> Cek kondisi fisik, riwayat servis dan surat kendaraan.</li></ul></section><section class="advice-card"><h3 class="advice-pink">Untuk penjual</h3><ul><li><b>Cek harga pembanding.</b> Cari penawaran dengan spesifikasi yang mirip.</li><li><b>Sesuaikan dengan kondisi.</b> Pertimbangkan kelengkapan dan kondisi mobil.</li><li><b>Gunakan prediksi harga.</b> Jadikan referensi tambahan, bukan harga pasti.</li><li><b>Siapkan ruang negosiasi.</b> Harga penawaran bisa berbeda dari harga akhir.</li></ul></section></div>''',unsafe_allow_html=True)
        st.markdown('''<section class="advice-card advice-summary"><h3>Kesimpulan</h3><ul><li>Harga mobil berkaitan dengan merek, usia, jarak tempuh dan spesifikasi.</li><li>Perbandingan lebih relevan untuk mobil dengan karakteristik yang mirip.</li><li>Data dan prediksi membantu mempersempit pilihan, tetapi bukan pengganti pemeriksaan mobil.</li></ul></section>''',unsafe_allow_html=True)
        return
    # =========================================================================
    # MENU 1: ESTIMASI & CEK HARGA PENJUAL
    # =========================================================================
    if menu == "Cek harga penjual":
        with st.container(border=True):
            c1, c2 = st.columns(2)
            with c1:
                pilih_merek = st.multiselect(
                    "Merek kendaraan",
                    options=semua_merek,
                    default=[],
                    placeholder="Semua merek di pasaran",
                    key="kep_merek_multi",
                )
            with c2:
                default_kelas = (
                    ["Mesin 1.500–2.000 cc"]
                    if "Mesin 1.500–2.000 cc" in semua_kelas
                    else semua_kelas[:1]
                )
                pilih_kelas = st.multiselect(
                    "Kapasitas mesin",
                    options=semua_kelas,
                    default=default_kelas,
                    placeholder="Semua kelas kapasitas mesin",
                    key="kep_kelas_multi",
                )

            c3, c4, c5 = st.columns([1.25, 1, 1])
            with c3:
                rentang_tahun = st.slider(
                    "Rentang tahun produksi",
                    min_value=tahun_min_slider,
                    max_value=tahun_max,
                    value=(tahun_min_slider, tahun_max),
                    step=1,
                    key="kep_rentang_tahun",
                )
                tahun_awal, tahun_akhir = rentang_tahun
                tahun_tengah = (tahun_awal + tahun_akhir) / 2.0
            with c4:
                km = st.number_input(
                    "Jarak tempuh (km)",
                    min_value=0,
                    max_value=500000,
                    value=60000,
                    step=5000,
                    key="kep_km",
                )
            with c5:
                harga_penjual = st.number_input(
                    "Harga penjual (juta Rp)",
                    min_value=0,
                    max_value=15000,
                    value=180,
                    step=5,
                    help="Masukkan angka 0 apabila hanya ingin mengetahui harga acuan pasar.",
                    key="kep_harga_jual",
                )

            df_kandidat_awal = df_clean.copy()
            if pilih_merek:
                df_kandidat_awal = df_kandidat_awal[df_kandidat_awal["brand"].isin(pilih_merek)]
            if pilih_kelas:
                df_kandidat_awal = df_kandidat_awal[df_kandidat_awal["Kelas_Mobil"].isin(pilih_kelas)]

            with st.expander("Filter tambahan: model, transmisi, bahan bakar", expanded=False):
                s1, s2, s3 = st.columns([1.4, 1, 1])
                with s1:
                    opsi_model_dinamis = (
                        sorted(df_kandidat_awal["model_clean"].dropna().unique())
                        if "model_clean" in df_kandidat_awal.columns
                        else []
                    )
                    pilih_model = st.multiselect(
                        "Model spesifik",
                        options=opsi_model_dinamis,
                        default=[],
                        placeholder="Semua model yang sesuai",
                        key="kep_model_multi",
                    )
                with s2:
                    pilih_trans = st.multiselect(
                        "Transmisi",
                        options=opsi_trans_id,
                        default=opsi_trans_id,
                        key="kep_trans_multi",
                    )
                with s3:
                    pilih_bbm = st.multiselect(
                        "Bahan bakar",
                        options=opsi_bbm_id,
                        default=opsi_bbm_id,
                        key="kep_bbm_multi",
                    )

        df_cocok = df_kandidat_awal.copy()
        if pilih_model and "model_clean" in df_cocok.columns:
            df_cocok = df_cocok[df_cocok["model_clean"].isin(pilih_model)]
        if pilih_trans:
            df_cocok = df_cocok[df_cocok["Transmisi_ID"].isin(pilih_trans)]
        if pilih_bbm:
            df_cocok = df_cocok[df_cocok["BBM_ID"].isin(pilih_bbm)]

        pembanding_rentang = df_cocok[df_cocok["year"].between(tahun_awal, tahun_akhir)]
        pembanding_ketat = pembanding_rentang[
            pembanding_rentang["mileage_km"].between(max(0, km - 45000), km + 45000)
        ]

        cakupan = "tahun terpilih dan jarak tempuh ±45.000 km"
        if len(pembanding_ketat) >= 5:
            pembanding = cari_pembanding_fleksibel(pembanding_ketat, tahun_tengah, km, n=12)
        elif not pembanding_rentang.empty:
            cakupan = "tahun terpilih; jarak tempuh diperluas karena data terbatas"
            pembanding = cari_pembanding_fleksibel(pembanding_rentang, tahun_tengah, km, n=12)
        else:
            pembanding = pembanding_rentang

        if pembanding.empty:
            st.warning(
                "Tidak ditemukan unit pembanding yang sesuai dengan kombinasi kriteria tersebut. "
                "Silakan perluas rentang tahun produksi, pilihan merek, atau kelas kapasitas mesin."
            )
        else:
            harga_acuan = float(pembanding["price_juta"].median())
            p25 = float(pembanding["price_juta"].quantile(0.25))
            p75 = float(pembanding["price_juta"].quantile(0.75))
            p_min = float(pembanding["price_juta"].min())

            label_tahun = f"{tahun_awal}" if tahun_awal == tahun_akhir else f"{tahun_awal}–{tahun_akhir}"
            ringkas_merek_txt = (
                ", ".join(pilih_merek[:3]) + (f" (+{fmt_id(len(pilih_merek)-3)} merek)" if len(pilih_merek) > 3 else "")
                if pilih_merek
                else "Semua merek"
            )
            ringkas_kelas_txt = (
                ", ".join(pilih_kelas[:2]) + (f" (+{fmt_id(len(pilih_kelas)-2)} kelas)" if len(pilih_kelas) > 2 else "")
                if pilih_kelas
                else "Semua kelas mesin"
            )

            if len(pembanding) < 5:
                st.info(f"Hanya ada {len(pembanding)} mobil pembanding. Belum cukup untuk menilai posisi harga.")
                tabel(pembanding, 'cek_sedikit', 180)
                return
            nilai_jarum = float(harga_penjual) if harga_penjual > 0 else harga_acuan
            selisih = float(harga_penjual)-harga_acuan
            batas_ungu = p_min * .85
            judul, narasi, warna_zona, latar_zona = zona_harga(harga_penjual, batas_ungu, p25, p75)
            batas_atas_meter = max(p75*1.45, nilai_jarum*1.15, 100.)
            a,b,c,d=st.columns(4)
            a.metric("Harga penjual", f"Rp {fmt_id(harga_penjual,2)} jt" if harga_penjual else "Belum diisi")
            b.metric("Harga tengah pembanding", f"Rp {fmt_id(harga_acuan,2)} jt")
            c.metric("Kisaran tengah (50%)", f"Rp {fmt_id(p25,2)}–{fmt_id(p75,2)} jt")
            d.metric("Selisih dari harga tengah", (f"{'+' if selisih>0 else '−' if selisih<0 else ''}Rp {fmt_id(abs(selisih),2)} jt" if harga_penjual else "—"))
            kiri,kanan=st.columns([1,1.25])
            with kiri:
                fig=go.Figure(go.Indicator(mode="gauge+number" if harga_penjual else "gauge",value=nilai_jarum,
                    number={"prefix":"Rp ","suffix":" jt","valueformat":",.2~f","font":{"size":22,"color":"#104C25"}},
                    gauge={"axis":{"range":[0,batas_atas_meter],"tickformat":",.0f","nticks":5,"tickfont":{"size":11}},"bar":{"color":"#1455E9","thickness":.24 if harga_penjual else 0},
                    "steps":[{"range":[0,batas_ungu],"color":"#CBD5E1"},{"range":[batas_ungu,p25],"color":"#D0F2D7"},{"range":[p25,p75],"color":"#59A9DF"},{"range":[p75,batas_atas_meter],"color":"#ED50C1"}],
                    "threshold":{"value":harga_acuan,"line":{"color":"#104C25","width":3},"thickness":.85}},domain={"x":[.07,.93],"y":[.02,.86]}))
                fig.update_layout(height=220,margin=dict(l=35,r=35,t=35,b=15),paper_bgcolor="rgba(0,0,0,0)",separators=",.")
                st.markdown("**Posisi harga mobil**")
                st.plotly_chart(fig,theme=None,width="stretch",key="cek_meter_final",config={"displayModeBar":False})
                st.markdown('<div class="result-note">Zona abu-abu · Zona hijau · Zona biru · Zona pink. Garis hijau tua menandai harga tengah.</div>', unsafe_allow_html=True)
            with kanan:
                if harga_penjual:
                    beda = f"Rp {fmt_id(abs(selisih),2)} juta {'lebih murah' if selisih<0 else 'lebih mahal'} dari harga tengah." if selisih else "Sama dengan harga tengah."
                else: beda=""
                tambahan = " Pilih merek dan model untuk hasil yang lebih spesifik." if not pilih_merek or not pilih_model else ""
                st.markdown(f'<div class="price-result zone-result" style="--zone-color:{warna_zona};--zone-bg:{latar_zona}"><strong>{judul}</strong><p>{beda} {narasi}</p><div class="result-note">Berdasarkan {len(pembanding)} mobil pembanding ({cakupan}). Rentang tengah mencakup 50% harga pembanding. Ini bukan harga transaksi atau jaminan kondisi mobil.{tambahan}</div></div>',unsafe_allow_html=True)
            with st.expander(f"Lihat {fmt_id(len(pembanding))} mobil pembanding", expanded=False):
                tabel_pembanding = pembanding.copy()
                tabel_pembanding["Jarak tempuh (km)"] = tabel_pembanding["mileage_km"].apply(fmt_id)
                tabel_pembanding["Harga (juta Rp)"] = tabel_pembanding["price_juta"].apply(fmt_id)
                kolom_tampil = [
                    c for c in ["brand", "model_clean", "Kelas_Mobil", "year", "Transmisi_ID", "BBM_ID", "Jarak tempuh (km)", "Harga (juta Rp)"]
                    if c in tabel_pembanding.columns
                ]
                st.dataframe(
                    tabel_pembanding[kolom_tampil].rename(columns={
                        "brand": "Merek",
                        "model_clean": "Model",
                        "Kelas_Mobil": "Kelas mesin",
                        "year": "Tahun produksi",
                        "Transmisi_ID": "Transmisi",
                        "BBM_ID": "Bahan bakar",
                    }),
                    use_container_width=True,
                    hide_index=True,
                )

    # =========================================================================
    # MENU 2: CARI SESUAI ANGGARAN
    # =========================================================================
    else:
        with st.container(border=True):
            b1, b2, b3 = st.columns([1.2, 1.2, 1.1])
            with b1:
                budget_maks = st.slider(
                    "Anggaran maksimal (juta Rp)",
                    min_value=50,
                    max_value=1500,
                    value=200,
                    step=10,
                    key="rek_budget",
                )
            with b2:
                pilih_kelas_rek = st.multiselect(
                    "Kapasitas mesin",
                    options=semua_kelas,
                    default=[],
                    placeholder="Semua kelas kapasitas mesin",
                    key="rek_kelas_multi",
                )
            with b3:
                urutan_opsi = st.selectbox(
                    "Urutkan hasil berdasarkan",
                    options=[
                        "Skor pilihan tertinggi",
                        "Tahun produksi terbaru",
                        "Jarak tempuh terendah",
                        "Harga terendah",
                    ],
                    index=0,
                    key="rek_urutan",
                )

            with st.expander("Filter tambahan (merek, transmisi, bahan bakar)", expanded=False):
                ft1, ft2, ft3 = st.columns(3)
                with ft1:
                    rek_merek = st.multiselect("Merek", options=semua_merek, default=[], placeholder="Semua merek", key="rek_merek")
                with ft2:
                    rek_trans = st.multiselect("Transmisi", options=opsi_trans_id, default=opsi_trans_id, key="rek_trans")
                with ft3:
                    rek_bbm = st.multiselect("Bahan bakar", options=opsi_bbm_id, default=opsi_bbm_id, key="rek_bbm")

        kandidat = df_clean[
            (df_clean["price_juta"] <= budget_maks) &
            (df_clean["Transmisi_ID"].isin(rek_trans)) &
            (df_clean["BBM_ID"].isin(rek_bbm))
        ].copy()

        if pilih_kelas_rek:
            kandidat = kandidat[kandidat["Kelas_Mobil"].isin(pilih_kelas_rek)]
        if rek_merek:
            kandidat = kandidat[kandidat["brand"].isin(rek_merek)]

        if kandidat.empty:
            st.warning(
                f"Tidak ditemukan unit pada anggaran **Rp {fmt_id(budget_maks)} juta** dengan kriteria tersebut. "
                f"Penawaran terendah pada data dimulai dari **Rp {fmt_id(df_clean['price_juta'].min())} juta**."
            )
            return

        grup_kolom = ["brand", "model_clean", "year"] if "model_clean" in df_clean.columns else ["brand", "year"]
        patokan_pasar_unit = df_clean.groupby(grup_kolom)["price_juta"].transform("median")
        kandidat["Selisih_Pasar"] = patokan_pasar_unit - kandidat["price_juta"]

        skor_harga = (kandidat["Selisih_Pasar"].rank(pct=True)) * 45
        skor_tahun = (kandidat["year"].rank(pct=True)) * 35
        skor_km = ((1 - kandidat["mileage_km"].rank(pct=True))) * 20
        kandidat["Skor_Kelayakan"] = (skor_harga + skor_tahun + skor_km).round(0).astype(int)

        if urutan_opsi == "Skor pilihan tertinggi":
            kandidat_urut = kandidat.sort_values(["Skor_Kelayakan", "year", "price_juta"], ascending=[False, False, True])
        elif urutan_opsi == "Tahun produksi terbaru":
            kandidat_urut = kandidat.sort_values(["year", "mileage_km", "price_juta"], ascending=[False, True, True])
        elif urutan_opsi == "Jarak tempuh terendah":
            kandidat_urut = kandidat.sort_values(["mileage_km", "year", "price_juta"], ascending=[True, False, True])
        else:
            kandidat_urut = kandidat.sort_values(["price_juta", "year"], ascending=[True, False])

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Unit sesuai anggaran", f"{fmt_id(len(kandidat))} unit")
        m2.metric("Harga tengah pilihan", f"Rp {fmt_id(kandidat['price_juta'].median())} juta")
        m3.metric("Tahun produksi umum", f"{int(kandidat['year'].median())}")
        m4.metric("Jarak tempuh umum", f"{fmt_id(kandidat['mileage_km'].median())} km")

        with st.expander("Grafik pilihan sesuai anggaran"):
            col_g1, col_g2 = st.columns(2)
            with col_g1:
                top_merek_budget = (
                    kandidat.groupby("brand", as_index=False)
                    .agg(Jumlah=("price_juta", "count"))
                    .sort_values("Jumlah", ascending=True)
                    .tail(8)
                )
                top_merek_budget["Label_Jumlah"] = top_merek_budget["Jumlah"].apply(fmt_id)
                fig_merek = px.bar(
                    top_merek_budget,
                    x="Jumlah",
                    y="brand",
                    orientation="h",
                    text="Label_Jumlah",
                    title=f"Merek terbanyak pada anggaran ≤ Rp {fmt_id(budget_maks)} juta",
                    labels={"Jumlah": "Jumlah unit tersedia", "brand": "Merek"},
                    color_discrete_sequence=[WARNA[0]],
                )
                fig_merek.update_traces(textposition="outside")
                fig_merek.update_layout(height=245, margin=dict(l=8, r=14, t=34, b=6), separators=",.")
                st.plotly_chart(fig_merek, use_container_width=True)

            with col_g2:
                sebaran_tahun = (
                    kandidat.groupby("year", as_index=False)["price_juta"]
                    .count()
                    .rename(columns={"price_juta": "Jumlah"})
                    .sort_values("year")
                )
                sebaran_tahun["Label_Jumlah"] = sebaran_tahun["Jumlah"].apply(fmt_id)
                fig_tahun = px.bar(
                    sebaran_tahun,
                    x="year",
                    y="Jumlah",
                    text="Label_Jumlah",
                    title="Sebaran tahun produksi yang terjangkau",
                    labels={"year": "Tahun produksi", "Jumlah": "Jumlah unit"},
                    color_discrete_sequence=[WARNA[1]],
                )
                fig_tahun.update_traces(textposition="outside")
                fig_tahun.update_layout(height=245, margin=dict(l=8, r=10, t=34, b=6), separators=",.")
                st.plotly_chart(fig_tahun, use_container_width=True)

        kandidat_naik = df_clean[
            (df_clean["price_juta"] > budget_maks) &
            (df_clean["price_juta"] <= budget_maks + 25) &
            (df_clean["Transmisi_ID"].isin(rek_trans)) &
            (df_clean["BBM_ID"].isin(rek_bbm))
        ]
        if pilih_kelas_rek:
            kandidat_naik = kandidat_naik[kandidat_naik["Kelas_Mobil"].isin(pilih_kelas_rek)]

        if rek_merek:
            kandidat_naik = kandidat_naik[kandidat_naik["brand"].isin(rek_merek)]
        if not kandidat_naik.empty:
            thn_skrg = int(kandidat["year"].median())
            thn_naik = int(kandidat_naik["year"].median())
            km_skrg = kandidat["mileage_km"].median()
            km_naik = kandidat_naik["mileage_km"].median()
            with st.expander("Pilihan jika anggaran ditambah Rp25 juta"):
                st.write(f"Ada {fmt_id(len(kandidat_naik))} penawaran tambahan hingga Rp {fmt_id(budget_maks+25)} juta. Tahun tengah {thn_naik}, jarak tempuh tengah {fmt_id(km_naik)} km.")

        def keterangan_unit(row):
            catatan = []
            if row["Selisih_Pasar"] >= 10:
                catatan.append(f"Lebih rendah Rp {fmt_id(row['Selisih_Pasar'])} juta dari harga tengah grup")
            if row["mileage_km"] <= 40000:
                catatan.append("Jarak tempuh rendah")
            if row["year"] >= 2021:
                catatan.append("Produksi 2021 atau lebih baru")
            return " • ".join(catatan) if catatan else "Sesuai anggaran"

        top_tampil = kandidat_urut.head(15).copy()
        top_tampil["Keterangan"] = top_tampil.apply(keterangan_unit, axis=1)
        top_tampil["Indeks"] = top_tampil["Skor_Kelayakan"].apply(lambda s: f"{s}/100")
        top_tampil["Jarak tempuh (km)"] = top_tampil["mileage_km"].apply(fmt_id)
        top_tampil["Harga (juta Rp)"] = top_tampil["price_juta"].apply(fmt_id)

        kolom_rekom = [
            c for c in ["Indeks", "brand", "model_clean", "Kelas_Mobil", "year", "Transmisi_ID", "BBM_ID", "Jarak tempuh (km)", "Harga (juta Rp)", "Keterangan"]
            if c in top_tampil.columns
        ]
        st.markdown("**Pilihan mobil sesuai anggaran**")
        st.caption("Skor pilihan adalah peringkat relatif berdasarkan selisih harga (45%), tahun (35%) dan kilometer (20%), bukan penilaian kondisi atau kelayakan mobil.")
        st.dataframe(
            top_tampil[kolom_rekom].rename(columns={
                "Indeks": "Skor pilihan",
                "brand": "Merek",
                "model_clean": "Model",
                "Kelas_Mobil": "Kelas mesin",
                "year": "Tahun produksi",
                "Transmisi_ID": "Transmisi",
                "BBM_ID": "Bahan bakar",
            }),
            width="stretch",
            height=230,
            hide_index=True,
        )
