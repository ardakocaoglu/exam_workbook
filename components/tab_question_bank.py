import streamlit as st
import pandas as pd
import config
import database
from vector_store import KPSSVectorStore

def render_tab_question_bank(api_key: str):
    st.header("📚 Soru Bankası & Veriseti Yönetimi")
    st.caption("Kaydedilen tüm soruları filtreleyin, arayın veya silin.")

    col1, col2, col3 = st.columns([1, 1, 2])
    with col1:
        f_grup = st.selectbox("KPSS Grubu", ["Tümü"] + config.KPSS_GRUPLARI, key="bank_grup")
        f_ders = st.selectbox("Ders Filtresi", ["Tümü"] + config.DERS_LISTESI, key="bank_ders")
    with col2:
        search_query = st.text_input("Arama (Soru, Sınav)", placeholder="Kelime yazın...", key="bank_search")

    questions = database.get_questions(ders=f_ders, search=search_query, kpss_grubu=f_grup)
    st.markdown(f"**Bulunan Soru Sayısı:** {len(questions)}")

    if questions:
        df = pd.DataFrame(questions)
        df["kullanici_cevabi"] = df["kullanici_cevabi"].fillna("-")
        df["Durum"] = df.apply(
            lambda r: "Doğru" if r["kullanici_cevabi"] == r["dogru_cevap"]
            else ("Yanlış" if r["kullanici_cevabi"] != "-" else "Cevapsız"),
            axis=1,
        )
        st.dataframe(
            df[["id", "kpss_grubu", "ders", "soru_metni", "dogru_cevap", "kullanici_cevabi", "Durum", "sinav_adi", "yil", "eklenme_tarihi"]],
            use_container_width=True
        )

        st.subheader("🗑️ Soru Sil")
        q_ids = [q["id"] for q in questions]
        selected_delete_id = st.selectbox("Silinecek Soru ID Seçin", q_ids)
        if st.button("🔴 Seçili Soruyu Sil", type="secondary"):
            database.delete_question(selected_delete_id)
            vstore = KPSSVectorStore()
            vstore.delete_question(selected_delete_id)
            st.success(f"Soru #{selected_delete_id} silindi!")
            st.rerun()
    else:
        st.info("Henüz verisetine kaydedilmiş soru bulunmuyor.")
