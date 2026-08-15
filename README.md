# 🎓 Önlisans KPSS Genel Kültür RAG Çalışma Projesi

Bu proje, Önlisans KPSS Genel Kültür (Tarih, Coğrafya, Vatandaşlık, Güncel Bilgi) sınavına hazırlık sürecinde çözdüğünüz deneme sorularını verisetinize eklemenizi ve Google Gemini RAG mimarisi ile bu sorular üzerinden akıllı konu anlatımı ve çözüm analizleri almanızı sağlar.

---

## 🌟 Özellikler

1. **🤖 RAG Konu & Soru Asistanı:** 
   - Sorularınızı ve merak ettiğiniz konuları KPSS müfredatına göre öğretmen edasıyla açıklar.
   - Kaydedilen çıkmış/deneme sorularından en alakalı olanları bularak kaynak olarak sunar.
   - Soruda çözüm olmasa bile doğru cevaptan hareketle LLM üzerinden dinamik açıklama üretir.

2. **➕ Soru Ekleme:**
   - Deneme çözdükten sonra tek tek soru metni, şıklar, doğru cevap, ders ve sınav adı ekleme.
   - Hazır JSON dosyalarından toplu soru içe aktarma imkanı.

3. **📚 Soru Bankası:**
   - Kaydedilen tüm soruları filtreleme (Ders, Konu, Sınav adı arama).
   - Soruları tablo halinde inceleme ve tek tıkla silme/yönetme.

4. **📈 Gelişim & İstatistikler:**
   - Hangi dersten kaç soru eklediğinizi gösteren dairesel grafik.

---

## 🚀 Kurulum ve Çalıştırma

### 1. Bağımlılıkları Yükleme
```bash
pip install -r requirements.txt
```

### 2. Uygulamayı Başlatma
```bash
streamlit run app.py
```

### 3. API Anahtarı Tanımlama
Uygulama açıldığında sol menüden (sidebar) **Google Gemini API Key** bilginizi girin veya proje ana dizininde `.env` dosyası oluşturup ekleyin:
```env
GOOGLE_API_KEY=your_gemini_api_key_here
```

---

## 🛠️ Mimari Yapı
- **Yapısal Veri:** SQLite (`data/kpss_questions.db`)
- **Vektör Verisi:** ChromaDB (`data/chroma_db`)
- **Embedding Modeli:** Google Gemini `text-embedding-004`
- **LLM Modeli:** Google Gemini `gemini-3.5-flash`
- **Arayüz:** Streamlit
