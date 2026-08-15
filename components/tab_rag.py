import streamlit as st
import config
from rag_engine import KPSSRAGEngine

def render_tab_rag(api_key: str):
    st.header("🤖 KPSS Genel Kültür RAG Asistanı")
    st.caption("Verisetindeki çıkmış deneme soruları üzerinden KPSS konularını sorun, açıklama alın ve çözümleri inceleyin.")

    col1, col2 = st.columns([1, 1])
    with col1:
        selected_ders = st.selectbox("Ders Filtresi", ["Tümü"] + config.DERS_LISTESI, key="rag_ders_filter")
    with col2:
        top_k = st.slider("İncelenecek Soru Sayısı (Top-K)", min_value=1, max_value=10, value=3)

    if "messages" not in st.session_state:
        st.session_state.messages = []

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if "sources" in msg and msg["sources"]:
                with st.expander("📚 Kullanılan Kaynak Sorular"):
                    for src in msg["sources"]:
                        meta = src.get("metadata", {})
                        st.markdown(f"**[{meta.get('ders')}]** - {meta.get('sinav_adi')} ({meta.get('yil')})")
                        st.code(src.get("document"), language="text")

    user_input = st.chat_input("KPSS Genel Kültür sorunuzu veya öğrenmek istediğiniz konuyu yazın...")
    if user_input:
        if not api_key:
            st.error("⚠️ Lütfen sol menüden geçerli bir Google Gemini API anahtarı girin!")
            return

        st.session_state.messages.append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.markdown(user_input)

        with st.chat_message("assistant"):
            with st.spinner("KPSS veriseti sorgulanıyor ve yanıt hazırlanıyor..."):
                try:
                    engine = KPSSRAGEngine()
                    res = engine.generate_response(
                        user_query=user_input,
                        api_key=api_key,
                        ders_filter=selected_ders,
                        top_k=top_k
                    )
                    st.markdown(res["text"])
                    if res["sources"]:
                        with st.expander("📚 Kullanılan Kaynak Sorular"):
                            for src in res["sources"]:
                                meta = src.get("metadata", {})
                                st.markdown(f"**[{meta.get('ders')}]** - {meta.get('sinav_adi')} ({meta.get('yil')})")
                                st.code(src.get("document"), language="text")

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": res["text"],
                        "sources": res["sources"]
                    })
                except Exception as e:
                    st.error(f"Yanıt üretilirken bir hata oluştu: {e}")
