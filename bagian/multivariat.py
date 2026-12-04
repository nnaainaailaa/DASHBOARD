import pandas as pd
import numpy as np
import streamlit as st
import plotly.express as px
from utilitas import grafik,grup,angka,WARNA,BBM,TRANS,NAMA

def gabungan(df):
    mode=st.radio('Jenis perbandingan',['Antar merek','Kapasitas mesin dan transmisi','Jenis penjual'],horizontal=True,key='multi_mode')
    a,b,c=st.columns(3);m=a.multiselect('Merek (kosong = semua)',sorted(df.brand.unique()),default=df.brand.value_counts().head(5).index.tolist(),key='multi_brand');f=b.selectbox('Bahan bakar',['Semua']+list(BBM),format_func=lambda x:BBM.get(x,x),key='multi_fuel');tr=c.selectbox('Transmisi',['Semua']+list(TRANS),format_func=lambda x:TRANS.get(x,x),key='multi_trans')
    lo,hi=int(df.year.min()),int(df.year.max());tahun=st.slider('Rentang tahun produksi',lo,hi,(lo,hi),key='multi_year');d=df[df.year.between(*tahun)].copy()
    if m:d=d[d.brand.isin(m)]
    if f!='Semua':d=d[d.tipe_bahan_bakar==f]
    if tr!='Semua':d=d[d.transmisi==tr]
    if d.empty:st.info('Tidak ada data yang cocok. Perluas filter.');return
    d['Kapasitas mesin']=pd.cut(d.engine_cc_clean,[0,1500,2000,float('inf')],labels=['≤1.500 cc','1.501–2.000 cc','>2.000 cc']).astype(object);d.loc[d.tipe_bahan_bakar.eq('Electric'),'Kapasitas mesin']='Listrik';d['Transmisi']=d.transmisi.replace(TRANS);d['Penjual']=d.seller_type.replace({'Dealer':'Dealer','Private':'Perorangan'})
    if mode=='Antar merek':
        t=d.groupby('brand').agg(Harga=('price_juta','median'),Jumlah=('price_juta','size'),Tahun=('year','median'),KM=('mileage_km','median')).reset_index().sort_values('Harga');a,b=st.columns(2)
        with a:st.subheader('Harga tengah per merek');grafik(px.bar(t,x='Harga',y='brand',orientation='h',hover_data=['Jumlah'],labels={'Harga':'Harga (juta Rp)','brand':'Merek'},color_discrete_sequence=WARNA),'multi_brand_chart',245)
        with b:st.subheader('Bandingkan spesifikasi');st.dataframe(t.rename(columns={'brand':'Merek','Harga':'Harga (juta Rp)','Jumlah':'Penawaran','Tahun':'Tahun tengah','KM':'Km tengah'}),hide_index=True,height=245,width='stretch')
    else:
        field='Transmisi' if mode=='Kapasitas mesin dan transmisi' else 'Penjual';t=d.groupby(['Kapasitas mesin',field],observed=True).price_juta.agg(Harga='median',Jumlah='size').reset_index();st.subheader('Harga tengah berdasarkan kombinasi spesifikasi');grafik(px.bar(t,x='Kapasitas mesin',y='Harga',color=field,barmode='group',hover_data=['Jumlah'],labels={'Harga':'Harga (juta Rp)'},color_discrete_sequence=WARNA),'multi_group',260)
    st.caption(f'{angka(len(d))} penawaran sesuai filter. Kelompok dengan sedikit data kurang representatif; kelas mesin bukan klasifikasi bodi atau kualitas mobil.')

def korelasi(df):
    d=df.loc[~df.flag_dimensi.astype(bool)].copy(); cols=[c for c in NAMA if c in d and pd.api.types.is_numeric_dtype(d[c])];c=d[cols].corrwith(d.price_juta,method='spearman').dropna();t=c.rename('Korelasi').rename_axis('Variabel').reset_index();t.Variabel=t.Variabel.replace(NAMA);t['Arah']=np.where(t.Korelasi>=0,'Searah','Berlawanan');t=t.sort_values('Korelasi');a,b=st.columns([1.3,1]);
    with a:
        st.subheader('Karakteristik yang berkaitan dengan harga');grafik(px.bar(t,x='Korelasi',y='Variabel',color='Arah',orientation='h',range_x=[-1,1],color_discrete_map={'Searah':WARNA[0],'Berlawanan':WARNA[1]}),'corr_bar',310)
    with b:
        st.subheader('Cara membaca');st.write('Batang ke kanan: harga cenderung lebih tinggi ketika nilai karakteristik meningkat. Batang ke kiri: kecenderungannya berlawanan.');st.caption('Korelasi Spearman mengukur hubungan monoton, bukan sebab-akibat atau pentingnya fitur bagi model. Tiga kandidat anomali dimensi dikecualikan.');
    with st.expander('Matriks korelasi lengkap'):
        mat=d[cols+['price_juta']].corr(method='spearman').rename(index={**NAMA,'price_juta':'Harga'},columns={**NAMA,'price_juta':'Harga'});grafik(px.imshow(mat,zmin=-1,zmax=1,color_continuous_scale='RdBu',text_auto='.2f'),'corr_matrix',420)
