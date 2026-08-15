# Design Specification: Önlisans KPSS Genel Kültür RAG Çalışma Projesi

**Tarih:** 2026-08-03  
**Durum:** Onaylandı  
**Proje Dizin Yolu:** `C:\Users\Arda Kocaoglu\Desktop\GenelKulturCalismaProjesi`  

---

## 1. Genel Bakış ve Amaç
Bu proje, Önlisans KPSS Genel Kültür (Tarih, Coğrafya, Vatandaşlık/Güncel Bilgiler) sınavına hazırlık sürecinde çözülen deneme ve çıkmış soruları adım adım bir verisetine eklemeyi, bu verisetini bir RAG (Retrieval-Augmented Generation) mimarisi ile indekslemeyi ve kullanıcıya dinamik konu anlatımı, çözüm analizleri ve soru sorgulama imkanı sunan bir Streamlit web uygulamasını hedeflemektedir.

Kullanıcı deneme çözdükçe soruları tek tek veya toplu olarak sisteme ekler. Soru girerken çözüm açıklaması yazmak zorunlu değildir; RAG asistanı soru metni, şıklar ve doğru cevap bilgilerini kullanarak LLM üzerinden açıklama ve çözüm üretebilir.

---

## 2. Sistem Mimarisi ve Bileşenler

```text
GenelKulturCalismaProjesi/
├── app.py                      # Streamlit Ana Giriş Noktası & Sekme/Navigasyon Yönetimi
├── config.py                   # Sabitler, Ayarlar ve API Anahtarı Doğrulaması
├── database.py                 # SQLite Veritabanı (CRUD İşlemleri ve İstatistikler)
├── vector_store.py             # ChromaDB İndeksleme ve Vektör Araması (Google Embeddings)
├── rag_engine.py               # Gemini RAG Asistanı ve Prompt Mühendisliği
├── components/                 # Streamlit UI Sekmeleri
│   ├── tab_rag.py              # RAG Sohbet Ekranı (Konu & Soru Asistanı)
│   ├── tab_add_question.py     # Soru Ekleme Formu (Tekli Form & Toplu JSON)
│   ├── tab_question_bank.py    # Soru Bankası Tablosu, Filtreleme ve Yönetim
│   └── tab_stats.py            # İstatistik ve Dağılım Grafikleri
├── data/                       # Yerel Veri Deposu (Otomatik oluşturulur)
│   ├── kpss_questions.db       # SQLite veritabanı dosyası
│   └── chroma_db/              # ChromaDB kalıcı vektör indeksi
├── requirements.txt            # Python Bağımlılıkları
└── README.md                   # Kurulum ve Çalıştırma Talimatları
```

---

## 3. Veritabanı ve Şema Tasarımı

### 3.1. SQLite Veritabanı (`questions` Tablosu)
Soruların tüm yapısal verileri `data/kpss_questions.db` dosyasında saklanır:

| Kolon Adı | Veri Tipi | Kısıtlama | Açıklama |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Soru benzersiz kimliği |
| `ders` | TEXT | NOT NULL | Ders kategorisi (`Tarih`, `Coğrafya`, `Vatandaşlık`) |
| `konu` | TEXT | NOT NULL | Konu başlığı (Örn: *Osmanlı Islahatları*, *Türkiye İklimi*) |
| `soru_metni` | TEXT | NOT NULL | Soru kökü ve metni |
| `sik_a` | TEXT | NULLABLE | A Şıkkı |
| `sik_b` | TEXT | NULLABLE | B Şıkkı |
| `sik_c` | TEXT | NULLABLE | C Şıkkı |
| `sik_d` | TEXT | NULLABLE | D Şıkkı |
| `sik_e` | TEXT | NULLABLE | E Şıkkı |
| `dogru_cevap` | TEXT | NOT NULL | Doğru şık (`A`, `B`, `C`, `D`, `E`) |
| `cozum` | TEXT | NULLABLE (Opsiyonel) | Varsa ek not veya çözüm açıklaması |
| `sinav_adi` | TEXT | NULLABLE | Sınav / Deneme Adı (Örn: *2022 Önlisans KPSS*) |
| `yil` | INTEGER | NULLABLE | Sınav Yılı (Örn: 2022) |
| `eklenme_tarihi`| TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | Otomatik eklenme zamanı |

### 3.2. ChromaDB Vektör Koleksiyonu (`kpss_qa_collection`)
Soruların vektör temsilcileri `data/chroma_db` klasöründe tutulur:

- **Embedding Modeli:** Google Gemini `text-embedding-004` (768 boyutlu).
- **Vektörleştirilen Metin Formatı:**
  `Ders: {ders} | Konu: {konu} | Soru: {soru_metni} | Şıklar: A) {sik_a} B) {sik_b} C) {sik_c} D) {sik_d} E) {sik_e} | Doğru Cevap: {dogru_cevap}`
- **Metadata:**
  `{"db_id": id, "ders": ders, "konu": konu, "sinav_adi": sinav_adi, "yil": yil}`

---

## 4. RAG Akışı ve Prompt Mühendisliği

1. **Kullanıcı Sorgusu:** Kullanıcı sohbet ekranında soru sorar (Örn: *"Osmanlı Duraklama Dönemi Islahatçıları ile ilgili çıkan soruları getir ve konuyu özetle"*).
2. **Semantik Arama:** Sorgu `text-embedding-004` ile vektörleştirilir, ChromaDB üzerinde `ders` ve `konu` filtreleri uygulanarak en alakalı $K$ adet ($K=3..5$) soru çekilir.
3. **LLM Yanıt Üretimi:** Alınan sorular ve doğru cevaplar context olarak Gemini Flash modeline verilir. Model:
   - İlgili soruların doğru şıklarını ve neden doğru olduğunu açıklar.
   - Soruyla ilişkili KPSS Genel Kültür püf noktalarını ve akılda tutma ipuçlarını sunar.
   - Kullanıcıya benzer tipte yeni bir KPSS soru örneği üretebilir.

---

## 5. Kullanıcı Arayüzü Sekmeleri (Streamlit)

1. 🤖 **RAG Asistanı:**
   - İnteraktif sohbet ekranı (`st.chat_message`, `st.chat_input`).
   - Filtreleme seçenekleri (Ders seçimi, Konu filtresi, Benzer soru sayısı).
   - Yanıtta kullanılan soru kaynaklarının açık kartlar (expanders) halinde gösterilmesi.

2. ➕ **Soru Ekle:**
   - **Tekli Ekleme Formu:** Ders, Konu, Soru Metni, Şıklar (A-E), Doğru Cevap, Sınav/Deneme Adı, Yıl.
   - Form gönderildiğinde eşzamanlı olarak hem SQLite veritabanına hem ChromaDB vektör deposuna kaydetme.
   - **Toplu JSON Ekleme:** Hazır soru listelerini bir kerede yükleme imkanı.

3. 📚 **Soru Bankası:**
   - Tüm soruları arama ve filtreleme destekli veri tablosu (`st.dataframe`).
   - Soru detaylarını görüntüleme, düzenleme veya silme (SQLite + ChromaDB senkronize silme).

4. 📈 **İstatistikler:**
   - Toplam soru sayısı metrik kartları.
   - Ders bazlı soru dağılımı (Pie chart).
   - Konu bazlı soru sayıları (Bar chart).

---

## 6. Hata Yönetimi ve Kalıcılık
- **API Anahtarı Kontrolü:** `GOOGLE_API_KEY` `.env` dosyasından veya Streamlit yan menüsünden (sidebar) girilebilir. Eksikse kullanıcıya uyarı gösterilir.
- **Veritabanı Senkronizasyonu:** Bir soru silindiğinde hem SQLite kaydı hem de karşılık gelen ChromaDB vektör kimliği silinir.
- **Null / Boş Şık Yönetimi:** Şıkları olmayan açık uçlu bilgi soruları da sistem tarafından desteklenir.
