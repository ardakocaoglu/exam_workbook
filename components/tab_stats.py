import streamlit as st
import plotly.express as px
import database

def render_tab_stats():
    st.header("📈 Gelişim & İstatistikler")
    st.caption("Verisetinizdeki soruların ders bazlı dağılımı.")

    stats = database.get_stats()
    m1, m2 = st.columns(2)
    m1.metric("Toplam Kayıtlı Soru", stats["total"])
    m2.metric("Ekli Ders Sayısı", len(stats["by_ders"]))

    if stats["total"] > 0:
        st.subheader("Ders Dağılımı")
        ders_data = {"Ders": list(stats["by_ders"].keys()), "Sayı": list(stats["by_ders"].values())}
        fig_pie = px.pie(ders_data, names="Ders", values="Sayı", color="Ders", hole=0.4)
        st.plotly_chart(fig_pie, use_container_width=True)
    else:
        st.info("İstatistikleri görüntülemek için lütfen soru ekleyin.")
