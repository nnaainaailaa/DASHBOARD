from pathlib import Path
import pandas as pd
import streamlit as st
ROOT=Path(__file__).resolve().parent
WARNA=['#526E54','#B66F50','#B79B60','#273F34','#83978C']
BBM={'Petrol':'Bensin','Diesel':'Diesel','Hybrid':'Hibrida','Electric':'Listrik'}
TRANS={'Automatic':'Otomatis','Manual':'Manual'}
NAMA={'brand':'Merek','year':'Tahun produksi','mileage_km':'Jarak tempuh','transmisi':'Transmisi','tipe_bahan_bakar':'Bahan bakar','engine_cc_clean':'Kapasitas mesin','kapasitas_kursi':'Jumlah kursi','velg_depan_inci':'Ukuran velg depan','lebar_mm':'Lebar bodi','panjang_mm':'Panjang bodi','tinggi_mm':'Tinggi bodi','jarak_roda_mm':'Jarak roda','tangki_clean':'Kapasitas tangki','pintu':'Jumlah pintu','veld_belakang_inci':'Velg belakang'}
@st.cache_data
def baca_data(sheet='Data_EDA'):
    return pd.read_excel(ROOT/'Carmudi_Final_Dataset.xlsx',sheet_name=sheet)
@st.cache_data
def baca_laporan(nama,sheet):
    return pd.read_excel(ROOT/nama,sheet_name=sheet)
@st.cache_resource
def hasil_model():
    import joblib
    return joblib.load(ROOT/'hasil_pemodelan.joblib')
@st.cache_resource
def model():
    import joblib
    return joblib.load(ROOT/'model_terbaik.joblib')
def angka(x,desimal=0):
    return f'{x:,.{desimal}f}'.replace(',','_').replace('.',',').replace('_','.')
def rupiah_juta(x,desimal=0): return 'Rp '+angka(x/1e6,desimal)+' juta'
def grafik(fig,key,tinggi=255,pertahankan_judul=False):
    judul=fig.layout.title.text if pertahankan_judul else None
    fig.update_layout(template='plotly_white',height=tinggi,paper_bgcolor='#FFFDF8',plot_bgcolor='#FFFDF8',font=dict(color='#29372F',size=11),margin=dict(l=16,r=20,t=48 if judul else 20,b=36),legend=dict(orientation='h',y=-.23),legend_title_text='',title=dict(text=judul,x=.04,font=dict(size=14)) if judul else None)
    fig.update_xaxes(gridcolor='#E8E3D8',automargin=True)
    fig.update_yaxes(gridcolor='#E8E3D8',automargin=True)
    st.plotly_chart(fig,theme=None,width='stretch',key=key,config={'displayModeBar':False,'locale':'id'})
def tabel(df,key=None,tinggi=240):
    cols=['brand','model_clean','year','price_juta','mileage_km','transmisi','tipe_bahan_bakar']
    t=df[cols].copy();t['transmisi']=t.transmisi.replace(TRANS);t['tipe_bahan_bakar']=t.tipe_bahan_bakar.replace(BBM)
    t=t.rename(columns={**NAMA,'model_clean':'Model','price_juta':'Harga (juta Rp)','mileage_km':'Jarak tempuh (km)'})
    st.dataframe(t,hide_index=True,width='stretch',height=tinggi,key=key)
def grup(df,col):
    return df.groupby(col,observed=True).price_juta.agg(harga='median',jumlah='size').reset_index()
