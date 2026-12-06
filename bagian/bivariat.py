import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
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
    fig=px.bar(t,x='median',y='brand',orientation='h',text='median',hover_data=['size'],labels={'median':'Harga tengah (juta Rp)','brand':'Merek','size':'Penawaran'});fig.update_traces(marker_color=['#ED50C1' if k==m2 else '#1455E9' if k==m1 else '#59A9DF' for k in t.brand],texttemplate='%{x:,.1f}',textposition='auto');grafik(fig,'adu_chart',250)
    st.caption(f'{m1}: {int(x["size"])} penawaran · {m2}: {int(y["size"])} penawaran. Perbandingan belum menyamakan tahun atau spesifikasi.')
    d=df[df.brand.isin([m1,m2])].copy()
    st.markdown('**Rentang harga antar merek**')
    fig, ringkasan = rentang_harga(d, [m1,m2])
    grafik(fig,'biv_range',230)
    st.caption('Garis menunjukkan rentang tengah 50% harga; titik menunjukkan harga tengah.')
    with st.expander('Rincian harga, transmisi dan bahan bakar'):
        for nama,lo,med,hi,n in ringkasan:
            st.caption(f'{nama}: Rp {angka(lo,1)}–{angka(hi,1)} juta · harga tengah Rp {angka(med,1)} juta · {n} penawaran.')
        d['Transmisi']=d.transmisi.replace(TRANS);d['Bahan bakar']=d.tipe_bahan_bakar.replace(BBM)
        mode=st.selectbox('Bandingkan menurut',['Transmisi','Bahan bakar'],key='biv_mode');bar(d,mode,'biv_kat')

def rentang_harga(d, merek):
    fig=go.Figure(); ringkasan=[]
    for i,nama in enumerate(dict.fromkeys(merek)):
        harga=d.loc[d.brand.eq(nama),'price_juta'].dropna()
        if harga.empty: continue
        lo,med,hi=map(float,harga.quantile([.25,.5,.75]))
        warna=['#1455E9','#ED50C1'][i%2]
        ringkasan.append((nama,lo,med,hi,len(harga)))
        fig.add_trace(go.Scatter(x=[lo,hi],y=[nama,nama],mode='lines',line=dict(color=warna,width=13),opacity=.38,hoverinfo='skip',showlegend=False))
        fig.add_trace(go.Scatter(x=[med],y=[nama],mode='markers+text',marker=dict(color=warna,size=13),text=[f'Rp {angka(med,1)} jt'],textposition='top center',cliponaxis=False,customdata=[[lo,hi,len(harga)]],hovertemplate='%{y}<br>Harga tengah: %{x:.1f} juta<br>Rentang: %{customdata[0]:.1f}–%{customdata[1]:.1f} juta<br>Penawaran: %{customdata[2]}<extra></extra>',showlegend=False))
    fig.update_xaxes(title='Harga (juta Rp)',range=[0,max((r[3] for r in ringkasan),default=1)*1.12 or 1])
    fig.update_yaxes(title=None,categoryorder='array',categoryarray=list(reversed(list(dict.fromkeys(merek)))),range=[-.55,max(len(ringkasan)-1,0)+.65],showgrid=False)
    return fig,ringkasan

def spesifikasi(df):
    a,b,c=st.columns(3);m=a.selectbox('Merek',['Semua']+sorted(df.brand.unique()),key='spek_m'); f=b.selectbox('Bahan bakar',['Semua']+list(BBM),format_func=lambda x:BBM.get(x,x),key='spek_f');d=df.copy()
    pilihan=c.selectbox('Bandingkan berdasarkan',['Jarak tempuh','Kapasitas mesin','Tahun produksi','Transmisi','Bahan bakar'],key='spek_pilihan_dropdown')
    if m!='Semua':d=d[d.brand==m]
    if f!='Semua':d=d[d.tipe_bahan_bakar==f]
    if d.empty:st.info('Tidak ada data sesuai filter.');return
    d['Kelompok km']=pd.cut(d.mileage_km,[-1,25000,50000,100000,float('inf')],labels=['≤25 rb','25–50 rb','50–100 rb','>100 rb']);e=d[d.engine_cc_clean.gt(0)].copy();e['Kelompok mesin']=pd.cut(e.engine_cc_clean,[0,1200,1500,2000,3000,float('inf')],labels=['≤1.200','1.201–1.500','1.501–2.000','2.001–3.000','>3.000'])
    d['Transmisi']=d.transmisi.replace(TRANS);d['Bahan bakar']=d.tipe_bahan_bakar.replace(BBM)
    sub,field={'Jarak tempuh':(d,'Kelompok km'),'Kapasitas mesin':(e,'Kelompok mesin'),'Tahun produksi':(d,'year'),'Transmisi':(d,'Transmisi'),'Bahan bakar':(d,'Bahan bakar')}[pilihan]
    t=grup(sub,field)
    if t.empty:st.info('Tidak ada data sesuai pilihan.');return
    a,b=st.columns([1.6,1])
    with a:
        fig=px.bar(t,x=field,y='harga',text='harga',hover_data=['jumlah'],labels={'harga':'Harga tengah (juta Rp)','jumlah':'Jumlah penawaran',field:''},color_discrete_sequence=WARNA);fig.update_traces(texttemplate='%{y:,.0f}',textposition='auto');grafik(fig,'spek_pilihan_chart',245)
    with b:
        st.markdown('**Ringkasan Harga**')
        tinggi=t.loc[t.harga.idxmax()]; rendah=t.loc[t.harga.idxmin()]
        if len(t)>1:
            st.metric('Selisih harga tengah','Rp '+angka(tinggi.harga-rendah.harga,1)+' jt')
            st.write(f'{tinggi[field]}: Rp {angka(tinggi.harga,1)} juta ({angka(tinggi.jumlah)} penawaran).')
            st.write(f'{rendah[field]}: Rp {angka(rendah.harga,1)} juta ({angka(rendah.jumlah)} penawaran).')
            if pilihan=='Jarak tempuh':
                st.caption('Bandingkan juga tahun dan merek mobil; kilometer saja belum cukup untuk menilai harga.')
        else:
            st.metric('Harga tengah','Rp '+angka(tinggi.harga,1)+' jt')
            st.caption(f'{angka(tinggi.jumlah)} penawaran dalam pilihan ini.')
    st.caption('Harga tengah tiap kelompok belum memperhitungkan perbedaan spesifikasi lain.' + (' Mobil listrik tidak disertakan.' if pilihan=='Kapasitas mesin' else ''))
    with st.expander('Tabel perbandingan dan detail statistik'):
        st.dataframe(t.rename(columns={field:pilihan,'harga':'Harga tengah (juta Rp)','jumlah':'Penawaran'}),hide_index=True,height=210,width='stretch')
        field=st.radio('Karakteristik',['mileage_km','engine_cc_clean'],format_func=lambda x:'Jarak tempuh' if x=='mileage_km' else 'Kapasitas mesin',horizontal=True,key='spek_detail');q=d.dropna(subset=[field]);grafik(px.scatter(q,x=field,y='price_juta',log_y=True,opacity=.5,labels={field:'Jarak tempuh (km)' if field=='mileage_km' else 'Kapasitas mesin (cc)','price_juta':'Harga (juta Rp, skala log)'},color_discrete_sequence=WARNA),'spek_scatter',300);st.caption('Korelasi Spearman: '+angka(q[field].corr(q.price_juta,method='spearman'),2)+'. Hubungan tidak membuktikan sebab-akibat.')
