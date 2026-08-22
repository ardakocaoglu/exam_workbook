# Asistan Sekmesi Yenileme ve Geliştirme Tasarım Dokümanı (Spec)

**Tarih:** 2026-08-22  
**Konu:** Asistan Sekmesi "Konu Anlatımı / Sohbet" Pedagojik Tarzları, Hızlı Konu Kartları ve "Benzer Soru Üret" Manuel Soru Seçimi / Random Havuz Entegrasyonu  

---

## 1. Genel Bakış ve Amaç

Mevcut Asistan sekmesi kullanıcılara üç mod sunmaktadır:
1. **Konu Anlatımı / Sohbet**
2. **Benzer Soru Üret**
3. **Yanlış Analizi**

Ancak kullanıcı deneyiminde şu eksiklikler ve pürüzler tespit edilmiştir:
- "Konu Anlatımı / Sohbet" modunda kullanıcıya teknik RAG parametresi ("İncelenecek Soru Sayısı (Top-K)") gösterilmekte, çalışma stili seçeneği bulunmamakta ve boş ekran hissi oluşmaktadır.
- "Benzer Soru Üret" modunda örnek alınacak sorular sadece anlamsal benzerlik / rastgele çekilmekte, kullanıcının soru bankasından stilini veya konusunu beğendiği belirli soruları manuel olarak seçip "tam bu sorulara benzer sorular üret" deme imkanı bulunmamaktadır.

Bu tasarım ile:
- **Konu Anlatımı / Sohbet** moduna **4 Pedagojik Anlatım Tarzı** (Hap Bilgi, Hafıza Teknikleri/Şifreleme, Karşılaştırma/Tablo, Kapsamlı Anlatım) ve seçili derse özel **Dinamik Hızlı Konu Kartları (Çipler)** eklenir.
- **Benzer Soru Üret** moduna **Soru Bankasından Manuel Seçim Tablosu** (etkileşimli multi-select tablo) ve **Rastgele / Akıllı RAG Havuzu** seçenekleri eklenir.

---

## 2. Kullanıcı Arayüzü ve Akış Tasarımı

### 2.1. "Konu Anlatımı / Sohbet" Modu

#### A) Anlatım Tarzı Seçimi
Kullanıcı derse ve sınav türüne ek olarak öğrenme amacına göre şu 4 tarzdan birini seçer:
1. **⚡ Hap Bilgi & Püf Noktalar:** Sınavda doğrudan soru getiren kritik notlar, tuzaklar ve "dikkat" vurguları.
2. **🧠 Hafıza Teknikleri & Kodlama:** Akrostişler, pratik şifrelemeler, çağrışım hikayeleri.
3. **⚖️ Karşılaştırma & Karıştırılanlar:** Birbirine benzeyen / karıştırılan kavramların yan yana Markdown tablosu ile kıyaslanması.
4. **📖 Kapsamlı Konu Anlatımı:** Konunun sıfırdan pedagojik sırayla detaylı anlatımı.

#### B) Dinamik Hızlı Konu Kartları (Öneri Çipleri)
Seçilen derse (`Tarih`, `Coğrafya`, `Vatandaşlık`, `Güncel Bilgi`, `Türkçe`, `Matematik` vb.) göre en çok soru çıkan 4-5 popüler konu butonu ekranda gösterilir.
- *Örnek (Tarih):* `[🔥 Kurtuluş Savaşı Antlaşmaları]` `[📌 İlk Türk Devletleri Kültür & Medeniyet]` `[🏛️ Osmanlı Islahatları]` `[⚔️ I. Dünya Savaşı Cepheleri]`
- *Örnek (Coğrafya):* `[🗺️ Türkiye'nin Dağları ve Gölleri]` `[🌾 Tarım ve Hayvancılık]` `[🌧️ İklim Tipleri ve Bitki Örtüsü]` `[🏭 Türkiye'de Madenler ve Sanayi]`
- *Örnek (Vatandaşlık):* `[⚖️ Temel Hak ve Ödevler]` `[🏛️ Yasama & Yürütme Organları]` `[📜 1982 Anayasası Esasları]`
- *Örnek (Türkçe):* `[✍️ Yazım Kuralları ve Noktalama]` `[📖 Paragrafta Anlam Taktikleri]` `[🧩 Cümlenin Ögeleri]`
- *Örnek (Matematik):* `[🔢 Sayı ve Kesir Problemleri]` `[📊 Yüzde, Kâr-Zarar]` `[📐 Geometri Üçgenler]`

Kullanıcı bu butonlardan birine tıkladığında, seçilen **Anlatım Tarzı** ile birlikte konu otomatik olarak asistanın mesaj akışına gönderilir ve canlı streaming yanıt başlar. Kullanıcı dilerse alt kısımdaki `chat_input` üzerinden istediği herhangi bir konuyu da serbestçe sorabilir.

---

### 2.2. "Benzer Soru Üret" Modu

#### A) Referans Soru Belirleme Yöntemi
Kullanıcıya iki referans kaynağı seçeneği sunulur:
1. **🎲 Akıllı / Rastgele Arama Modu:**
   - Kullanıcının girdiği konuya göre veritabanından en alakalı sorular bulunur.
   - Ek olarak **`🎲 Rastgele Farklı Sorular Getir`** butonu ile soru havuzundan farklı örnekler taranabilir.
2. **🎯 Soru Bankasından Manuel Seçim Modu:**
   - Seçili Sınav Türü ve Ders filtresine uyan sorular, etkileşimli bir önizleme tablosunda (`st.dataframe` selection veya multi-select) listelenir.
   - Tabloda: `ID`, `Soru Metni (kısa önizleme)`, `Doğru Cevap`, `Sınav Adı`, `Yıl` kolonları yer alır.
   - Kullanıcı 1 veya birden fazla soruyu işaretler (tikler).

#### B) Soru Üretimi ve Kayıt
- Kullanıcı üretilmesini istediği soru sayısını belirler (Slider: 1 - 10).
- **`🚀 Seçili Sorulara / Konuya Göre Yeni Sorular Üret`** butonuna basar.
- RAG motoru referans soruların stilini, soru kökü formatını ve zorluk seviyesini inceleyerek özgün sorular üretir.
- Üretilen her soru kartında **`💾 Soru Bankasına Kaydet`** butonu yer alır. Tıklandığında veritabanına ve vektör deposuna anında kaydedilir.

---

## 3. RAG Motoru ve Prompt Mimarisi

`KPSSRAGEngine` sınıfı genişletilir:

1. **`stream_response` & `generate_response`:**
   - `anlatim_tarzi` parametresi alır (`"hap_bilgi"`, `"hafiza"`, `"karsilastirma"`, `"kapsamli"`).
   - Tarza uygun özel sistem talimatları prompt'a eklenir:
     - *Hap Bilgi:* Maddeler halinde, soru getirebilecek tuzaklar, hap notlar.
     - *Hafıza:* Şifrelemeler, akrostişler, hafıza çivileri ve hikayeleştirme.
     - *Karşılaştırma:* Markdown karşılaştırma tabloları, farklar ve benzerlikler.
     - *Kapsamlı:* Detaylı konu anlatımı, açıklamalar ve örnekler.
2. **Manuel Referans Soru Desteği:**
   - `reference_question_ids` parametresi alır.
   - Eğer kullanıcı manuel soru seçtiyse, bu sorular doğrudan veritabanından çekilip LLM bağlamına (context) "Referans Soru Formatı ve Stili" olarak eklenir.

---

## 4. Test Stratejisi

1. **Birim Testleri (`tests/test_rag_engine.py`):**
   - Farklı anlatım tarzlarının promptlara doğru yansıdığının test edilmesi.
   - Manuel `reference_question_ids` verildiğinde doğru bağlamın oluşturulduğunun doğrulanması.
2. **UI Smoke Testleri (`tests/test_ui_smoke.py`):**
   - "Konu Anlatımı / Sohbet" modunda anlatım tarzı ve hızlı konu butonlarının hata vermeden çalıştığının doğrulanması.
   - "Benzer Soru Üret" modunda manuel seçim tablosunun ve rastgele butonunun çalıştığının test edilmesi.
3. **Mevcut Regresyon Testleri:**
   - Mevcut 42 testin tamamının yeşil kalmasının sağlanması.
