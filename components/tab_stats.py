import streamlit as st
import plotly.express as px
import pandas as pd
import database

def render_tab_stats():
    st.header("📈 Gelişim & Başarı İstatistikleri")
    st.caption("Çözülen sorular, ders bazlı netler ve genel başarı analizi.")

    stats = database.get_stats()
    total = stats.get("total", 0)

    if total == 0:
        st.info("ℹ️ İstatistikleri ve gelişim grafiklerini görüntülemek için lütfen verisetine soru ekleyin.")
        return

    cozulmus = stats.get("cozulmus", 0)
    dogru = stats.get("dogru", 0)
    yanlis = stats.get("yanlis", 0)
    bos = stats.get("bos", 0)
    net = stats.get("net", 0.0)
    basari_orani = stats.get("basari_orani", 0.0)

    st.subheader("🎯 Genel Performans Göstergeleri")
    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Toplam Soru", total)
    m2.metric("Çözülen Soru", f"{cozulmus} / {total}")
    m3.metric("Doğru / Yanlış", f"{dogru} D / {yanlis} Y")
    m4.metric("Toplam Net", f"{net} Net")
    m5.metric("Genel Başarı", f"%{basari_orani}")

    st.divider()

    by_ders_perf = stats.get("by_ders_perf", {})
    if by_ders_perf:
        st.subheader("📊 Ders Bazlı Net ve Başarı Tablosu")
        ders_rows = []
        for ders, p in by_ders_perf.items():
            ders_rows.append({
                "Ders": ders,
                "Toplam Soru": p["total"],
                "Doğru": p["dogru"],
                "Yanlış": p["yanlis"],
                "Boş": p["bos"],
                "Net": p["net"],
                "Başarı (%)": f"%{p['basari_orani']}"
            })
        df_perf = pd.DataFrame(ders_rows)
        st.dataframe(df_perf, use_container_width=True, hide_index=True)

        # En zayıf ders önerisi
        yanlisli_dersler = [r for r in ders_rows if r["Yanlış"] > 0]
        if yanlisli_dersler:
            en_cok_yanlis = max(yanlisli_dersler, key=lambda x: x["Yanlış"])
            st.warning(f"💡 **Çalışma Tavsiyesi:** En çok yanlış yaptığınız ders **{en_cok_yanlis['Ders']}** ({en_cok_yanlis['Yanlış']} Yanlış). Bu dersteki eksikleri kapatmak için Asistan sekmesinden *'Yanlış Analizi'* modunu kullanabilirsiniz.")

    col_g1, col_g2 = st.columns(2)
    with col_g1:
        st.subheader("Ders Dağılımı")
        ders_data = {"Ders": list(stats["by_ders"].keys()), "Sayı": list(stats["by_ders"].values())}
        fig_pie = px.pie(ders_data, names="Ders", values="Sayı", color="Ders", hole=0.35)
        st.plotly_chart(fig_pie, use_container_width=True)

    with col_g2:
        st.subheader("Sınav Türü Dağılımı")
        grup_data = {"Sınav Türü": list(stats["by_grup"].keys()), "Sayı": list(stats["by_grup"].values())}
        fig_bar = px.bar(grup_data, x="Sınav Türü", y="Sayı", color="Sınav Türü", text_auto=True)
        st.plotly_chart(fig_bar, use_container_width=True)
