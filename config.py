import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).parent.resolve()
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

DATABASE_PATH = DATA_DIR / "kpss_questions.db"
CHROMA_DB_PATH = DATA_DIR / "chroma_db"

EMBEDDING_MODEL = "gemini-embedding-2"
LLM_MODEL = "gemini-3.1-flash-lite"

DERS_LISTESI = [
    "Tarih",
    "Coğrafya",
    "Vatandaşlık",
    "Güncel Bilgi",
    "Türkçe / Dil Bilgisi",
    "Matematik / Geometri",
    "Mantık (Sözel / Sayısal)",
    "Felsefe / Din Kültürü",
    "Fen Bilimleri (Fizik/Kimya/Biyoloji)",
    "Yabancı Dil (İngilizce vb.)",
    "Eğitim Bilimleri",
    "Alan / Meslek Bilgisi",
]

SINAV_TURLERI = [
    "KPSS Lisans",
    "KPSS Önlisans",
    "KPSS Ortaöğretim",
    "KPSS ÖABT (Alan Bilgisi)",
    "KPSS DHBT",
    "YKS (TYT)",
    "YKS (AYT)",
    "YKS (YDT)",
    "YÖKDİL",
    "YDS / e-YDS",
    "ALES",
    "DGS",
    "MSÜ",
    "EKPSS",
    "TUS",
    "DUS",
    "EUS",
    "İSG",
    "Kaymakamlık",
    "Hakimlik / Savcılık",
    "Sayıştay",
    "PMYO / PAEM",
    "JSGA",
    "MEB EKYS",
    "Diğer / Kurum Sınavı",
]

# Geriye dönük uyumluluk için alias
KPSS_GRUPLARI = SINAV_TURLERI

# Soru ekle ekranında hızlı seçim için hazır Sınav / Deneme adları
VARSAYILAN_SINAV_DENEME_ADLARI = [
    "Önlisans KPSS",
    "Lisans KPSS",
    "Ortaöğretim KPSS",
    "2024 KPSS Lisans",
    "2024 KPSS Önlisans",
    "2024 KPSS Ortaöğretim",
    "2023 KPSS Lisans",
    "2022 KPSS Önlisans",
    "2022 KPSS Ortaöğretim",
    "YKS (TYT) Denemesi",
    "YKS (AYT) Denemesi",
    "YÖKDİL Denemesi",
    "YDS Denemesi",
    "ALES Çıkmış / Deneme",
    "DGS Çıkmış / Deneme",
    "MSÜ Denemesi",
]

# Asistanın ürettiği soruların soru bankasında ayırt edilmesi için kullanılan etiket
AI_SINAV_ADI = "🤖 AI Üretimi"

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

def get_api_key(custom_key: str = None) -> str:
    """Retrieve API key from explicit argument, environment variable, or return empty."""
    if custom_key and custom_key.strip():
        return custom_key.strip()
    return os.getenv("GOOGLE_API_KEY", "").strip()

