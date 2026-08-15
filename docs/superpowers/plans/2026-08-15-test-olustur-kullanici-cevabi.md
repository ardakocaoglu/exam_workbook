# Kullanıcı Cevabı Kaydı & Test Oluştur — Uygulama Planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Kullanıcının sorulara verdiği cevabı kaydedebilmek ve kayıtlı sorulardan yapay zekasız, yerel bir test oluşturup çözebilmek.

**Architecture:** `questions` tablosuna `kullanici_cevabi` kolonu eklenir; Test Oluştur tamamen yerel çalışır (RAG/LLM çağrısı yok) ve `st.session_state` ile üç ekran durumu (ayar → çözüm → sonuç) arasında geçiş yapar. Test sonunda "Cevapları Güncelle" butonu yalnızca cevaplanan soruların kaydını günceller.

**Tech Stack:** Streamlit 1.60, SQLite (stdlib `sqlite3`), pytest. Mevcut `database.py` deseni ve test fixture'ları (`tmp_path`) kullanılır.

**Spec:** `docs/superpowers/specs/2026-08-15-test-olustur-kullanici-cevabi-design.md`

## Global Constraints

- Tüm UI metinleri Türkçe olmalıdır.
- Kodda yorum satırı eklenmez (mevcut kod tabanı kuralı).
- Test akışında hiçbir AI/LLM/embedding çağrısı yapılmaz; tamamen yereldir.
- Mevcut 14 test kırılmamalıdır.
- Veritabanı: `data/kpss_questions.db`; testler her zaman `tmp_path` DB kullanır, gerçek veriye dokunulmaz.
- Çalışma dizini: `C:\Users\Arda Kocaoglu\Desktop\GenelKulturCalismaProjesi`
- **Bu çalışma alanı henüz bir git deposu değildir.** Task 1'in 0. adımı `git init` yapar; kullanıcı versiyon kontrolü istemiyorsa commit adımları atlanabilir.

---

### Task 1: Veritabanı şeması — `kullanici_cevabi` kolonu + `add_question`

**Files:**
- Modify: `database.py`
- Test: `tests/test_database.py`

**Interfaces:**
- Produces: `database.init_db(db_path=None)` — yeni kolonlu tablo oluşturur ve mevcut DB'lerde `ALTER TABLE ... ADD COLUMN kullanici_cevabi TEXT` göçünü yapar. `database.add_question(data, db_path=None)` — `data["kullanici_cevabi"]`'ni (`"A"`–`"E"`, boşsa `None`) saklar.

- [ ] **Step 0: Git'i başlat**

```bash
git init
```

- [ ] **Step 1: Yazılacak test (failing)**

`tests/test_database.py` sonuna ekle:

```python
def test_add_question_persists_user_answer(test_db):
    q = {"ders": "Tarih", "soru_metni": "S1", "dogru_cevap": "A", "kullanici_cevabi": "c"}
    q_id = database.add_question(q, db_path=test_db)
    row = database.get_question_by_id(q_id, db_path=test_db)
    assert row["kullanici_cevabi"] == "C"

def test_add_question_without_user_answer_is_null(test_db):
    q = {"ders": "Tarih", "soru_metni": "S2", "dogru_cevap": "A"}
    q_id = database.add_question(q, db_path=test_db)
    row = database.get_question_by_id(q_id, db_path=test_db)
    assert row["kullanici_cevabi"] is None

def test_migration_adds_user_answer_column(tmp_path):
    db_file = tmp_path / "migrate.db"
    conn = sqlite3.connect(db_file)
    conn.execute("CREATE TABLE questions (id INTEGER PRIMARY KEY AUTOINCREMENT, ders TEXT NOT NULL, soru_metni TEXT NOT NULL, dogru_cevap TEXT NOT NULL)")
    conn.commit()
    conn.close()
    database.init_db(db_file)
    conn = sqlite3.connect(db_file)
    cols = [r[1] for r in conn.execute("PRAGMA table_info(questions)").fetchall()]
    assert "kullanici_cevabi" in cols
    conn.close()
```

- [ ] **Step 2: Testi çalıştır, başarısız olduğunu gör**

Run: `python -m pytest tests/test_database.py -q`
Expected: FAIL — `kullanici_cevabi` sütunu yok / `no such column`.

- [ ] **Step 3: Uygulamayı yaz**

`database.py` `init_db` içindeki `CREATE TABLE`'a `kullanici_cevabi TEXT` ekle ( `yil INTEGER,` satırından sonra) ve mevcut `konu` düşürme bloğunun ardına göç ekle:

```python
    if "kullanici_cevabi" not in columns:
        cursor.execute("ALTER TABLE questions ADD COLUMN kullanici_cevabi TEXT")
```

`add_question` INSERT'ini güncelle:

```python
    cursor.execute("""
        INSERT INTO questions (ders, soru_metni, sik_a, sik_b, sik_c, sik_d, sik_e, dogru_cevap, cozum, sinav_adi, yil, kullanici_cevabi)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data.get("ders", "").strip(),
        data.get("soru_metni", "").strip(),
        data.get("sik_a", "").strip() if data.get("sik_a") else None,
        data.get("sik_b", "").strip() if data.get("sik_b") else None,
        data.get("sik_c", "").strip() if data.get("sik_c") else None,
        data.get("sik_d", "").strip() if data.get("sik_d") else None,
        data.get("sik_e", "").strip() if data.get("sik_e") else None,
        data.get("dogru_cevap", "").strip().upper(),
        data.get("cozum", "").strip() if data.get("cozum") else None,
        data.get("sinav_adi", "").strip() if data.get("sinav_adi") else None,
        int(data["yil"]) if data.get("yil") else None,
        data.get("kullanici_cevabi", "").strip().upper() if data.get("kullanici_cevabi") else None
    ))
```

- [ ] **Step 4: Testleri çalıştır, geçtiğini gör**

Run: `python -m pytest tests/test_database.py -q`
Expected: PASS (tümü, mevcut + yeni).

- [ ] **Step 5: Commit**

```bash
git add database.py tests/test_database.py
git commit -m "feat: add kullanici_cevabi column to questions schema"
```

---

### Task 2: Veritabanı katmanı — cevap güncelleme ve yanlış sorgusu

**Files:**
- Modify: `database.py`
- Test: `tests/test_database.py`

**Interfaces:**
- Consumes: Task 1'in `kullanici_cevabi` kolonu.
- Produces:
  - `database.update_user_answer(q_id: int, cevap: Optional[str] = None, db_path: Path = None) -> bool`
  - `database.update_user_answers(answers: Dict[int, str], db_path: Path = None) -> int`
  - `database.get_wrong_questions(db_path: Path = None) -> List[Dict[str, Any]]`

- [ ] **Step 1: Yazılacak testler (failing)**

`tests/test_database.py` sonuna ekle:

```python
def test_update_user_answer_sets_and_clears(test_db):
    q_id = database.add_question({"ders": "Tarih", "soru_metni": "S1", "dogru_cevap": "A"}, db_path=test_db)
    assert database.update_user_answer(q_id, "B", db_path=test_db) is True
    assert database.get_question_by_id(q_id, db_path=test_db)["kullanici_cevabi"] == "B"
    assert database.update_user_answer(q_id, None, db_path=test_db) is True
    assert database.get_question_by_id(q_id, db_path=test_db)["kullanici_cevabi"] is None

def test_update_user_answers_batch(test_db):
    ids = [database.add_question({"ders": "Tarih", "soru_metni": f"S{i}", "dogru_cevap": "A"}, db_path=test_db) for i in range(3)]
    count = database.update_user_answers({ids[0]: "A", ids[1]: "B"}, db_path=test_db)
    assert count == 2
    assert database.get_question_by_id(ids[0], db_path=test_db)["kullanici_cevabi"] == "A"
    assert database.get_question_by_id(ids[1], db_path=test_db)["kullanici_cevabi"] == "B"
    assert database.get_question_by_id(ids[2], db_path=test_db)["kullanici_cevabi"] is None

def test_get_wrong_questions(test_db):
    dogru_id = database.add_question({"ders": "Tarih", "soru_metni": "D", "dogru_cevap": "A", "kullanici_cevabi": "A"}, db_path=test_db)
    yanlis_id = database.add_question({"ders": "Tarih", "soru_metni": "Y", "dogru_cevap": "B", "kullanici_cevabi": "C"}, db_path=test_db)
    bos_id = database.add_question({"ders": "Tarih", "soru_metni": "B", "dogru_cevap": "C"}, db_path=test_db)
    wrong_ids = [w["id"] for w in database.get_wrong_questions(db_path=test_db)]
    assert yanlis_id in wrong_ids
    assert dogru_id not in wrong_ids
    assert bos_id not in wrong_ids
```

- [ ] **Step 2: Testleri çalıştır, başarısız olduğunu gör**

Run: `python -m pytest tests/test_database.py -q`
Expected: FAIL — `update_user_answer` vb. tanımsız.

- [ ] **Step 3: Uygulamayı yaz**

`database.py` sonuna ekle (`get_stats`'tan sonra):

```python
def update_user_answer(q_id: int, cevap: Optional[str] = None, db_path: Path = None) -> bool:
    init_db(db_path)
    conn = get_connection(db_path)
    cursor = conn.cursor()
    val = cevap.strip().upper() if cevap and cevap.strip() else None
    cursor.execute("UPDATE questions SET kullanici_cevabi = ? WHERE id = ?", (val, q_id))
    affected = cursor.rowcount
    conn.commit()
    conn.close()
    return affected > 0

def update_user_answers(answers: Dict[int, str], db_path: Path = None) -> int:
    init_db(db_path)
    conn = get_connection(db_path)
    cursor = conn.cursor()
    count = 0
    try:
        for q_id, cevap in answers.items():
            val = cevap.strip().upper() if cevap and cevap.strip() else None
            cursor.execute("UPDATE questions SET kullanici_cevabi = ? WHERE id = ?", (val, q_id))
            count += cursor.rowcount
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    return count

def get_wrong_questions(db_path: Path = None) -> List[Dict[str, Any]]:
    init_db(db_path)
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM questions WHERE kullanici_cevabi IS NOT NULL AND kullanici_cevabi != dogru_cevap ORDER BY id DESC")
    rows = cursor.fetchall()
    result = [dict(row) for row in rows]
    conn.close()
    return result
```

- [ ] **Step 4: Testleri çalıştır, geçtiğini gör**

Run: `python -m pytest tests/test_database.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add database.py tests/test_database.py
git commit -m "feat: add user-answer update functions and wrong-question query"
```

---

### Task 3: `tab_test.py` saf fonksiyonlar

**Files:**
- Create: `components/tab_test.py` (yalnızca modül gövdesi; `render_tab_test` Task 4'te eklenir)
- Test: `tests/test_tab_test.py` (yeni)

**Interfaces:**
- Produces:
  - `sample_questions(havuz: list, n: int, rng=None) -> list`
  - `score_test(sorular: list, cevaplar: dict) -> tuple[int, int, int]`

- [ ] **Step 1: Yazılacak testler (failing)**

`tests/test_tab_test.py` oluştur:

```python
import random
from components.tab_test import sample_questions, score_test

def test_sample_questions_returns_n_items():
    havuz = [{"id": i} for i in range(10)]
    picked = sample_questions(havuz, 3, rng=random.Random(7))
    assert len(picked) == 3

def test_sample_questions_returns_all_when_n_exceeds_pool():
    havuz = [{"id": i} for i in range(4)]
    picked = sample_questions(havuz, 5, rng=random.Random(7))
    assert len(picked) == 4

def test_score_test_counts():
    sorular = [
        {"id": 1, "dogru_cevap": "A"},
        {"id": 2, "dogru_cevap": "B"},
        {"id": 3, "dogru_cevap": "C"},
    ]
    assert score_test(sorular, {1: "A", 2: "C"}) == (1, 1, 1)
    assert score_test(sorular, {}) == (0, 0, 3)
```

- [ ] **Step 2: Testleri çalıştır, başarısız olduğunu gör**

Run: `python -m pytest tests/test_tab_test.py -q`
Expected: FAIL — `ModuleNotFoundError` (dosya yok) veya `ImportError`.

- [ ] **Step 3: Uygulamayı yaz**

`components/tab_test.py` oluştur (şimdilik yalnızca saf fonksiyonlar):

```python
import random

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
```

- [ ] **Step 4: Testleri çalıştır, geçtiğini gör**

Run: `python -m pytest tests/test_tab_test.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add components/tab_test.py tests/test_tab_test.py
git commit -m "feat: add test sampling and scoring helpers"
```

---

### Task 4: `tab_test.py` — `render_tab_test` UI

**Files:**
- Modify: `components/tab_test.py`
- Test: `tests/test_tab_test.py` (smoke import)

**Interfaces:**
- Consumes: Task 2'nin `database.get_questions`, `database.get_wrong_questions`, `database.update_user_answers`; Task 3'ün `sample_questions`, `score_test`.
- Produces: `render_tab_test(api_key: str)` — app.py'nin import edeceği fonksiyon.

- [ ] **Step 1: Smoke testi yaz**

`tests/test_tab_test.py` sonuna ekle:

```python
def test_render_tab_test_exists():
    import components.tab_test
    assert hasattr(components.tab_test, "render_tab_test")
```

- [ ] **Step 2: Testi çalıştır, başarısız olduğunu gör**

Run: `python -m pytest tests/test_tab_test.py::test_render_tab_test_exists -q`
Expected: FAIL — `render_tab_test` yok.

- [ ] **Step 3: Uygulamayı yaz**

`components/tab_test.py`'ye ekle (saf fonksiyonların altına):

```python
import streamlit as st
import database

def render_tab_test(api_key: str):
    st.header("📝 Test Oluştur")
    st.caption("Kayıtlı sorularınızdan yerel bir test oluşturun ve çözün. Test tamamen yereldir, yapay zeka kullanmaz.")

    if "_test_flash" in st.session_state:
        st.success(st.session_state.pop("_test_flash"))

    phase = st.session_state.get("test_phase", "ayar")

    if phase == "ayar":
        mod = st.radio("Test Havuzu", ["Karışık", "Yanlışlar"], horizontal=True)
        havuz = database.get_wrong_questions() if mod == "Yanlışlar" else database.get_questions()
        if not havuz:
            st.info("⚠️ Bu havuzda soru bulunmuyor. Önce ➕ Soru Ekle sekmesinden soru ekleyin.")
            return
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
```

- [ ] **Step 4: Smoke testi çalıştır**

Run: `python -m pytest tests/test_tab_test.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add components/tab_test.py tests/test_tab_test.py
git commit -m "feat: add test builder and solver UI"
```

---

### Task 5: `app.py` — sekme düzeni güncellemesi

**Files:**
- Modify: `app.py`
- Modify: `tests/test_ui_smoke.py`

**Interfaces:**
- Consumes: Task 4'ün `render_tab_test(api_key)`.
- Produces: 5 sekmeli yeni düzen (Asistan / Test Oluştur / Soru Ekle / Soru Bankası / İstatistikler).

- [ ] **Step 1: Testi güncelle**

`tests/test_ui_smoke.py` içindeki import bloğuna ekle:

```python
    import components.tab_test
```

- [ ] **Step 2: Uygulamayı yaz**

`app.py` import ve sekme bloklarını güncelle:

```python
from components.tab_rag import render_tab_rag
from components.tab_test import render_tab_test
from components.tab_add_question import render_tab_add_question
from components.tab_question_bank import render_tab_question_bank
from components.tab_stats import render_tab_stats
```

```python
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
```

- [ ] **Step 3: Testleri çalıştır**

Run: `python -m pytest tests/test_ui_smoke.py -q`
Expected: PASS.

- [ ] **Step 4: Commit**

```bash
git add app.py tests/test_ui_smoke.py
git commit -m "feat: restructure tabs to Asistan and Test Olustur"
```

---

### Task 6: Soru Ekle formuna "Sizin Cevabınız" alanı

**Files:**
- Modify: `components/tab_add_question.py`
- Test: `tests/test_tab_add_question.py` (mevcut, değişmez)

**Interfaces:**
- Consumes: Task 1'in `add_question` (`kullanici_cevabi` anahtarı).
- Produces: `q_data["kullanici_cevabi"]` (None veya "A"–"E").

- [ ] **Step 1: Mevcut testlerin hâlâ geçtiğini doğrula**

Run: `python -m pytest tests/test_tab_add_question.py -q`
Expected: PASS.

- [ ] **Step 2: Uygulamayı yaz**

`components/tab_add_question.py` içinde `dogru_cevap` selectbox'unun hemen altına (col2 bloğuna) ekle:

```python
            kullanici_cevabi = st.selectbox(
                "Sizin Cevabınız",
                ["—", "A", "B", "C", "D", "E"],
                key=f"add_kullanici_cevabi{qf_suffix}",
                help="Bu soruya denemede verdiğiniz cevap (isteğe bağlı).",
            )
```

`q_data` sözlüğüne ekle:

```python
                "kullanici_cevabi": None if kullanici_cevabi == "—" else kullanici_cevabi,
```

- [ ] **Step 3: Testleri çalıştır**

Run: `python -m pytest tests/test_tab_add_question.py tests/test_ui_smoke.py -q`
Expected: PASS.

- [ ] **Step 4: Commit**

```bash
git add components/tab_add_question.py
git commit -m "feat: add optional user answer field to question form"
```

---

### Task 7: Soru Bankası'na kullanıcı cevabı ve durum sütunu

**Files:**
- Modify: `components/tab_question_bank.py`
- Test: `tests/test_ui_smoke.py` (mevcut import, değişmez)

- [ ] **Step 1: Uygulamayı yaz**

`components/tab_question_bank.py` içinde `df` oluşturulduktan sonra:

```python
        df["kullanici_cevabi"] = df["kullanici_cevabi"].fillna("-")
        df["Durum"] = df.apply(
            lambda r: "Doğru" if r["kullanici_cevabi"] == r["dogru_cevap"]
            else ("Yanlış" if r["kullanici_cevabi"] != "-" else "Cevapsız"),
            axis=1,
        )
```

`st.dataframe` kolon listesini güncelle:

```python
        st.dataframe(
            df[["id", "ders", "soru_metni", "dogru_cevap", "kullanici_cevabi", "Durum", "sinav_adi", "yil", "eklenme_tarihi"]],
            use_container_width=True
        )
```

- [ ] **Step 2: Testleri çalıştır**

Run: `python -m pytest -q`
Expected: PASS (tümü).

- [ ] **Step 3: Commit**

```bash
git add components/tab_question_bank.py
git commit -m "feat: show user answer and status in question bank"
```

---

### Task 8: Tam doğrulama

- [ ] **Step 1: Tüm testleri çalıştır**

Run: `python -m pytest -q`
Expected: 14 mevcut + yeni testlerin tamamı PASS.

- [ ] **Step 2: Uygulamayı başlat ve manuel doğrula**

Run: `streamlit run app.py`

Manuel kontrol listesi:
1. Sekmeler: 💬 Asistan, 📝 Test Oluştur, ➕ Soru Ekle, 📚 Soru Bankası, 📈 İstatistikler.
2. Asistan sekmesinde RAG aynı çalışıyor (AI çağrısı var).
3. Soru Ekle: "Sizin Cevabınız" alanı görünüyor; `—` seçilirse Cevapsız, harf seçilirse kayıt yazılıyor.
4. Test Oluştur: havuz boşsa uyarı; soru ekleyince Karışık mod slider üst sınırı toplam soru sayısı.
5. Test çöz, boş bırakılabilir, ileri/geri seçimler korunuyor.
6. Sonuç ekranı: doğru/yanlış/boş sayıları; "💾 Cevapları Güncelle" sonrası Soru Bankası'nda Durum sütunu güncelleniyor.
7. Yanlışlar modunda yalnızca yanlış cevaplı sorular çıkıyor; yanlış güncellenince havuzdan düşüyor.

- [ ] **Step 3: Son commit (varsa)**

```bash
git status
git add -A
git commit -m "chore: finalize test feature"
```
