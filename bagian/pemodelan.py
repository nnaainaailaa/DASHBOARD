import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from utilitas import hasil_model,angka,rupiah_juta,grafik,NAMA,WARNA

def tampilkan():
    h=hasil_model();d=h['diagnostik'];ev=h['evaluasi_testing_tanpa_overlap']
    for c,k,v in zip(st.columns(2),['Model terpilih','Rata-rata selisih perkiraan awal'],[h['model_terbaik'],rupiah_juta(ev['MAE'],1)]):c.metric(k,v)
    st.warning(f"Evaluasi awal: {d['testing_overlap_training']} dari {d['jumlah_testing']} baris uji identik dengan data latih. Angka utama dihitung dari 244 baris lainnya. Model masih perlu validasi ulang.")
    st.caption('Random Forest memiliki MAE validasi silang terendah di antara tiga metode. Kesalahan masih cukup besar; estimasi hanya sebagai referensi awal.')
    cv=h['cv'].copy();cv['MAE (juta Rp)']=cv['CV MAE']/1e6
    imp=h['feature_importance'].copy();imp.Fitur=imp.Fitur.replace(NAMA);imp['Penurunan skor (juta Rp)']=imp['Penurunan Skor']/1e6
    grafik(px.bar(imp.sort_values('Penurunan Skor').tail(5),x='Penurunan skor (juta Rp)',y='Fitur',orientation='h',color_discrete_sequence=WARNA,title='Lima variabel penting dalam prediksi'),'model_imp',220,True)
    st.caption('Kepentingan fitur dari evaluasi awal, bukan pengaruh sebab-akibat.')
    with st.expander('Perbandingan tiga metode dan kepentingan seluruh fitur'):
        a,b=st.columns(2)
        with a:grafik(px.bar(cv,x='MAE (juta Rp)',y='Model',orientation='h',color_discrete_sequence=WARNA,title='MAE validasi silang'),'model_cv',260,True)
        with b:grafik(px.bar(imp.sort_values('Penurunan Skor'),x='Penurunan skor (juta Rp)',y='Fitur',orientation='h',color_discrete_sequence=WARNA,title='Kepentingan fitur'),'model_imp_all',300,True)
    with st.expander('Detail evaluasi: MAE, RMSE, R² dan grafik diagnostik'):
        st.write(f"MAE {rupiah_juta(ev['MAE'],2)} · RMSE {rupiah_juta(ev['RMSE'],2)} · R² {ev['R2']:.3f} (tanpa overlap)");st.dataframe(cv,height=150,hide_index=True,width='stretch');p=h['prediksi_testing'].loc[lambda x:~x['Overlap Training']].copy();p['Aktual']=p['Harga Aktual']/1e6;p['Prediksi']=p['Harga Prediksi']/1e6;p['Selisih']=p.Residual/1e6;mode=st.radio('Grafik',['Aktual dan prediksi','Residual'],horizontal=True,key='diag')
        if mode=='Aktual dan prediksi':
            fig=px.scatter(p,x='Aktual',y='Prediksi',labels={'Aktual':'Aktual (juta Rp)','Prediksi':'Prediksi (juta Rp)'},color_discrete_sequence=WARNA);lim=max(p.Aktual.max(),p.Prediksi.max());fig.add_trace(go.Scatter(x=[0,lim],y=[0,lim],mode='lines',name='Prediksi ideal'))
        else:fig=px.scatter(p,x='Prediksi',y='Selisih',labels={'Selisih':'Residual (juta Rp)','Prediksi':'Prediksi (juta Rp)'},color_discrete_sequence=WARNA);fig.add_hline(y=0)
        grafik(fig,'model_diag',290)
