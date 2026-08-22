import streamlit as st
import config
import database
from components.tab_rag import render_tab_rag
from components.tab_test import render_tab_test
from components.tab_add_question import render_tab_add_question
from components.tab_question_bank import render_tab_question_bank
from components.tab_stats import render_tab_stats

st.set_page_config(
    page_title="Sınav Hazırlık & Genel Kültür RAG",
    page_icon="🎓",
    layout="wide"
)

def main():
    database.init_db()

    st.title("🎓 Sınav Hazırlık & Genel Kültür Çalışma Asistanı")

    # Sidebar Configuration
    with st.sidebar:
        st.image("https://img.icons8.com/isometric/100/graduation-cap.png", width=70)
        st.title("Ayarlar")

        api_key = config.get_api_key()
        custom_key = st.text_input(
            "Google Gemini API Key",
            value=api_key,
            type="password",
            help="Google AI Studio'dan aldığınız API Anahtarını girin."
        )

        active_api_key = config.get_api_key(custom_key)

        if active_api_key:
            st.success("⚡ API Anahtarı Aktif")
        else:
            st.warning("⚠️ API Anahtarı Girilmedi")

        st.divider()
        st.markdown("### 📌 Desteklenen Sınavlar")
        for g in config.SINAV_TURLERI[:10]:
            st.markdown(f"- {g}")
        st.markdown("- ve diğer tüm sınavlar...")
        st.markdown("### 📌 Dersler")
        for d in config.DERS_LISTESI[:6]:
            st.markdown(f"- {d}")
        st.markdown("- ve diğer dersler...")

    # Tabs Navigation
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "💬 Asistan",
        "📝 Test Oluştur",
        "➕ Soru Ekle",
        "📚 Soru Bankası",
        "📈 İstatistikler"
    ])

    with tab1:
        render_tab_rag(active_api_key)

    with tab2:
        render_tab_test(active_api_key)

    with tab3:
        render_tab_add_question(active_api_key)

    with tab4:
        render_tab_question_bank(active_api_key)

    with tab5:
        render_tab_stats()

if __name__ == "__main__":
    main()
