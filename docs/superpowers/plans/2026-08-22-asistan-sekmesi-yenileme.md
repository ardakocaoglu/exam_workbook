# Asistan Sekmesi Yenileme ve Geliştirme Uygulama Planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Asistan sekmesinde "Konu Anlatımı / Sohbet" moduna 4 pedagojik anlatım tarzı ve hızlı konu butonları eklemek; "Benzer Soru Üret" moduna ise Soru Bankasından manuel seçim tablosu ve rastgele havuz yenileme yeteneği kazandırmak.

**Architecture:** `config.py` içinde anlatım tarzları ve derse özel hızlı konular tanımlanır; `rag_engine.py` içinde seçilen anlatım tarzına ve manuel referans soru ID'lerine göre prompt bağlamı dinamik üretilir; `components/tab_rag.py` arayüzü yeni bileşenler ve etkileşimli seçim tablosuyla güncellenir.

**Tech Stack:** Python 3.14, Streamlit, Google GenAI SDK (`gemini-3.1-flash-lite`, `gemini-embedding-2`), ChromaDB, SQLite3, pytest.

## Global Constraints
- Mevcut tüm SQLite ve ChromaDB veritabanı yapısı geriye dönük uyumlu kalmalıdır.
- Canlı streaming yanıt üretimi korunmalıdır.
- Tüm testler (`pytest`) yeşil olmalıdır.

---

### Task 1: `config.py` İçine Anlatım Tarzları ve Hızlı Konu Haritası Eklenmesi

**Files:**
- Modify: `config.py`
- Test: `tests/test_config.py`

**Interfaces:**
- Produces: `config.ANLATIM_TARZLARI`, `config.HIZLI_KONULAR`

- [ ] **Step 1: Write test in `tests/test_config.py`**

```python
def test_anlatim_tarzlari_and_hizli_konular():
    assert hasattr(config, "ANLATIM_TARZLARI")
    assert len(config.ANLATIM_TARZLARI) == 4
    assert hasattr(config, "HIZLI_KONULAR")
    assert "Tarih" in config.HIZLI_KONULAR
    assert "Coğrafya" in config.HIZLI_KONULAR
```

- [ ] **Step 2: Run test to verify failure**

Run: `pytest tests/test_config.py::test_anlatim_tarzlari_and_hizli_konular`  
Expected: FAIL (AttributeError)

- [ ] **Step 3: Implement in `config.py`**

```python
ANLATIM_TARZLARI = {
    "hap_bilgi": "⚡ Hap Bilgi & Püf Noktalar",
    "hafiza": "🧠 Hafıza Teknikleri & Kodlama",
    "karsilastirma": "⚖️ Karşılaştırma & Karıştırılanlar",
    "kapsamli": "📖 Kapsamlı Konu Anlatımı"
}

HIZLI_KONULAR = {
    "Tarih": [
        "🔥 Kurtuluş Savaşı Antlaşmaları",
        "📌 İlk Türk Devletleri Kültür & Medeniyet",
        "🏛️ Osmanlı Islahatları ve Fermanlar",
        "⚔️ I. Dünya Savaşı ve Cepheler",
        "📜 Lozan Antlaşması ve İnkılaplar"
    ],
    "Coğrafya": [
        "🗺️ Türkiye'nin Dağları, Ovaları ve Platoları",
        "🌧️ İklim Tipleri, Rüzgarlar ve Yağış",
        "🌾 Tarım Ürünleri ve Hayvancılık",
        "🏭 Madenler ve Enerji Kaynakları",
        "👥 Türkiye'nin Nüfus ve Yerleşme Dağılımı"
    ],
    "Vatandaşlık": [
        "⚖️ Temel Hukuk Kavramları & Normlar Hiyerarşisi",
        "📜 1982 Anayasası Temel İlkeleri",
        "🏛️ Yasama (TBMM) ve Görevleri",
        "👔 Yürütme (Cumhurbaşkanlığı & Bakanlıklar)",
        "⚖️ Yargı Organları ve Yüksek Mahkemeler"
    ],
    "Güncel Bilgi": [
        "🌍 Uluslararası Kuruluşlar (BM, NATO, AB vb.)",
        "🏆 Önemli Kültür, Sanat ve Spor Olayları",
        "🚀 Türkiye'nin Yerli & Milli Projeleri",
        "🏛️ UNESCO Dünya Mirası Listesindeki Eserlerimiz"
    ],
    "Türkçe / Dil Bilgisi": [
        "✍️ Yazım Kuralları ve Büyük Harflerin Kullanımı",
        "📍 Noktalama İşaretleri Taktikleri",
        "📖 Paragrafta Anlam ve Ana Düşünce Çıkarma",
        "🧩 Cümlenin Ögeleri ve Cümle Türleri"
    ],
    "Matematik / Geometri": [
        "🔢 Sayı ve Kesir Problemleri",
        "📊 Yüzde, Kâr-Zarar ve Karışım Problemleri",
        "⏱️ Hız ve Hareket Problemleri",
        "📐 Üçgende Açılar ve Özel Üçgenler"
    ]
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_config.py`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add config.py tests/test_config.py
git commit -m "feat: add ANLATIM_TARZLARI and HIZLI_KONULAR to config"
```

---

### Task 2: `rag_engine.py` İçinde Anlatım Tarzı ve Manuel Referans Soru Desteği

**Files:**
- Modify: `rag_engine.py`
- Test: `tests/test_rag_engine.py`

**Interfaces:**
- `KPSSRAGEngine.stream_response(..., anlatim_tarzi="hap_bilgi", manual_ref_ids=None)`
- `KPSSRAGEngine.generate_response(..., anlatim_tarzi="hap_bilgi", manual_ref_ids=None)`

- [ ] **Step 1: Write test in `tests/test_rag_engine.py`**

```python
@patch("rag_engine.genai.Client")
@patch("rag_engine.KPSSVectorStore")
def test_anlatim_tarzi_prompt_customization(mock_vstore_cls, mock_genai_cls):
    mock_vstore_inst = MagicMock()
    mock_vstore_cls.return_value = mock_vstore_inst
    mock_vstore_inst.search_similar.return_value = []

    mock_genai_inst = MagicMock()
    mock_genai_cls.return_value = mock_genai_inst
    mock_response = MagicMock()
    mock_response.text = "Hap bilgi yanıtı"
    mock_genai_inst.models.generate_content.return_value = mock_response

    engine = rag_engine.KPSSRAGEngine(vector_store=mock_vstore_inst)
    res = engine.generate_response(
        user_query="Lozan Barış Antlaşması",
        api_key="fake",
        mode="sohbet",
        anlatim_tarzi="hap_bilgi"
    )
    prompt_sent = mock_genai_inst.models.generate_content.call_args.kwargs["contents"][0]
    assert "Hap Bilgi" in prompt_sent or "püf nokta" in prompt_sent.lower()
```

- [ ] **Step 2: Run test to verify failure**

Run: `pytest tests/test_rag_engine.py::test_anlatim_tarzi_prompt_customization`  
Expected: FAIL

- [ ] **Step 3: Implement in `rag_engine.py`**

Prompt şablonlarını anlatım tarzlarına göre dinamikleştirelim:
```python
ANLATIM_PROMPTLARI = {
    "hap_bilgi": "Kullanıcıya konuyu HAP BİLGİ & PÜF NOKTALAR formatında anlat: Uzun paragraflardan kaçın, sınavda soru getirebilecek en kritik 5-8 maddeyi, tuzak noktaları ve dikkat edilmesi gerekenleri madde madde sun.",
    "hafiza": "Kullanıcıya konuyu HAFIZA TEKNİKLERİ & KODLAMA formatında anlat: Konudaki önemli isimleri, antlaşmaları, sıralamaları akılda kalıcı akrostişler, kısaltmalar, pratik şifreler ve çağrışım hikayeleriyle kodlayarak öğret.",
    "karsilastirma": "Kullanıcıya konuyu KARŞILAŞTIRMA & KARIŞTIRILAN KAVRAMLAR formatında anlat: Konuda birbiriyle sıkça karıştırılan terimleri ve kavramları yan yana Markdown Tablosu oluşturarak ayırt edici farklarıyla göster.",
    "kapsamli": "Kullanıcıya konuyu KAPSAMLI & DETAYLI DERS ANLATIMI formatında anlat: Konunun neden-sonuç ilişkilerini, tarihsel/coğrafi/hukuki arka planını pedagojik ve anlaşılır bir sırayla ayrıntılı açıkla."
}
```

Manuel referans sorular (`manual_ref_ids`) verildiğinde:
```python
if manual_ref_ids:
    ref_questions = [database.get_question_by_id(qid) for qid in manual_ref_ids if database.get_question_by_id(qid)]
    context_str = "\n\n".join(
        f"--- KULLANICININ SEÇTİĞİ REFERANS SORU #{idx} ({q.get('sinav_adi', '')} {q.get('yil', '')}) ---\n{format_question_doc(q)}"
        for idx, q in enumerate(ref_questions, 1)
    )
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_rag_engine.py`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add rag_engine.py tests/test_rag_engine.py
git commit -m "feat: add pedagogical modes and manual question ref support to rag_engine"
```

---

### Task 3: `components/tab_rag.py` Arayüzünün Yenilenmesi

**Files:**
- Modify: `components/tab_rag.py`
- Test: `tests/test_ui_smoke.py`

**Interfaces:**
- Anlatım Tarzı seçimi (`st.segmented_control` / `st.radio`)
- Dinamik Hızlı Konu Kartları butonları
- Benzer Soru modunda "Otomatik/Rastgele" vs "Manuel Seçim Tablosu"

- [ ] **Step 1: Write UI test in `tests/test_ui_smoke.py`**

```python
def test_tab_rag_ui(tmp_path, monkeypatch):
    db_file = tmp_path / "smoke_rag.db"
    database.init_db(db_file)
    database.add_question({
        "ders": "Tarih",
        "soru_metni": "Amasya Genelgesi nerede imzalandı?",
        "dogru_cevap": "A",
        "sinav_turu": "KPSS Lisans",
        "sinav_adi": "Lisans KPSS"
    }, db_path=db_file)
    monkeypatch.setattr(config, "DATABASE_PATH", db_file)

    def app_fn():
        from components.tab_rag import render_tab_rag
        render_tab_rag("fake-api-key")

    at = AppTest.from_function(app_fn)
    at.run()
    assert not at.exception
```

- [ ] **Step 2: Run test to verify failure or current state**

Run: `pytest tests/test_ui_smoke.py`

- [ ] **Step 3: Implement in `components/tab_rag.py`**

1. **"Konu Anlatımı / Sohbet" modunda:**
   - Üst kısımda `selected_tarz = st.radio("Anlatım Tarzı", list(config.ANLATIM_TARZLARI.keys()), format_func=lambda k: config.ANLATIM_TARZLARI[k], horizontal=True)`
   - Eğer henüz mesaj yoksa (`not st.session_state.messages`), `config.HIZLI_KONULAR.get(selected_ders, [])` üzerinden 4-5 adet konu butonu (`st.button`) gösterilir.
   - Butona basıldığında soru doğrudan sohbet girdisi olarak gönderilir.

2. **"Benzer Soru Üret" modunda:**
   - Seçim yöntemi: `ref_mode = st.radio("Referans Kaynağı", ["🎲 Akıllı / Rastgele Arama", "🎯 Soru Bankasından Kendim Seçeceğim"], horizontal=True)`
   - "🎯 Soru Bankasından Kendim Seçeceğim" seçildiğinde:
     - Filtrelenmiş sorular `st.dataframe` ile gösterilir veya `st.multiselect` ile seçtirilir.
     - `manual_ref_ids = [qid for qid in selected_ids]`
   - "🎲 Akıllı / Rastgele Arama" seçildiğinde:
     - `🎲 Rastgele Soruları Yenile` butonu eklenir (session state'deki `rag_used_ids` sıfırlanır / havuz karıştırılır).
   - "🚀 Seçili Sorulara / Konuya Göre Yeni Soru Üret" butonu ile sorular üretilir.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_ui_smoke.py`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add components/tab_rag.py tests/test_ui_smoke.py
git commit -m "feat: redesign tab_rag with teaching styles, topic chips, and reference selection table"
```

---

### Task 4: Bütünleşik Testler ve Doğrulama

**Files:**
- Test: `tests/`

- [ ] **Step 1: Run all test suite**

Run: `pytest`  
Expected: All 42+ tests pass.

- [ ] **Step 2: Commit all remaining cleanups**

```bash
git status
git commit -m "chore: finalize assistant tab improvements"
```
