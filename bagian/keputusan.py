import numpy as np
import pandas as pd
import streamlit as st
import plotly.express as px
from utilitas import BBM,TRANS,WARNA,angka,rupiah_juta,tabel,grafik,model,hasil_model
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
        st.subheader('Spesifikasi mobil');brands=sorted(df.brand.unique());m=st.selectbox('Merek',brands,index=brands.index('Toyota') if 'Toyota' in brands else 0,key='est_m');d=df[df.brand.eq(m)];fuels=sorted(d.tipe_bahan_bakar.unique());c1,c2=st.columns(2);f=c1.selectbox('Bahan bakar',fuels,format_func=lambda x:BBM.get(x,x),key='est_f');q=d[d.tipe_bahan_bakar.eq(f)];tr=c2.selectbox('Transmisi',sorted(q.transmisi.unique()),format_func=lambda x:TRANS.get(x,x),key='est_tr');q=q[q.transmisi.eq(tr)];c1,c2=st.columns(2);y=c1.number_input('Tahun produksi',int(df.year.min()),int(df.year.max()),int(q.year.median()),key='est_y');km=c2.number_input('Jarak tempuh (km)',0,int(df.mileage_km.max()),int(q.mileage_km.median()),step=1000,key='est_km');c1,c2,c3=st.columns(3);ccs=sorted(q.engine_cc_clean.dropna().unique().tolist()) or [0];cc=0 if f=='Electric' else c1.selectbox('Mesin (cc)',ccs,key='est_cc');
        if f=='Electric':c1.caption('Mesin cc tidak berlaku')
        kursi=c2.selectbox('Jumlah kursi',sorted(q.kapasitas_kursi.unique()),key='est_kursi');velg=c3.selectbox('Velg (inci)',sorted(q.velg_depan_inci.unique()),key='est_velg');st.caption('Pilihan berasal dari data merek dan bahan bakar terpilih. Pastikan spesifikasi sesuai mobil Anda.')
    ref=dict(zip(FITUR,[m,y,km,tr,f,cc,kursi,velg]));
    with b:
        st.subheader('Perkiraan harga penawaran')
        try: harga=float(model().predict(pd.DataFrame([ref])[FITUR])[0]);
        except Exception:st.error('Model tidak dapat dimuat atau digunakan. Hubungi tim pemodelan.');return
        if not np.isfinite(harga) or harga<=0:st.warning('Model tidak menghasilkan harga yang layak ditampilkan.');return
        st.metric('Perkiraan harga',rupiah_juta(harga));p=cari_pembanding(df,ref);st.caption(f"Rata-rata selisih perkiraan pada 244 data uji awal: {rupiah_juta(hasil_model()['evaluasi_testing_tanpa_overlap']['MAE'],1)}. Bukan batas kesalahan untuk mobil ini.")
        if len(p)>=5:
            lo,hi=p.price_juta.quantile([.25,.75]);st.write(f'50% tengah harga {len(p)} kendaraan pembanding: **Rp {angka(lo)}–{angka(hi)} juta**.');st.caption('Kisaran pembanding bukan interval prediksi. Kemiripan dihitung dari spesifikasi, tidak dari harga.')
        else:st.info('Data pembanding terlalu sedikit untuk menyimpulkan kisaran harga.')
        st.caption('Gunakan sebagai acuan awal. Kondisi fisik, riwayat servis, dan negosiasi belum diperhitungkan. Validasi model belum final.')
        with st.expander('Lihat kendaraan pembanding'):tabel(p,'est_pb',200)

def tab_anggaran(df):
    a,b,c=st.columns([1.4,1,1]);maxi=int(np.ceil(df.price_juta.max()));lo,hi=a.slider('Anggaran (juta Rp)',0,maxi,(min(150,maxi),min(250,maxi)),key='budget');m=b.selectbox('Merek',['Semua']+sorted(df.brand.unique()),key='budget_brand');urut=c.selectbox('Urutan',['Harga terendah','Tahun terbaru','Km terendah'],key='budget_sort');d=df[df.price_juta.between(lo,hi)]
    if m!='Semua':d=d[d.brand.eq(m)]
    with st.expander('Filter tambahan'):
        a,b=st.columns(2);f=a.multiselect('Bahan bakar',list(BBM),format_func=lambda x:BBM[x],key='budget_f');t=b.multiselect('Transmisi',list(TRANS),format_func=lambda x:TRANS[x],key='budget_t');
        if f:d=d[d.tipe_bahan_bakar.isin(f)]
        if t:d=d[d.transmisi.isin(t)]
    if d.empty:st.info('Tidak ada penawaran sesuai filter.');return
    a,b=st.columns(2);a.metric('Penawaran sesuai pilihan',angka(len(d)));b.metric('Harga tengah','Rp '+angka(d.price_juta.median())+' juta');k,asc={'Harga terendah':('price_juta',True),'Tahun terbaru':('year',False),'Km terendah':('mileage_km',True)}[urut];tabel(d.sort_values(k,ascending=asc),'budget_table',265);st.caption('Data historis; ketersediaan kendaraan saat ini tidak diketahui.')

def cek_harga(df):
    a,b,c=st.columns(3);m=a.selectbox('Merek',sorted(df.brand.unique()),key='cek_m');d=df[df.brand.eq(m)];nama=b.selectbox('Model kendaraan',sorted(d.model_clean.unique()),key='cek_model');d=d[d.model_clean.eq(nama)];harga=c.number_input('Harga penjual (juta Rp)',min_value=1.,value=float(d.price_juta.median()),step=5.,key='cek_harga');a,b=st.columns(2);tahun=a.selectbox('Tahun produksi',sorted(d.year.unique(),reverse=True),key='cek_year');km=b.number_input('Jarak tempuh (km)',0,int(df.mileage_km.max()),int(d.mileage_km.median()),step=5000,key='cek_km');d=d[d.year.between(tahun-2,tahun+2)&d.mileage_km.between(max(0,km-30000),km+30000)];
    if len(d)<5:st.info(f'Hanya {len(d)} pembanding pada rentang tahun ±2 dan jarak tempuh ±30.000 km. Data belum cukup untuk klasifikasi.');tabel(d,'cek_table',160);return
    lo,med,hi=d.price_juta.quantile([.25,.5,.75]);a,b,c=st.columns(3);a.metric('Harga penjual',f'Rp {angka(harga)} jt');b.metric('Harga tengah pembanding',f'Rp {angka(med)} jt');c.metric('Jumlah pembanding',angka(len(d)));status='Di bawah kisaran tengah' if harga<lo else 'Di atas kisaran tengah' if harga>hi else 'Dalam kisaran tengah';st.write(f'**{status}** · 50% tengah penawaran pembanding: Rp {angka(lo)}–{angka(hi)} juta.');import plotly.graph_objects as go
    batas=max(float(d.price_juta.max()),harga,hi)*1.1;fig=go.Figure(go.Indicator(mode='gauge+number',value=harga,number={'prefix':'Rp ','suffix':' jt'},gauge={'shape':'bullet','axis':{'range':[0,batas]},'bar':{'color':'#172820','thickness':.24},'steps':[{'range':[0,lo],'color':'#A8BCA2'},{'range':[lo,hi],'color':'#D5BB83'},{'range':[hi,batas],'color':'#D99C86'}],'threshold':{'value':med,'line':{'color':'#526E54','width':3},'thickness':.8}}));grafik(fig,'cek_meter',140)
    st.caption('Hijau: di bawah kuartil pertama; emas: 50% tengah; terakota: di atas kuartil ketiga. Bukan penilaian kualitas atau kewajaran harga.');
    with st.expander('Lihat kendaraan pembanding'):tabel(d,'cek_table',200)

def temuan(df):
    a,b=st.columns(2)
    with a:st.subheader('Untuk pembeli');st.write('Tentukan anggaran, bandingkan spesifikasi dan harga beberapa kendaraan, lalu periksa kondisi fisik dan dokumen kendaraan.')
    with b:st.subheader('Untuk penjual');st.write('Gunakan penawaran mobil serupa sebagai referensi awal. Sesuaikan dengan kondisi, riwayat servis, serta kelengkapan kendaraan.')
    st.markdown('**Kesimpulan.** Harga penawaran perlu dibandingkan dengan kendaraan yang memiliki merek, usia, jarak tempuh dan spesifikasi serupa. Model prediksi membantu sebagai acuan awal, bukan pengganti pemeriksaan kendaraan.')
    st.info('Data Carmudi merupakan penawaran, bukan transaksi. Estimasi tidak menggantikan inspeksi kendaraan dan penilaian harga profesional.')

def tampilkan(df):
    st.markdown('<div class="eyebrow">03 / ESTIMASI & PENCARIAN</div>',unsafe_allow_html=True);st.title('Cek Harga Mobil.');st.caption('Estimasi harga penawaran, pencarian sesuai anggaran dan perbandingan dengan kendaraan sejenis.');menu=st.segmented_control('Pilih fitur',['Estimasi harga','Cari sesuai anggaran','Cek harga penjual','Rekomendasi'],default='Estimasi harga',label_visibility='collapsed') or 'Estimasi harga';{'Estimasi harga':tab_estimasi,'Cari sesuai anggaran':tab_anggaran,'Cek harga penjual':cek_harga,'Rekomendasi':temuan}[menu](df)
