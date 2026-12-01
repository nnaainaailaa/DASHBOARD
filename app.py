import streamlit as st
from pathlib import Path
from utilitas import baca_data
from bagian import pasar, bivariat, multivariat, persiapan, pemodelan, keputusan

st.set_page_config(page_title="Di Balik Harga Mobil Bekas", page_icon="🚗", layout="wide")
ROOT = Path(__file__).resolve().parent
st.markdown(f"<style>{(ROOT / 'style.css').read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

try:
    df = baca_data()
except (FileNotFoundError, ValueError) as e:
    st.error(f"Dataset belum bisa dibaca: {e}")
    st.stop()

kiri, kanan = st.columns([3, 2], vertical_alignment="center")
with kiri:
    st.markdown("""<div class="hero"><div class="hero-label">PENGANTAR SAINS DATA • KELOMPOK 10 • IPB</div><h1>DI BALIK HARGA<br>MOBIL BEKAS</h1><p>Eksplorasi hubungan harga dengan spesifikasi kendaraan dan pemodelan harga mobil bekas.</p></div>""", unsafe_allow_html=True)
with kanan:
    st.image(str(ROOT / "aset" / "mobil.svg"), width="stretch")

menu = ["01. Gambaran Pasar", "02. Eksplorasi Harga", "03. Pengolahan dan Pemodelan", "04. Estimasi dan Rekomendasi"]
halaman = st.segmented_control("Navigasi", menu, default=menu[0], selection_mode="single", width="stretch", label_visibility="collapsed", key="navigasi") or menu[0]

if halaman == menu[0]:
    pasar.tampilkan(df)
elif halaman == menu[1]:
    st.header("Eksplorasi Harga Mobil Bekas")
    st.write("Mengungkap hubungan karakteristik kendaraan dengan harga.")
    a,b,c,d = st.tabs(["Perbandingan Merek", "Mesin dan Jarak Tempuh", "Analisis Multivariat", "Peta Korelasi"])
    with a: bivariat.merek(df)
    with b: bivariat.spesifikasi(df)
    with c: multivariat.gabungan(df)
    with d: multivariat.korelasi(df)
elif halaman == menu[2]:
    st.header("Pengolahan Data dan Pemodelan")
    a,b,c = st.tabs(["Persiapan Data", "Seleksi Variabel", "Evaluasi Model"])
    with a: persiapan.audit(df)
    with b: persiapan.seleksi()
    with c: pemodelan.tampilkan()
else:
    keputusan.tampilkan(df)

st.divider()
st.caption("Kelompok 10 • Pengantar Sains Data • IPB | Sumber: dataset Carmudi. Harga merupakan harga penawaran.")
