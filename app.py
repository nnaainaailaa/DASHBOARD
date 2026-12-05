import streamlit as st
from pathlib import Path
st.set_page_config(page_title='Di Balik Harga Mobil Bekas',page_icon='🚗',layout='wide',initial_sidebar_state='expanded')
from utilitas import baca_data
from bagian import pasar,bivariat,multivariat,persiapan,pemodelan,keputusan
st.markdown('<style>'+ (Path(__file__).parent/'style.css').read_text(encoding='utf-8')+'</style>',unsafe_allow_html=True)
df=baca_data()
with st.sidebar:
    logo_b64=__import__("base64").b64encode((Path(__file__).parent/"aset/logo_mobil.png").read_bytes()).decode()
    st.markdown(f'<div class="side-brand"><img class="side-car-logo" src="data:image/png;base64,{logo_b64}" alt="Logo mobil"><div><div class="eyebrow">PANDUAN HARGA KENDARAAN</div><div class="brandmark">Di Balik Harga<br>Mobil Bekas</div></div></div>',unsafe_allow_html=True)
    st.markdown('<div class="side-label">NAVIGASI</div>',unsafe_allow_html=True)
    if 'halaman_aktif' not in st.session_state: st.session_state.halaman_aktif='Beranda'
    for nama,ikon in [('Beranda',':material/home:'),('Eksplorasi Harga',':material/bar_chart:'),('Estimasi & Pencarian',':material/directions_car:'),('Tentang Analisis',':material/info:')]:
        if st.button(nama,icon=ikon,key='nav_'+nama,type='primary' if st.session_state.halaman_aktif==nama else 'secondary',width='stretch'):
            st.session_state.halaman_aktif=nama
            st.rerun()
    halaman=st.session_state.halaman_aktif
    st.markdown('<div class="side-rule"></div><div class="side-label">SUMBER DATA</div><div class="side-source">Carmudi</div><div class="side-note">Data penawaran, bukan harga transaksi.</div><div class="side-rule team-rule"></div><div class="side-label team-label">KELOMPOK 10</div><div class="side-source">Pengantar Sains Data</div><div class="side-note">IPB University · Proyek UAS</div>',unsafe_allow_html=True)
    st.markdown('<div class="members-spacer"></div>',unsafe_allow_html=True)
    with st.expander('Anggota Kelompok',expanded=False):
        for nama,nim in [('Chelsya Putri Ashari','M0401241039'),('Nabila Yola Zahrani','M0401241045'),('Rahel Joycelyn Hutagalung','M0401241050'),('Nur Annisa Hartanti Putri','M0401241051'),('Thoriq Ar Ridfi','M0401241057'),('Naa’ila Nur Musyaffa','M0401241097')]:
            st.markdown(f'<div class="member">{nama}<small>{nim}</small></div>',unsafe_allow_html=True)
if halaman=='Beranda': pasar.tampilkan(df)
elif halaman=='Eksplorasi Harga':
    st.markdown('<div class="page-heading"><div class="eyebrow">02 / EKSPLORASI HARGA</div><h1>Eksplorasi Harga Mobil</h1></div>',unsafe_allow_html=True)
    st.caption('Perbedaan harga berdasarkan merek dan spesifikasi kendaraan.')
    menu=st.segmented_control('Pilih perbandingan',['Antar Merek','Spesifikasi','Kombinasi Spesifikasi','Analisis Statistik'],default='Antar Merek',label_visibility='collapsed') or 'Antar Merek'
    if menu=='Antar Merek': bivariat.merek(df)
    elif menu=='Spesifikasi': bivariat.spesifikasi(df)
    elif menu=='Kombinasi Spesifikasi': multivariat.gabungan(df)
    else: multivariat.korelasi(df)
elif halaman=='Estimasi & Pencarian': keputusan.tampilkan(df)
else:
    st.markdown('<div class="page-heading"><div class="eyebrow">04 / TENTANG ANALISIS</div><h1>Di Balik Estimasi.</h1></div>',unsafe_allow_html=True)
    st.caption('Pengolahan data, seleksi variabel, dan model regresi (supervised learning).')
    menu=st.segmented_control('Tahapan',['Persiapan data','Seleksi variabel','Evaluasi model'],default='Persiapan data',label_visibility='collapsed') or 'Persiapan data'
    if menu=='Persiapan data': persiapan.audit(df)
    elif menu=='Seleksi variabel': persiapan.seleksi()
    else: pemodelan.tampilkan()
