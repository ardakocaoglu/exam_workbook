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

DERS_LISTESI = ["Tarih", "Coğrafya", "Vatandaşlık", "Güncel Bilgi"]

KPSS_GRUPLARI = ["Önlisans", "Lisans", "Ortaöğretim"]

# Asistanın ürettiği soruların soru bankasında ayırt edilmesi için kullanılan etiket
AI_SINAV_ADI = "🤖 AI Üretimi"

def get_api_key(custom_key: str = None) -> str:
    """Retrieve API key from explicit argument, environment variable, or return empty."""
    if custom_key and custom_key.strip():
        return custom_key.strip()
    return os.getenv("GOOGLE_API_KEY", "").strip()
