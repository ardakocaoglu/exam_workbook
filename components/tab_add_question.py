import streamlit as st
import json
from typing import Dict, Optional
import config
import database
from vector_store import KPSSVectorStore

def validate_question_input(soru_metni: str, dogru_cevap: str, siks: Dict[str, str]) -> Optional[str]:
    """Doğru cevap olarak seçilen şıkkın dolu olduğunu kontrol eder. Hata mesajı döndürür, hata yoksa None."""
    if not soru_metni.strip():
        return "❌ Lütfen Soru Metni alanını doldurun."
    required_sik = (siks.get(dogru_cevap, "") or "").strip()
    if not required_sik:
        return f"❌ Doğru cevap olarak **{dogru_cevap}** seçtiniz ancak **{dogru_cevap} şıkkı** boş bırakılmış. Lütfen {dogru_cevap} şıkkını doldurun."
    return None

def render_tab_add_question(api_key: str):
    st.header("➕ Soru Ekleme Ekranı")
    st.caption("Denemelerde çözdüğünüz soruları sisteme kaydedin. Çözüm açıklaması yazmak zorunlu değildir.")

    if "_add_flash" in st.session_state:
        flash_type, flash_text = st.session_state.pop("_add_flash")
        if flash_type == "success":
            st.success(flash_text)
        else:
            st.warning(flash_text)

    add_mode = st.radio("Ekleme Yöntemi", ["Tekli Soru Formu", "Toplu JSON Yükleme"], horizontal=True)

    if add_mode == "Tekli Soru Formu":
        st.caption("💡 Ders, Sınav / Deneme Adı ve Sınav Yılı kayıt sonrasında korunur; aynı sınavın sorularını eklemeye devam edebilirsiniz. Yeni sınav için '🔄 Formu Sıfırla' butonunu kullanın.")

        form_id = st.session_state.get("_add_form_id", 0)
        qf_suffix = f"_{form_id}"
        context_id = st.session_state.get("_add_context_id", 0)
        ctx_suffix = f"_{context_id}"

        col1, col2 = st.columns(2)
        with col1:
            kpss_grubu = st.selectbox("KPSS Grubu *", config.KPSS_GRUPLARI, key=f"add_grup{ctx_suffix}")
            ders = st.selectbox("Ders *", config.DERS_LISTESI, key=f"add_ders{ctx_suffix}")
            sinav_adi = st.text_input("Sınav / Deneme Adı", placeholder="Örn: 2022 Önlisans KPSS, Yediiklim Deneme 3", key=f"add_sinav{ctx_suffix}")
        with col2:
            dogru_cevap = st.selectbox("Doğru Cevap *", ["A", "B", "C", "D", "E"], key=f"add_dogru{qf_suffix}")
            kullanici_cevabi = st.selectbox(
                "Sizin Cevabınız",
                ["—", "A", "B", "C", "D", "E"],
                key=f"add_kullanici_cevabi{qf_suffix}",
                help="Bu soruya denemede verdiğiniz cevap (isteğe bağlı).",
            )
            yil = st.number_input("Sınav Yılı", min_value=2000, max_value=2030, value=2024, key=f"add_yil{ctx_suffix}")

        soru_metni = st.text_area("Soru Metni *", placeholder="Soru kökünü buraya girin...", height=120, key=f"add_soru{qf_suffix}")

        st.subheader("Şıklar (Doğru cevap olarak seçtiğiniz şık zorunludur)")
        sc1, sc2, sc3 = st.columns(3)
        with sc1:
            sik_a = st.text_input("A Şıkkı", key=f"add_sik_a{qf_suffix}")
            sik_b = st.text_input("B Şıkkı", key=f"add_sik_b{qf_suffix}")
        with sc2:
            sik_c = st.text_input("C Şıkkı", key=f"add_sik_c{qf_suffix}")
            sik_d = st.text_input("D Şıkkı", key=f"add_sik_d{qf_suffix}")
        with sc3:
            sik_e = st.text_input("E Şıkkı", key=f"add_sik_e{qf_suffix}")

        cozum = st.text_area("Ek Not / Özel Çözüm (İsteğe Bağlı)", placeholder="Boş bırakabilirsiniz, RAG asistanı LLM ile cevabı açıklayacaktır.", height=80, key=f"add_cozum{qf_suffix}")

        col_save, col_reset = st.columns([2, 1])
        with col_save:
            save_clicked = st.button("💾 Soruyu Verisetine Kaydet", type="primary", key=f"add_save{qf_suffix}")
        with col_reset:
            reset_clicked = st.button("🔄 Formu Sıfırla", key=f"add_reset{qf_suffix}")

        if reset_clicked:
            st.session_state["_add_form_id"] = form_id + 1
            st.session_state["_add_context_id"] = context_id + 1
            st.rerun()

        if save_clicked:
            siks = {"A": sik_a, "B": sik_b, "C": sik_c, "D": sik_d, "E": sik_e}
            error = validate_question_input(soru_metni, dogru_cevap, siks)
            if error:
                st.error(error)
                return

            q_data = {
                "kpss_grubu": kpss_grubu,
                "ders": ders,
                "soru_metni": soru_metni,
                "sik_a": sik_a, "sik_b": sik_b, "sik_c": sik_c, "sik_d": sik_d, "sik_e": sik_e,
                "dogru_cevap": dogru_cevap,
                "cozum": cozum,
                "sinav_adi": sinav_adi,
                "yil": int(yil),
                "kullanici_cevabi": None if kullanici_cevabi == "—" else kullanici_cevabi,
            }

            try:
                q_id = database.add_question(q_data)
                if api_key:
                    vstore = KPSSVectorStore()
                    vstore.add_question(q_id, q_data, api_key)
                    st.session_state["_add_flash"] = ("success", f"✅ Soru #{q_id} başarıyla hem SQLite veritabanına hem ChromaDB vektör deposuna kaydedildi!")
                else:
                    st.session_state["_add_flash"] = ("warning", f"⚠️ Soru #{q_id} SQLite veritabanına eklendi ancak API Anahtarı olmadığı için ChromaDB'ye eklenemedi!")
                st.session_state["_add_form_id"] = form_id + 1
                st.rerun()
            except Exception as e:
                st.error(f"Soru eklenirken hata oluştu: {e}")

    else:
        st.info("💡 JSON dosyanız her bir elemanı `ders`, `soru_metni`, `dogru_cevap` içeren bir liste olmalıdır.")
        uploaded_file = st.file_uploader("JSON Soru Dosyası Yükleyin", type=["json"])
        if uploaded_file:
            try:
                questions_list = json.load(uploaded_file)
                if isinstance(questions_list, list):
                    if st.button(f"📥 {len(questions_list)} Adet Soruyu İçe Aktar"):
                        vstore = KPSSVectorStore() if api_key else None
                        added_count = 0
                        for q in questions_list:
                            q_id = database.add_question(q)
                            if vstore and api_key:
                                vstore.add_question(q_id, q, api_key)
                            added_count += 1
                        st.success(f"🎉 Toplam {added_count} soru verisetine başarıyla eklendi!")
                else:
                    st.error("JSON formatı bir liste [ { ... } ] olmalıdır.")
            except Exception as e:
                st.error(f"JSON okuma hatası: {e}")
