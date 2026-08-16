from datetime import datetime
import streamlit as st
import config
import database
from rag_engine import KPSSRAGEngine
from vector_store import KPSSVectorStore

MOD_SOHBET = "💬 Konu Anlatımı / Sohbet"
MOD_BENZER = "🧩 Benzer Soru Üret"
MOD_YANLIS = "❌ Yanlış Analizi"

def _sync_vector_store(api_key: str):
    """SQLite ile ChromaDB kayıt sayıları uyuşmuyorsa yeniden indeksleme seçeneği sunar."""
    if not api_key:
        return
    try:
        vstore = KPSSVectorStore()
        db_ids = {q["id"] for q in database.get_questions()}
        chroma_ids = vstore.get_ids()
    except Exception:
        return
    if db_ids == chroma_ids:
        return
    with st.expander("⚠️ Vektör deposu veritabanıyla eşit değil"):
        st.caption(f"Veritabanında {len(db_ids)} soru varken vektör deposunda {len(chroma_ids)} soru bulunuyor. Arama kalitesi için yeniden indeksleme önerilir.")
        if st.button("🔄 Vektör Deposunu Yeniden İndeksle"):
            with st.spinner("Tüm sorular yeniden indeksleniyor..."):
                try:
                    vstore.reindex(api_key, database.get_questions())
                    st.success("✅ Vektör deposu yeniden indekslendi.")
                    st.rerun()
                except Exception as e:
                    st.error(f"İndeksleme hatası: {e}")

def _save_generated_question(q: dict, grup: str, api_key: str) -> str:
    """Asistanın ürettiği soruyu '🤖 AI Üretimi' etiketiyle kaydeder."""
    q_data = {
        **q,
        "kpss_grubu": grup,
        "sinav_adi": config.AI_SINAV_ADI,
        "yil": datetime.now().year,
        "kullanici_cevabi": None,
        "cozum": q.get("cozum") or "AI tarafından üretilmiştir.",
    }
    try:
        q_id = database.add_question(q_data)
        if api_key:
            try:
                KPSSVectorStore().add_question(q_id, q_data, api_key)
            except Exception:
                pass
        return f"✅ Soru #{q_id} bankaya '{config.AI_SINAV_ADI}' etiketiyle kaydedildi."
    except Exception as e:
        return f"❌ Kayıt hatası: {e}"

def _render_generated_questions(questions: list, msg_idx: int, grup: str, api_key: str):
    """Üretilen soruları kart halinde gösterir ve tek tek kaydetme butonu sunar."""
    if not questions:
        st.info("Üretilen sorular otomatik ayrıştırılamadı; yukarıdaki metinden yararlanabilirsiniz.")
        return
    saved = st.session_state.get("rag_saved", set())
    st.markdown(f"**{len(questions)} adet yeni soru üretildi.** İstediğinizi tek tıkla soru bankasına kaydedebilirsiniz.")
    for i, q in enumerate(questions):
        with st.container(border=True):
            st.markdown(f"**{i + 1}. {q['soru_metni']}**")
            for opt in ["a", "b", "c", "d", "e"]:
                val = q.get("sik_" + opt)
                if val:
                    st.markdown(f"- {opt.upper()}) {val}")
            st.markdown(f"**Doğru Cevap: {q['dogru_cevap']}**")
            if q.get("cozum"):
                st.caption(f"💡 {q['cozum']}")
            key = f"rag_save_{msg_idx}_{i}"
            if key in saved:
                st.success("Bankaya kaydedildi ✔")
            elif st.button("💾 Soru Bankasına Kaydet", key=key):
                msg = _save_generated_question(q, grup, api_key)
                if msg.startswith("✅"):
                    saved.add(key)
                    st.session_state["_rag_flash"] = msg
                else:
                    st.error(msg)
                st.rerun()

def render_tab_rag(api_key: str):
    st.header("🤖 KPSS Genel Kültür RAG Asistanı")
    st.caption("Verisetindeki çıkmış deneme soruları üzerinden konu anlatımı, benzer soru üretimi ve yanlış analizi alın.")

    _sync_vector_store(api_key)

    if "_rag_flash" in st.session_state:
        st.success(st.session_state.pop("_rag_flash"))

    mod = st.radio("Asistan Modu", [MOD_SOHBET, MOD_BENZER, MOD_YANLIS], horizontal=True, key="rag_mod")
    if st.session_state.get("rag_last_mod") != mod:
        # Mod değişince geçmiş ve kullanılan kaynak listesi sıfırlanır
        st.session_state["rag_last_mod"] = mod
        st.session_state["messages"] = []
        st.session_state["rag_used_ids"] = set()
        st.session_state["rag_saved"] = set()

    col1, col2, col3 = st.columns(3)
    with col1:
        selected_grup = st.selectbox("KPSS Grubu", ["Tümü"] + config.KPSS_GRUPLARI, key="rag_grup_filter")
    with col2:
        selected_ders = st.selectbox("Ders Filtresi", ["Tümü"] + config.DERS_LISTESI, key="rag_ders_filter")
    with col3:
        if mod == MOD_BENZER:
            generate_count = st.slider("Üretilecek Soru Sayısı", min_value=1, max_value=10, value=3)
            top_k = st.slider("Örnek Alınacak Soru Sayısı", min_value=1, max_value=10, value=3)
        else:
            generate_count = 3
            etiket = "İncelenecek Yanlış Sayısı" if mod == MOD_YANLIS else "İncelenecek Soru Sayısı (Top-K)"
            top_k = st.slider(etiket, min_value=1, max_value=10, value=3)

    if mod == MOD_YANLIS and not database.get_wrong_questions(ders=selected_ders, kpss_grubu=selected_grup):
        st.info("ℹ️ Seçili filtrelerde yanlış işaretlenmiş soru yok. Soru eklerken 'Sizin Cevabınız' alanını doldurmanız yeterli.")

    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "rag_used_ids" not in st.session_state:
        st.session_state.rag_used_ids = set()
    if "rag_saved" not in st.session_state:
        st.session_state.rag_saved = set()

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if "generated_questions" in msg and msg["generated_questions"]:
                _render_generated_questions(msg["generated_questions"], msg.get("uid", 0), msg.get("grup", "Önlisans"), api_key)
            if "sources" in msg and msg["sources"]:
                with st.expander("📚 Kullanılan Kaynak Sorular"):
                    for src in msg["sources"]:
                        meta = src.get("metadata", {})
                        st.markdown(f"**[{meta.get('ders')}]** - {meta.get('sinav_adi')} ({meta.get('yil')})")
                        st.code(src.get("document"), language="text")

    placeholder_soru = {
        MOD_SOHBET: "KPSS Genel Kültür sorunuzu veya öğrenmek istediğiniz konuyu yazın...",
        MOD_BENZER: "Hangi konuda benzer soru üretmemi istersiniz? (Örn: Kurtuluş Savaşı antlaşmaları)",
        MOD_YANLIS: "İsterseniz ek talimat yazabilir, boş bırakıp enter'a basabilirsiniz...",
    }[mod]

    user_input = st.chat_input(placeholder_soru)
    if user_input is not None and (user_input.strip() or mod == MOD_YANLIS):
        if not api_key:
            st.error("⚠️ Lütfen sol menüden geçerli bir Google Gemini API anahtarı girin!")
            return

        st.session_state.messages.append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.markdown(user_input)

        mode_key = {"sohbet": MOD_SOHBET, "benzer": MOD_BENZER, "yanlis": MOD_YANLIS}
        mode = next((k for k, v in mode_key.items() if v == mod), "sohbet")

        with st.chat_message("assistant"):
            with st.spinner("KPSS veriseti sorgulanıyor ve yanıt hazırlanıyor..."):
                try:
                    engine = KPSSRAGEngine()
                    res = engine.generate_response(
                        user_query=user_input,
                        api_key=api_key,
                        ders_filter=selected_ders,
                        grup_filter=selected_grup,
                        top_k=top_k,
                        exclude_ids=list(st.session_state.rag_used_ids),
                        mode=mode,
                        generate_count=generate_count
                    )
                    st.markdown(res["text"])
                    msg_uid = st.session_state.get("rag_msg_counter", 0) + 1
                    st.session_state["rag_msg_counter"] = msg_uid
                    if res["generated_questions"]:
                        _render_generated_questions(res["generated_questions"], msg_uid, selected_grup if selected_grup != "Tümü" else "Önlisans", api_key)
                    if res["sources"]:
                        with st.expander("📚 Kullanılan Kaynak Sorular"):
                            for src in res["sources"]:
                                meta = src.get("metadata", {})
                                st.markdown(f"**[{meta.get('ders')}]** - {meta.get('sinav_adi')} ({meta.get('yil')})")
                                st.code(src.get("document"), language="text")

                    # Bu yanıtta kullanılan kaynaklar bir dahaki aramada hariç tutulur;
                    # böylece aynı soru tekrar sorulduğunda farklı kaynaklar gelir.
                    used = set(st.session_state.rag_used_ids)
                    new_ids = {s["id"] for s in res["sources"]}
                    if new_ids and new_ids.issubset(used):
                        st.info("🔄 Bu filtredeki tüm kaynak sorular incelendi, liste baştan başlıyor.")
                    st.session_state.rag_used_ids = (used | new_ids) if not new_ids.issubset(used) else set()

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": res["text"],
                        "sources": res["sources"],
                        "generated_questions": res["generated_questions"],
                        "grup": selected_grup if selected_grup != "Tümü" else "Önlisans",
                        "uid": msg_uid,
                    })
                except Exception as e:
                    st.error(f"Yanıt üretilirken bir hata oluştu: {e}")
