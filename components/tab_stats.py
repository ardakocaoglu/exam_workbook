import streamlit as st
import plotly.express as px
import database

def render_tab_stats():
    st.header("📈 Gelişim & İstatistikler")
    st.caption("Verisetinizdeki soruların ders bazlı dağılımı.")

    stats = database.get_stats()
    m1, m2, m3 = st.columns(3)
    m1.metric("Toplam Kayıtlı Soru", stats["total"])
    m2.metric("Ekli Ders Sayısı", len(stats["by_ders"]))
    m3.metric("KPSS Grubu Sayısı", len(stats["by_grup"]))

    if stats["total"] > 0:
        grup_data = {"Grup": list(stats["by_grup"].keys()), "Sayı": list(stats["by_grup"].values())}
        fig_bar = px.bar(grup_data, x="Grup", y="Sayı", color="Grup")
        st.subheader("KPSS Grubu Dağılımı")
        st.plotly_chart(fig_bar, use_container_width=True)
        st.subheader("Ders Dağılımı")
        ders_data = {"Ders": list(stats["by_ders"].keys()), "Sayı": list(stats["by_ders"].values())}
        fig_pie = px.pie(ders_data, names="Ders", values="Sayı", color="Ders", hole=0.4)
        st.plotly_chart(fig_pie, use_container_width=True)
    else:
        st.info("İstatistikleri görüntülemek için lütfen soru ekleyin.")
