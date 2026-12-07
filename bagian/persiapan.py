import streamlit as st
import plotly.express as px
from utilitas import baca_laporan,baca_data,angka,grafik,NAMA,WARNA

def audit(df):
    st.subheader('Dari data awal ke data siap analisis')
    for c,k,v in zip(st.columns(4),['Penawaran','Variabel awal → akhir','Mobil listrik','Dimensi ditandai'],[angka(len(df)),'18 → 25',angka(df.tipe_bahan_bakar.eq('Electric').sum()),angka(df.flag_dimensi.sum())]):c.metric(k,v)
    a,b=st.columns(2)
    with a:
        st.markdown('**Proses pengolahan**');st.write('1. Pemeriksaan kualitas data\n2. Penyesuaian mesin dan tangki mobil listrik\n3. Penandaan anomali dimensi\n4. Pembentukan variabel tambahan dan seleksi awal')
    with b:
        st.markdown('**Pembagian untuk pemodelan**');n=len(baca_data('Training'));m=len(baca_data('Testing'));st.progress(n/(n+m));st.write(f'{angka(n)} data pelatihan ({angka(100*n/(n+m),1)}%) · {angka(m)} data pengujian ({angka(100*m/(n+m),1)}%)');st.caption('Pembagian 80:20 berdasarkan kelompok delapan prediktor, tanpa kelompok yang sama di kedua bagian. Seluruh observasi dipertahankan.')
    with st.expander('Detail audit dan hasil pemeriksaan'):
        import pandas as pd
        from utilitas import ROOT
        nama=st.selectbox('Laporan',pd.ExcelFile(ROOT/'Hasil_Audit_Carmudi.xlsx').sheet_names,key='audit_laporan');st.dataframe(baca_laporan('Hasil_Audit_Carmudi.xlsx',nama),height=250,width='stretch')

def seleksi():
    st.subheader('Delapan informasi yang digunakan untuk memperkirakan harga')
    st.write('Merek · Tahun produksi · Jarak tempuh · Transmisi · Bahan bakar · Kapasitas mesin · Jumlah kursi · Velg depan')
    st.caption('Velg belakang tidak dipakai untuk mengurangi redundansi. Turunan harga tidak menjadi prediktor agar jawaban tidak bocor ke model.')
    a,b=st.columns([1.3,1]);h=baca_laporan('Hasil_Feature_Selection.xlsx','Seleksi_Numerik').copy();h['Variabel']=h.variabel.replace(NAMA);h['Arah']=h.korelasi.map(lambda x:'Searah' if x>=0 else 'Berlawanan')
    with a:grafik(px.bar(h.sort_values('korelasi'),x='korelasi',y='Variabel',color='Arah',orientation='h',labels={'korelasi':'Korelasi Spearman'},color_discrete_sequence=WARNA),'seleksi',300)
    with b:
        st.write('Seleksi awal mempertimbangkan hubungan dengan harga, redundansi, dan relevansi. Korelasi bukan ukuran sebab-akibat. Delapan fitur ditetapkan dari eksplorasi awal seluruh data, bukan seleksi ulang pada setiap fold; hasil uji belum sepenuhnya independen dari tahap seleksi awal.');
        with st.expander('Tabel seleksi lengkap'):
            nama=st.selectbox('Laporan',['Seleksi_Numerik','Seleksi_Kategorik','Korelasi_Prediktor'],key='seleksi_laporan');st.dataframe(baca_laporan('Hasil_Feature_Selection.xlsx',nama),height=220,width='stretch')
