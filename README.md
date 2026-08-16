# 🎓 KPSS Genel Kültür RAG Çalışma Projesi

Bu proje, KPSS Genel Kültür (Tarih, Coğrafya, Vatandaşlık, Güncel Bilgi) sınavlarına (**Önlisans, Lisans, Ortaöğretim**) hazırlık sürecinde çözdüğünüz deneme sorularını verisetinize eklemenizi ve Google Gemini RAG mimarisi ile bu sorular üzerinden akıllı konu anlatımı, benzer soru üretimi ve yanlış analizleri almanızı sağlar.

---

## 🌟 Özellikler

1. **🤖 RAG Asistanı (3 mod):**
   - **💬 Konu Anlatımı / Sohbet:** Sorularınızı ve merak ettiğiniz konuları KPSS müfredatına göre öğretmen edasıyla açıklar; en alakalı kayıtlı soruları kaynak olarak sunar.
   - **🧩 Benzer Soru Üret:** Verdiğiniz konuda, verisetinizdeki soruların stilinde **yeni** sorular üretir. Her sorunun altındaki butonla tek tıkla soru bankasına kaydedebilirsiniz. Kaydedilenler **"🤖 AI Üretimi"** etiketiyle ayrıştırılır, kendi sorularınızla karışmaz.
   - **❌ Yanlış Analizi:** Yanlış cevapladığınız sorular üzerinden zayıf konularınızı teşhis eder, önceliklendirilmiş çalışma planı önerir.
   - **Çeşitlilik:** Bir yanıtta kullanılan kaynak sorular bir sonraki aramada hariç tutulur; aynı konuyu tekrar sorduğunuzda **farklı kaynaklar** gelir. Havuz tükenirse liste otomatik baştan başlar.

2. **➕ Soru Ekleme:**
   - Deneme çözdükten sonra tek tek soru metni, şıklar, doğru cevap, KPSS grubu, ders ve sınav adı ekleme.
   - Hazır JSON dosyalarından toplu soru içe aktarma imkanı.

3. **📝 Test Oluştur:**
   - Havuz modları: **Karışık**, **Yanlışlar**, **Yanlışlar + Çözülmemişler**.
   - KPSS grubu ve ders filtreleriyle havuzu daraltma.
   - Tamamen yerel çalışır, yapay zeka kullanmaz.

4. **📚 Soru Bankası:**
   - Kaydedilen tüm soruları filtreleme (KPSS Grubu, Ders, Sınav adı arama).
   - Soruları tablo halinde inceleme ve tek tıkla silme/yönetme.

5. **📈 Gelişim & İstatistikler:**
   - Ders ve KPSS grubu bazlı dağılım grafikleri.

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
- **Embedding Modeli:** Google Gemini `gemini-embedding-2`
- **LLM Modeli:** Google Gemini `gemini-3.1-flash-lite`
- **Arayüz:** Streamlit

---

## ℹ️ Notlar
- Mevcut sorularınız otomatik olarak **Önlisans** grubuna atanır; yeni ekleyeceğiniz sorularda grubu seçebilirsiniz.
- SQLite ve ChromaDB kayıt sayıları uyuşmadığında Asistan sekmesinde **"Vektör Deposunu Yeniden İndeksle"** seçeneği görünür (API anahtarı gerekir).
