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
        mod = st.radio(
            "Test Havuzu",
            ["Karışık", "Yanlışlar", "Yanlışlar + Çözülmemişler"],
            horizontal=True,
            help="'Yanlışlar + Çözülmemişler' havuzu, yanlış cevapladığınız ve henüz cevap girmediğiniz soruları birleştirir."
        )
        f1, f2 = st.columns(2)
        with f1:
            grup_filtre = st.selectbox("KPSS Grubu", ["Tümü"] + config.KPSS_GRUPLARI, key="test_grup_filter")
        with f2:
            ders_filtre = st.selectbox("Ders", ["Tümü"] + config.DERS_LISTESI, key="test_ders_filter")

        if mod == "Karışık":
            havuz = database.get_questions(ders=ders_filtre, kpss_grubu=grup_filtre)
        elif mod == "Yanlışlar":
            havuz = database.get_wrong_questions(ders=ders_filtre, kpss_grubu=grup_filtre)
        else:
            havuz = database.get_wrong_questions(ders=ders_filtre, kpss_grubu=grup_filtre, include_unanswered=True)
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
            st.rerun()

    elif phase == "cozum":
        sorular = st.session_state["test_sorular"]
        idx = st.session_state["test_idx"]
        cevaplar = st.session_state["test_cevaplar"]
        total = len(sorular)
        soru = sorular[idx]
        st.markdown(f"### Soru {idx + 1}/{total}")
        st.markdown(soru["soru_metni"])

        harfler = [o for o in ["A", "B", "C", "D", "E"] if soru.get("sik_" + o.lower())]
        options = [""] + harfler
        mevcut = cevaplar.get(soru["id"], "")
        secim = st.radio(
            "Cevabınız",
            options=options,
            index=0 if not mevcut else options.index(mevcut),
            format_func=lambda o: "(Boş bırak)" if not o else f"{o}) {soru.get('sik_' + o.lower(), '')}",
        )
        if secim:
            cevaplar[soru["id"]] = secim
        else:
            cevaplar.pop(soru["id"], None)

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
        m1, m2, m3 = st.columns(3)
        m1.metric("Doğru", dogru)
        m2.metric("Yanlış", yanlis)
        m3.metric("Boş", bos)
        st.divider()
        for i, soru in enumerate(sorular, 1):
            kullanici = cevaplar.get(soru["id"], "")
            if kullanici and kullanici == soru["dogru_cevap"]:
                isim = "✅ Doğru"
            elif kullanici:
                isim = "❌ Yanlış"
            else:
                isim = "⬜ Boş"
            st.markdown(f"**{i}. {soru['soru_metni']}**")
            st.markdown(f"{isim} — Sizin: {kullanici or '—'} | Doğru: {soru['dogru_cevap']}")
        st.divider()
        c1, c2 = st.columns(2)
        with c1:
            if st.button("💾 Cevapları Güncelle", type="primary"):
                guncellenecek = {qid: cevap for qid, cevap in cevaplar.items() if cevap}
                adet = database.update_user_answers(guncellenecek)
                st.session_state["_test_flash"] = f"✅ {adet} sorunun cevabı verisetinde güncellendi."
                st.rerun()
        with c2:
            if st.button("🔄 Yeni Test"):
                for k in ["test_phase", "test_sorular", "test_idx", "test_cevaplar"]:
                    st.session_state.pop(k, None)
                st.rerun()
