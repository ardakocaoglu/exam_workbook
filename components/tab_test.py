import random
import streamlit as st
import config
import database

def sample_questions(havuz: list, n: int, rng=None) -> list:
    rng = rng or random
    if n >= len(havuz):
        mixed = havuz[:]
        rng.shuffle(mixed)
        return mixed
    return rng.sample(havuz, n)

def score_test(sorular: list, cevaplar: dict) -> tuple:
    dogru = sum(1 for q in sorular if cevaplar.get(q["id"]) and cevaplar[q["id"]] == q["dogru_cevap"])
    yanlis = sum(1 for q in sorular if cevaplar.get(q["id"]) and cevaplar[q["id"]] != q["dogru_cevap"])
    bos = sum(1 for q in sorular if not cevaplar.get(q["id"]))
    return dogru, yanlis, bos

def render_tab_test(api_key: str):
    st.header("📝 Test Oluştur")
    st.caption("Kayıtlı sorularınızdan yerel bir test oluşturun ve çözün. Test tamamen yereldir, yapay zeka kullanmaz.")

    if "_test_flash" in st.session_state:
        st.success(st.session_state.pop("_test_flash"))

    phase = st.session_state.get("test_phase", "ayar")

    if phase == "ayar":
        col_m1, col_m2 = st.columns(2)
        with col_m1:
            mod = st.radio(
                "Test Havuzu",
                ["Karışık", "Yanlışlar", "Yanlışlar + Çözülmemişler"],
                horizontal=True,
                help="'Yanlışlar + Çözülmemişler' havuzu, yanlış cevapladığınız ve henüz cevap girmediğiniz soruları birleştirir."
            )
        with col_m2:
            deneyim_modu = st.radio(
                "Çözüm Deneyimi",
                ["🎯 Sınav Modu (Sonuçlar sonda gösterilir)", "💡 Alıştırma Modu (Anında doğru şık ve açıklama)"],
                horizontal=False,
                key="test_deneyim_modu"
            )

        f1, f2 = st.columns(2)
        with f1:
            all_groups = list(dict.fromkeys(config.SINAV_TURLERI + database.get_existing_exam_types()))
            grup_filtre = st.selectbox("Sınav Türü", ["Tümü"] + all_groups, key="test_grup_filter")
        with f2:
            all_dersler = list(dict.fromkeys(config.DERS_LISTESI))
            ders_filtre = st.selectbox("Ders", ["Tümü"] + all_dersler, key="test_ders_filter")

        if mod == "Karışık":
            havuz = database.get_questions(ders=ders_filtre, sinav_turu=grup_filtre)
        elif mod == "Yanlışlar":
            havuz = database.get_wrong_questions(ders=ders_filtre, sinav_turu=grup_filtre)
        else:
            havuz = database.get_wrong_questions(ders=ders_filtre, sinav_turu=grup_filtre, include_unanswered=True)
        if not havuz:
            st.info("⚠️ Bu havuzda soru bulunmuyor. Önce ➕ Soru Ekle sekmesinden soru ekleyin.")
            return
        if len(havuz) == 1:
            st.caption("Havuzda 1 soru var — test tek sorudan oluşacak.")
            n = 1
        else:
            n = st.slider("Soru Sayısı", min_value=1, max_value=len(havuz), value=min(10, len(havuz)))
        if st.button("🚀 Testi Başlat", type="primary"):
            st.session_state["test_phase"] = "cozum"
            st.session_state["test_sorular"] = sample_questions(havuz, n)
            st.session_state["test_idx"] = 0
            st.session_state["test_cevaplar"] = {}
            st.session_state["test_instant_mode"] = "Alıştırma" in deneyim_modu
            st.rerun()

    elif phase == "cozum":
        sorular = st.session_state["test_sorular"]
        idx = st.session_state["test_idx"]
        cevaplar = st.session_state["test_cevaplar"]
        is_instant = st.session_state.get("test_instant_mode", False)
        total = len(sorular)
        soru = sorular[idx]

        st.markdown(f"### Soru {idx + 1}/{total} - [{soru.get('ders', '')}]")
        if soru.get("sinav_adi") or soru.get("sinav_turu") or soru.get("kpss_grubu"):
            grup_label = soru.get("sinav_turu") or soru.get("kpss_grubu", "")
            s_adi = soru.get("sinav_adi", "")
            s_yil = f" ({soru.get('yil')})" if soru.get("yil") else ""
            st.caption(f"📌 {s_adi}{s_yil} - {grup_label}")

        st.markdown(f"**{soru['soru_metni']}**")

        harfler = [o for o in ["A", "B", "C", "D", "E"] if soru.get("sik_" + o.lower())]
        options = [""] + harfler
        mevcut = cevaplar.get(soru["id"], "")
        secim = st.radio(
            "Cevabınız",
            options=options,
            index=0 if not mevcut else options.index(mevcut),
            format_func=lambda o: "(Boş bırak)" if not o else f"{o}) {soru.get('sik_' + o.lower(), '')}",
            key=f"radio_q_{soru['id']}"
        )
        if secim:
            cevaplar[soru["id"]] = secim
        else:
            cevaplar.pop(soru["id"], None)

        if is_instant and secim:
            if secim == soru["dogru_cevap"]:
                st.success(f"🎉 Doğru Cevap! ({secim})")
            else:
                st.error(f"❌ Yanlış Cevap. Doğru Şık: **{soru['dogru_cevap']}**")
            if soru.get("cozum"):
                st.info(f"💡 **Açıklama / Çözüm:** {soru['cozum']}")

        st.divider()
        c1, c2 = st.columns(2)
        with c1:
            if idx > 0 and st.button("⬅️ Önceki"):
                st.session_state["test_idx"] = idx - 1
                st.rerun()
        with c2:
            if idx < total - 1:
                if st.button("➡️ Sonraki", type="primary"):
                    st.session_state["test_idx"] = idx + 1
                    st.rerun()
            else:
                if st.button("🏁 Testi Bitir", type="primary"):
                    st.session_state["test_phase"] = "sonuc"
                    st.rerun()

    elif phase == "sonuc":
        sorular = st.session_state["test_sorular"]
        cevaplar = st.session_state["test_cevaplar"]
        dogru, yanlis, bos = score_test(sorular, cevaplar)
        net = max(0.0, round(dogru - (yanlis * 0.25), 2))
        total_q = len(sorular)

        st.subheader("📊 Test Sonuç Özeti")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Doğru", dogru)
        m2.metric("Yanlış", yanlis)
        m3.metric("Boş", bos)
        m4.metric("Net Puan", f"{net} / {total_q}")

        st.divider()
        for i, soru in enumerate(sorular, 1):
            kullanici = cevaplar.get(soru["id"], "")
            if kullanici and kullanici == soru["dogru_cevap"]:
                isim = "✅ Doğru"
            elif kullanici:
                isim = "❌ Yanlış"
            else:
                isim = "⬜ Boş"
            with st.container(border=True):
                st.markdown(f"**{i}. {soru['soru_metni']}**")
                st.markdown(f"**Durum:** {isim} — Sizin: **{kullanici or '—'}** | Doğru: **{soru['dogru_cevap']}**")
                if soru.get("cozum"):
                    st.caption(f"💡 Çözüm: {soru['cozum']}")

        st.divider()
        c1, c2 = st.columns(2)
        with c1:
            if st.button("💾 Test Cevaplarını Veritabanına Kaydet", type="primary"):
                guncellenecek = {qid: cevap for qid, cevap in cevaplar.items() if cevap}
                adet = database.update_user_answers(guncellenecek)
                st.session_state["_test_flash"] = f"✅ {adet} sorunun cevabı verisetinde başarıyla güncellendi."
                st.rerun()
        with c2:
            if st.button("🔄 Yeni Test Başlat"):
                for k in ["test_phase", "test_sorular", "test_idx", "test_cevaplar", "test_instant_mode"]:
                    st.session_state.pop(k, None)
                st.rerun()
