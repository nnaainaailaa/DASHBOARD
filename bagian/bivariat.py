import pandas as pd
import streamlit as st
import plotly.express as px
from utilitas import WARNA,BBM,TRANS,angka,grafik,grup

def bar(d,col,key):
    t=grup(d,col).sort_values('harga')
    if t.empty:st.info('Tidak ada data sesuai filter.');return
    fig=px.bar(t,x='harga',y=col,orientation='h',text='harga',hover_data={'jumlah':True},labels={'harga':'Harga tengah (juta Rp)','jumlah':'Jumlah penawaran',col:''},color_discrete_sequence=WARNA)
    fig.update_traces(texttemplate='Rp %{x:,.0f} jt',textposition='auto');grafik(fig,key)
    st.caption(f'{t.iloc[-1][col]} memiliki harga tengah tertinggi pada pilihan ini (Rp {angka(t.iloc[-1].harga)} juta; {t.iloc[-1].jumlah} penawaran).')

def merek(df):
    brands=sorted(df.brand.unique()); a,b=st.columns(2)
    m1=a.selectbox('Merek pertama',brands,index=brands.index('Toyota'),key='adu_m1');m2=b.selectbox('Merek kedua',brands,index=brands.index('Honda'),key='adu_m2')
    q=df.groupby('brand').price_juta.agg(['median','size']); x,y=q.loc[m1],q.loc[m2]
    a,b,c=st.columns(3)
    a.metric(m1,'Rp '+angka(x['median'],1)+' jt');b.metric(m2,'Rp '+angka(y['median'],1)+' jt');c.metric('Selisih harga tengah','Rp '+angka(abs(x['median']-y['median']),1)+' jt')
    t=q.loc[list(dict.fromkeys([m1,m2]+df.brand.value_counts().head(6).index.tolist()))].reset_index().sort_values('median')
    fig=px.bar(t,x='median',y='brand',orientation='h',text='median',hover_data=['size'],labels={'median':'Harga tengah (juta Rp)','brand':'Merek','size':'Penawaran'});fig.update_traces(marker_color=['#B66F50' if k==m2 else '#526E54' if k==m1 else '#A9B5A4' for k in t.brand],texttemplate='%{x:,.1f}',textposition='auto');grafik(fig,'adu_chart',250)
    st.caption(f'{m1}: {int(x["size"])} penawaran · {m2}: {int(y["size"])} penawaran. Perbandingan belum menyamakan tahun atau spesifikasi.')
    with st.expander('Distribusi harga dan perbandingan transmisi / bahan bakar'):
        d=df[df.brand.isin([m1,m2])].copy();d['Transmisi']=d.transmisi.replace(TRANS);d['Bahan bakar']=d.tipe_bahan_bakar.replace(BBM);mode=st.selectbox('Bandingkan menurut',['Transmisi','Bahan bakar'],key='biv_mode');bar(d,mode,'biv_kat');grafik(px.box(d,x='brand',y='price_juta',log_y=True,labels={'brand':'Merek','price_juta':'Harga (juta Rp, skala log)'},color_discrete_sequence=WARNA),'biv_box',260)

def spesifikasi(df):
    a,b=st.columns(2);m=a.selectbox('Merek',['Semua']+sorted(df.brand.unique()),key='spek_m'); f=b.selectbox('Bahan bakar',['Semua']+list(BBM),format_func=lambda x:BBM.get(x,x),key='spek_f');d=df.copy()
    if m!='Semua':d=d[d.brand==m]
    if f!='Semua':d=d[d.tipe_bahan_bakar==f]
    if d.empty:st.info('Tidak ada data sesuai filter.');return
    d['Kelompok km']=pd.cut(d.mileage_km,[-1,25000,50000,100000,float('inf')],labels=['≤25 rb','25–50 rb','50–100 rb','>100 rb']);e=d[d.engine_cc_clean.gt(0)].copy();e['Kelompok mesin']=pd.cut(e.engine_cc_clean,[0,1200,1500,2000,3000,float('inf')],labels=['≤1.200','1.201–1.500','1.501–2.000','2.001–3.000','>3.000'])
    d['Transmisi']=d.transmisi.replace(TRANS);d['Bahan bakar']=d.tipe_bahan_bakar.replace(BBM)
    pilihan=st.segmented_control('Karakteristik',['Jarak tempuh','Kapasitas mesin','Tahun produksi','Transmisi','Bahan bakar'],default='Jarak tempuh',key='spek_pilihan') or 'Jarak tempuh'
    sub,field={'Jarak tempuh':(d,'Kelompok km'),'Kapasitas mesin':(e,'Kelompok mesin'),'Tahun produksi':(d,'year'),'Transmisi':(d,'Transmisi'),'Bahan bakar':(d,'Bahan bakar')}[pilihan]
    t=grup(sub,field)
    if t.empty:st.info('Tidak ada data sesuai pilihan.');return
    a,b=st.columns([1.6,1])
    with a:
        fig=px.bar(t,x=field,y='harga',text='harga',hover_data=['jumlah'],labels={'harga':'Harga tengah (juta Rp)','jumlah':'Jumlah penawaran',field:''},color_discrete_sequence=WARNA);fig.update_traces(texttemplate='%{y:,.0f}',textposition='auto');grafik(fig,'spek_pilihan_chart',250)
    with b:
        st.markdown('**Ringkasan perbandingan**');st.dataframe(t.rename(columns={field:pilihan,'harga':'Harga tengah (juta Rp)','jumlah':'Penawaran'}),hide_index=True,height=210,width='stretch')
    st.caption('Perbedaan harga juga berkaitan dengan merek, tahun, dan spesifikasi lain. Mobil listrik tidak masuk grafik kapasitas mesin.')
    with st.expander('Detail statistik: titik kendaraan dan korelasi Spearman'):
        field=st.radio('Karakteristik',['mileage_km','engine_cc_clean'],format_func=lambda x:'Jarak tempuh' if x=='mileage_km' else 'Kapasitas mesin',horizontal=True,key='spek_detail');q=d.dropna(subset=[field]);grafik(px.scatter(q,x=field,y='price_juta',log_y=True,opacity=.5,labels={field:'Jarak tempuh (km)' if field=='mileage_km' else 'Kapasitas mesin (cc)','price_juta':'Harga (juta Rp, skala log)'},color_discrete_sequence=WARNA),'spek_scatter',300);st.caption('Korelasi Spearman: '+angka(q[field].corr(q.price_juta,method='spearman'),2)+'. Hubungan tidak membuktikan sebab-akibat.')
