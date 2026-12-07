import base64
import streamlit as st
import plotly.express as px
from utilitas import angka,grafik,tabel,WARNA,BBM,TRANS,ROOT,hasil_model,NAMA

SEG=['< 100 juta','100–200 juta','200–400 juta','400 juta–1 miliar','>= 1 miliar']
def insight(judul,angka_besar,narasi):
    st.markdown(f'<div class="insight"><div class="insight-number">{angka_besar}</div><strong>{judul}</strong><p>{narasi}</p></div>',unsafe_allow_html=True)

def temuan(df):
    n=len(df); jumlah=df.segmen_harga.isin(SEG[1:3]).sum(); top=df.brand.value_counts(); med=df.groupby('brand').price_juta.median(); h=hasil_model(); mae=h['evaluasi_testing_tanpa_overlap']['MAE']/1e6
    cards=[
        ('01 · KISARAN HARGA', 'Rp100–400 juta', 'Hampir 8 dari 10 penawaran', f'{angka(jumlah)} dari {angka(n)} mobil ditawarkan di rentang ini. Banyak pilihan untuk dibandingkan.', 'price'),
        ('02 · MEREK', '1 dari 4', 'Penawaran berasal dari Toyota', f'Ada {angka(top.get("Toyota",0))} penawaran Toyota, terbanyak dalam data Carmudi.', 'brand'),
        ('03 · PERBANDINGAN', f'{angka(med["Bmw"]/med["Daihatsu"],1)} kali', 'Beda merek, beda harga', f'Harga tengah BMW Rp{angka(med["Bmw"])} juta, sedangkan Daihatsu Rp{angka(med["Daihatsu"])} juta. Tahun dan spesifikasi belum disamakan.', 'compare'),
        ('04 · JARAK TEMPUH', 'Kilometer tinggi', 'Harga cenderung lebih rendah', 'Mobil dengan jarak tempuh lebih tinggi cenderung ditawarkan lebih murah. Kilometer rendah bukan jaminan kondisi baik.', 'km'),
        ('05 · SPESIFIKASI', 'Bukan cuma merek', 'Mesin, velg dan tahun produksi', 'Ketiganya termasuk informasi penting bagi model prediksi, bukan bukti penyebab harga.', 'spec'),
        ('06 · ESTIMASI', f'Rp{angka(mae,1)} juta', 'Rata-rata selisih perkiraan', 'Selisihnya masih cukup besar. Gunakan sebagai gambaran awal, lalu bandingkan dengan mobil yang mirip.', 'estimate')]
    st.markdown('<div class="findings-grid">'+''.join(f'<article class="finding {style}"><small>{tag}</small><div class="finding-value">{value}</div><strong>{title}</strong><p>{body}</p></article>' for tag,value,title,body,style in cards)+'</div>',unsafe_allow_html=True)
    st.markdown('<div class="findings-note"><strong>Sebelum menentukan pilihan</strong> · Harga murah belum tentu jadi pilihan terbaik. Bandingkan mobil dengan spesifikasi yang mirip dan pastikan kondisinya sesuai dengan harga yang ditawarkan.<div class="result-note">Seluruh temuan dirangkum dari 1.460 penawaran mobil bekas di Carmudi. Proses analisis selengkapnya tersedia di menu Tentang Analisis.</div></div>',unsafe_allow_html=True)

def tampilkan(df):
    mode=st.segmented_control('Tampilan',['Gambaran pasar','Komposisi kendaraan','Jelajahi data','Temuan utama'],default='Gambaran pasar',label_visibility='collapsed') or 'Gambaran pasar'
    if mode=="Gambaran pasar":
        img=base64.b64encode((ROOT/'aset/hero_mobil.jpg').read_bytes()).decode()
        st.markdown(f'<section class="hero-mini"><img class="hero-photo" alt="Mobil" src="data:image/jpeg;base64,{img}"><div class="hero-copy"><div class="eyebrow">01 / GAMBARAN PASAR</div><h1>Di Balik Harga Mobil Bekas.</h1><p>Informasi pasar, perbandingan spesifikasi dan estimasi harga berdasarkan data Carmudi.</p></div></section>',unsafe_allow_html=True)
        with st.expander('Latar belakang dan tujuan proyek'):
            st.write('Mobil dengan merek yang sama dapat ditawarkan dengan harga berbeda karena usia, penggunaan dan spesifikasinya. Proyek ini mempelajari variasi harga penawaran mobil bekas dan mengembangkan model estimasi sebagai referensi awal bagi pembeli dan penjual. Data Carmudi bersifat statis dan tidak mencakup harga transaksi akhir maupun kondisi fisik kendaraan.')
    if mode=='Temuan utama':temuan(df);return
    def reset_filter():
        st.session_state.pasar_merek=[]
        st.session_state.pasar_bbm="Semua"
    with st.container(key="filter_pasar_horizontal"):
        kiri,tengah,kanan=st.columns([3,2,1],vertical_alignment="bottom")
        with kiri:
            merek=st.multiselect('Merek kendaraan',sorted(df.brand.unique()),placeholder='Semua merek',key='pasar_merek')
        with tengah:
            bbm=st.selectbox('Bahan bakar',['Semua']+list(BBM),format_func=lambda x:BBM.get(x,x),key='pasar_bbm')
        with kanan:
            st.button("Reset",key="pasar_reset",on_click=reset_filter,icon=":material/restart_alt:",width="stretch")
    d=df[df.brand.isin(merek)] if merek else df
    if bbm!='Semua':d=d[d.tipe_bahan_bakar==bbm]
    if d.empty:st.info('Tidak ada penawaran sesuai filter.');return
    if mode=='Jelajahi data':
        tabel(d,'pasar_tabel',340);st.download_button('Unduh data terfilter',d.to_csv(index=False).encode('utf-8-sig'),'carmudi_filter.csv','text/csv');return
    for c,k,v in zip(st.columns(4),['Penawaran','Merek','Harga tengah','Rata-rata harga'],[angka(len(d)),str(d.brand.nunique()),'Rp '+angka(d.price_juta.median())+' jt','Rp '+angka(d.price_juta.mean(),1)+' jt']):c.metric(k,v)
    a,b=st.columns(2)
    if mode=='Gambaran pasar':
        with a:
            t=d.brand.value_counts().rename_axis('Merek').reset_index(name='Jumlah');t['Merek']=t.Merek.replace({'Bmw':'BMW'});t.loc[t.index>=7,'Merek']='Merek lainnya';t=t.groupby('Merek',as_index=False).Jumlah.sum();fig=px.treemap(t,path=['Merek'],values='Jumlah',color='Merek',color_discrete_sequence=WARNA,title='Komposisi merek');fig.update_traces(textinfo='label+value');grafik(fig,'pasar_brand',205,True)
        with b:
            t=d.segmen_harga.value_counts().reindex(SEG).fillna(0).rename_axis('Rentang').reset_index(name='Jumlah');t.Rentang=['<100 jt','100–200 jt','200–400 jt','400 jt–1 M','≥1 M'];fig=px.bar(t,x='Jumlah',y='Rentang',orientation='h',text='Jumlah',title='Sebaran harga penawaran');fig.update_traces(marker_color=['#ED50C1' if x==t.Jumlah.max() else WARNA[0] for x in t.Jumlah],textposition='auto');fig.update_yaxes(autorange='reversed',title=None);grafik(fig,'pasar_seg',205,True)
        n=d.segmen_harga.isin(SEG[1:3]).sum();st.markdown(f'<div class="market-footer"><div class="summary-strip"><strong>{angka(n/len(d)*100,1)}%</strong> · {angka(n)} dari {angka(len(d))} penawaran berada di rentang Rp100–400 juta.</div><div class="result-note">Data Carmudi menunjukkan harga penawaran, bukan harga transaksi akhir atau seluruh pasar Indonesia.</div></div>',unsafe_allow_html=True)
    else:
        for col,field,label,mapping,key in [(a,'transmisi','Jenis transmisi',TRANS,'tr'),(b,'tipe_bahan_bakar','Jenis bahan bakar',BBM,'bb')]:
            with col:
                t=d[field].replace(mapping).value_counts().rename_axis('Jenis').reset_index(name='Jumlah');fig=px.pie(t,names='Jenis',values='Jumlah',hole=.55,color_discrete_sequence=WARNA,title=label);fig.update_traces(textinfo='label+percent',textposition='inside');fig.update_layout(showlegend=False);grafik(fig,'pasar_'+key,240,True)
                st.caption(f'{t.iloc[0].Jenis} paling banyak ditawarkan pada pilihan ini ({angka(t.iloc[0].Jumlah)} kendaraan).')
    if mode != 'Gambaran pasar':
        st.caption('Data Carmudi menunjukkan harga penawaran, bukan harga transaksi akhir.')
