# Design Specification: Kullanıcı Cevabı Kaydı & Test Oluştur Sekmesi

**Tarih:** 2026-08-15  
**Durum:** Onaylandı (tasarım görüşmeleri sonrası)  
**Proje Dizin Yolu:** `C:\Users\Arda Kocaoglu\Desktop\GenelKulturCalismaProjesi`  

---

## 1. Genel Bakış ve Amaç

Mevcut uygulamada kullanıcı, deneme sorularını verisetine ekleyebilir ve RAG asistanı ile konu çalışabilir. Bu güncelleme iki yetenek ekler:

1. **Kullanıcının kendi verdiği cevabın kaydedilmesi:** Her soru için kullanıcının verdiği şık (`kullanici_cevabi`) saklanır. Bu değer, Soru Ekle formundan isteğe bağlı olarak girilebilir veya Test Oluştur akışındaki çözümlerden güncellenir.
2. **Test Oluştur sekmesi:** Kullanıcı kayıtlı sorulardan yerel (yapay zekasız) bir test oluşturur, tek tek çözer, sonucu görür ve isterse verisetindeki cevaplarını günceller.

Test havuzları iki modda çalışır: **Yanlışlar** (sadece yanlış yapılan sorular) ve **Karışık** (tüm sorular). Soru sayısı, seçilen havuzun büyüklüğüyle sınırlanır.

---

## 2. Sistem Mimarisi ve Bileşen Değişiklikleri

```text
GenelKulturCalismaProjesi/
├── app.py                          # DEĞİŞİR: 5 sekme, tab1 "Asistan" + yeni "Test Oluştur"
├── database.py                     # DEĞİŞİR: kullanici_cevabi kolonu + yeni fonksiyonlar
├── components/
│   ├── tab_rag.py                  # DEĞİŞMEZ (Asistan içinde aynen kullanılır)
│   ├── tab_test.py                 # YENİ: Test Oluştur sekmesi
│   ├── tab_add_question.py         # DEĞİŞİR: "Sizin Cevabınız" isteğe bağlı alan
│   ├── tab_question_bank.py        # DEĞİŞİR: kullanici_cevabi + Durum sütunu
│   └── tab_stats.py                # DEĞİŞMEZ
├── rag_engine.py                   # DEĞİŞMEZ
└── vector_store.py                 # DEĞİŞMEZ
```

---

## 3. Veri Modeli ve Göç (Migration)

### 3.1. `questions` Tablosu Yeni Kolon

| Kolon Adı | Veri Tipi | Kısıtlama | Açıklama |
|---|---|---|---|
| `kullanici_cevabi` | TEXT | NULLABLE | Kullanıcının verdiği şık (`A`–`E`) veya `NULL` (cevaplanmadı) |

`database.init_db()` içine hafif göç eklenir: kolon mevcut değilse `ALTER TABLE questions ADD COLUMN kullanici_cevabi TEXT`. Mevcut kayıtlar etkilenmez (yeni kolon `NULL` olur → "Cevapsız").

### 3.2. Durum Tanımları

- **Yanlış** = `kullanici_cevabi` dolu AND `kullanici_cevabi != dogru_cevap`
- **Doğru** = `kullanici_cevabi` dolu AND `kullanici_cevabi = dogru_cevap`
- **Cevapsız** = `kullanici_cevabi` IS NULL

---

## 4. Veritabanı Katmanı (`database.py`)

Yeni fonksiyonlar (mevcut CRUD korunur):

| Fonksiyon | Davranış |
|---|---|
| `update_user_answer(q_id, cevap)` | Tek sorunun `kullanici_cevabi` değerini yazar; `None`/boş verilirse `NULL` yapar. |
| `update_user_answers({q_id: cevap})` | Toplu güncelleme (test sonundaki "Cevapları Güncelle" için). Tek bir transaction içinde uygulanır. |
| `get_wrong_questions()` | Yalnızca yanlış cevaplanmış soruların listesi (dizi + sayı). |

Havuz büyüklüğü: Karışık → mevcut `get_questions()`; Yanlışlar → `get_wrong_questions()`. Ek yeni sorgu gerekmez.

---

## 5. Sekme Yapısı (`app.py`)

5 sekme, sırayla:

1. **💬 Asistan** — mevcut RAG Konu Asistanı (`render_tab_rag`) aynen; içine alt seçenek konmaz. Sekme adı "🤖 RAG Konu Asistanı" → "💬 Asistan" olarak değişir.
2. **📝 Test Oluştur** — yeni `render_tab_test(api_key)`. (AI çağrısı yapmaz; `api_key` parametresi tutarlılık için imzada durur.)
3. **➕ Soru Ekle** — mevcut + "Sizin Cevabınız" alanı.
4. **📚 Soru Bankası** — mevcut + kullanıcı cevabı/durum sütunu.
5. **📈 İstatistikler** — değişmez.

---

## 6. Test Oluştur Sekmesi (`components/tab_test.py`)

Üç ekran durumu `st.session_state` ile yönetilir: `ayar`, `cozum`, `sonuc`.

### 6.1. Ayar Ekranı
- Radyo: **Yanlışlar** / **Karışık**.
- Slider "Soru Sayısı": `min=1`, `max=havuz büyüklüğü`.
  - Karışık: havuz = tüm sorular (`get_questions()`).
  - Yanlışlar: havuz = yanlış sorular (`get_wrong_questions()`).
- Havuz boşsa bilgi mesajı gösterilir, "🚀 Testi Başlat" devre dışı kalır.
- "🚀 Testi Başlat": havuzdan `random.sample` ile N soru çekilir ve karıştırılır; `session_state`'te saklanır.

### 6.2. Çözüm Ekranı
- Soru sayaç (örn. `3/10`), soru metni, şıklar (radio A–E, varsayılan seçimsiz = boş bırakılabilir).
- Butonlar: "⬅️ Önceki" / "➡️ Sonraki"; son soruda "🏁 Testi Bitir".
- Cevaplar `session_state` sözlüğünde `{q_id: cevap}` olarak tutulur; ileri/geri gezinmede korunur.
- Yapay zeka çağrısı yok; tamamen yerel.

### 6.3. Sonuç Ekranı
- Özet metrikler: Doğru / Yanlış / Boş sayıları.
- Soru listesi: her satırda doğru cevap ve kullanıcının cevabı, ✓/✗ işaretli.
- **"💾 Cevapları Güncelle"** butonu: `update_user_answers()` ile **yalnızca cevaplanan** soruların `kullanici_cevabi`'ni yazar; boş bırakılanların eski kaydı korunur. Başarı mesajı gösterilir.
- "🔄 Yeni Test" butonu: `session_state` temizlenir, ayar ekranına dönülür.

### 6.4. Testlenebilir Saf Fonksiyonlar
`tab_test.py` içinde modüldüzeyinde saf fonksiyonlar bulunur:
- `sample_questions(havuz: list, n: int) -> list` — rastgele örnekleme.
- `score_test(sorular: list, cevaplar: dict) -> (dogru, yanlis, bos)` — sonuç hesaplama.

---

## 7. Soru Ekle Formu Değişikliği (`tab_add_question.py`)

- Yeni isteğe bağlı alan: **"Sizin Cevabınız"** selectbox `["—", "A", "B", "C", "D", "E"]`, varsayılan `—`.
- `—` seçilirse `kullanici_cevabi=None` (Cevapsız) kaydedilir; diğer seçimlerde şık harfi kaydedilir.
- Doğru cevap şıkkının dolu olması doğrulaması (`validate_question_input`) aynen korunur.
- `add_question` veri sözlüğüne `kullanici_cevabi` anahtarı eklenir (yoksa `None`). `database.add_question` INSERT listesine `kullanici_cevabi` kolonu da eklenir ve `None` → SQL `NULL` olarak yazılır.

---

## 8. Soru Bankası Değişikliği (`tab_question_bank.py`)

DataFrame'e iki sütun eklenir:
- `kullanici_cevabi` — kayıtlı kullanıcı cevabı (yoksa `-`).
- **Durum** — hesaplanır: `Doğru` / `Yanlış` / `Cevapsız`.

---

## 9. Hata Yönetimi

- Havuz boşsa: bilgi mesajı + başlatma engeli (sorun yaşanmaz).
- Soru sayısı havuzdan büyük olamaz: slider `max` değeri havuz büyüklüğüne bağlanır.
- `update_user_answers`: toplu işlem tek transaction; hata durumunda geri alınır (rollback) ve UI'a hata mesajı gösterilir.

---

## 10. Test Stratejisi

- `tests/test_database.py` + yeni: `update_user_answer`, `update_user_answers` (toplu + boş korunur), `get_wrong_questions` (doğru/yanlış/cevapsız ayrımı), migration (kolon eklenmesi).
- `tests/test_tab_test.py` (yeni): `sample_questions`, `score_test` saf fonksiyonları.
- `tests/test_ui_smoke.py`: `components.tab_test` import'unu kapsar.
- Mevcut testler (14) kırılmamalı.

---

## 11. Kapsam Dışı (YAGNI)

- Test geçmişi / çözüm denemesi tarihçesi kaydı yok.
- İstatistikler sekmesine yanlış/doğru dağılımı eklenmiyor (bu güncellemede).
- Test sonuçlarının AI ile açıklanması yok.
- `vector_store.py` / `rag_engine.py` değişmiyor.
