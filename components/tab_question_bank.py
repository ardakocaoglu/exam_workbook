import streamlit as st
import pandas as pd
import config
import database
from vector_store import KPSSVectorStore

def render_tab_question_bank(api_key: str):
    st.header("📚 Soru Bankası & Veriseti Yönetimi")
    st.caption("Kaydedilen tüm soruları filtreleyin, arayın, düzenleyin veya silin.")

    col1, col2 = st.columns([1, 2])
    with col1:
        c1, c2 = st.columns(2)
        with c1:
            all_groups = list(dict.fromkeys(config.SINAV_TURLERI + database.get_existing_exam_types()))
            f_grup = st.selectbox("Sınav Türü", ["Tümü"] + all_groups, key="bank_grup")
        with c2:
            all_dersler = list(dict.fromkeys(config.DERS_LISTESI))
            f_ders = st.selectbox("Ders Filtresi", ["Tümü"] + all_dersler, key="bank_ders")
    with col2:
        search_query = st.text_input("Arama (Soru metni, Sınav adı)", placeholder="Kelime yazın...", key="bank_search")

    questions = database.get_questions(ders=f_ders, search=search_query, sinav_turu=f_grup)
    st.markdown(f"**Bulunan Soru Sayısı:** {len(questions)}")

    if questions:
        df = pd.DataFrame(questions)
        df["kullanici_cevabi"] = df["kullanici_cevabi"].fillna("-")
        if "sinav_turu" not in df.columns or df["sinav_turu"].isnull().all():
            df["sinav_turu"] = df["kpss_grubu"]
        df["sinav_turu"] = df["sinav_turu"].fillna(df.get("kpss_grubu", "KPSS Lisans"))
        df["Durum"] = df.apply(
            lambda r: "✅ Doğru" if r["kullanici_cevabi"] == r["dogru_cevap"]
            else ("❌ Yanlış" if r["kullanici_cevabi"] != "-" else "⬜ Cevapsız"),
            axis=1,
        )
        display_df = df[["id", "sinav_turu", "ders", "soru_metni", "dogru_cevap", "kullanici_cevabi", "Durum", "sinav_adi", "yil", "eklenme_tarihi"]].rename(
            columns={
                "id": "ID",
                "sinav_turu": "Sınav Türü",
                "ders": "Ders",
                "soru_metni": "Soru Metni",
                "dogru_cevap": "Doğru",
                "kullanici_cevabi": "Cevabınız",
                "sinav_adi": "Sınav / Deneme",
                "yil": "Yıl",
                "eklenme_tarihi": "Eklenme Tarihi"
            }
        )
        st.dataframe(
            display_df,
            use_container_width=True,
            height=300
        )

        tab_edit, tab_del = st.tabs(["✏️ Soruyu Düzenle", "🗑️ Soruyu Sil"])

        with tab_edit:
            q_ids = [q["id"] for q in questions]
            selected_edit_id = st.selectbox("Düzenlenecek Soru Seçin (ID - Soru Kökü)", q_ids, format_func=lambda qid: f"#{qid} - {next((q['soru_metni'][:60] + '...' for q in questions if q['id'] == qid), '')}", key="bank_edit_select")
            target_q = database.get_question_by_id(selected_edit_id)

            if target_q:
                with st.form(key=f"edit_form_{selected_edit_id}"):
                    ec1, ec2 = st.columns(2)
                    with ec1:
                        target_grup = target_q.get("sinav_turu") or target_q.get("kpss_grubu") or "KPSS Lisans"
                        edit_grup_opts = list(dict.fromkeys(config.SINAV_TURLERI + [target_grup]))
                        e_grup_idx = edit_grup_opts.index(target_grup) if target_grup in edit_grup_opts else 0
                        e_grup = st.selectbox("Sınav Türü", edit_grup_opts, index=e_grup_idx)

                        target_ders = target_q.get("ders") or "Tarih"
                        edit_ders_opts = list(dict.fromkeys(config.DERS_LISTESI + [target_ders]))
                        e_ders_idx = edit_ders_opts.index(target_ders) if target_ders in edit_ders_opts else 0
                        e_ders = st.selectbox("Ders", edit_ders_opts, index=e_ders_idx)

                        e_sinav = st.text_input("Sınav / Deneme Adı", value=target_q.get("sinav_adi") or "")
                    with ec2:
                        dogru_opts = ["A", "B", "C", "D", "E"]
                        e_dogru_idx = dogru_opts.index(target_q.get("dogru_cevap", "A")) if target_q.get("dogru_cevap") in dogru_opts else 0
                        e_dogru = st.selectbox("Doğru Cevap", dogru_opts, index=e_dogru_idx)
                        ans_opts = ["—", "A", "B", "C", "D", "E"]
                        cur_ans = target_q.get("kullanici_cevabi") or "—"
                        e_ans_idx = ans_opts.index(cur_ans) if cur_ans in ans_opts else 0
                        e_ans = st.selectbox("Sizin Cevabınız", ans_opts, index=e_ans_idx)
                        e_yil = st.number_input("Sınav Yılı", min_value=2000, max_value=2030, value=int(target_q.get("yil") or 2024))

                    e_soru = st.text_area("Soru Metni", value=target_q.get("soru_metni") or "", height=100)

                    sc1, sc2, sc3 = st.columns(3)
                    with sc1:
                        e_sa = st.text_input("A Şıkkı", value=target_q.get("sik_a") or "")
                        e_sb = st.text_input("B Şıkkı", value=target_q.get("sik_b") or "")
                    with sc2:
                        e_sc = st.text_input("C Şıkkı", value=target_q.get("sik_c") or "")
                        e_sd = st.text_input("D Şıkkı", value=target_q.get("sik_d") or "")
                    with sc3:
                        e_se = st.text_input("E Şıkkı", value=target_q.get("sik_e") or "")

                    e_cozum = st.text_area("Çözüm / Not", value=target_q.get("cozum") or "", height=70)

                    save_edit_btn = st.form_submit_button("💾 Değişiklikleri Kaydet", type="primary")
                    if save_edit_btn:
                        up_data = {
                            "sinav_turu": e_grup,
                            "kpss_grubu": e_grup,
                            "ders": e_ders,
                            "soru_metni": e_soru,
                            "sik_a": e_sa, "sik_b": e_sb, "sik_c": e_sc, "sik_d": e_sd, "sik_e": e_se,
                            "dogru_cevap": e_dogru,
                            "cozum": e_cozum,
                            "sinav_adi": e_sinav,
                            "yil": int(e_yil),
                            "kullanici_cevabi": None if e_ans == "—" else e_ans,
                        }
                        database.update_question(selected_edit_id, up_data)
                        if api_key:
                            try:
                                vstore = KPSSVectorStore()
                                vstore.add_question(selected_edit_id, up_data, api_key)
                            except Exception:
                                pass
                        st.success(f"✅ Soru #{selected_edit_id} başarıyla güncellendi!")
                        st.rerun()

        with tab_del:
            q_ids = [q["id"] for q in questions]
            selected_delete_id = st.selectbox("Silinecek Soru ID Seçin", q_ids, format_func=lambda qid: f"#{qid} - {next((q['soru_metni'][:60] + '...' for q in questions if q['id'] == qid), '')}", key="bank_del_select")
            if st.button("🔴 Seçili Soruyu Kalıcı Olarak Sil", type="secondary"):
                database.delete_question(selected_delete_id)
                vstore = KPSSVectorStore()
                vstore.delete_question(selected_delete_id)
                st.success(f"Soru #{selected_delete_id} başarıyla silindi!")
                st.rerun()
    else:
        st.info("Henüz verisetine kaydedilmiş soru bulunmuyor.")
