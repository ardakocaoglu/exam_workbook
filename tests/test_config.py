import os
import pytest
import config

def test_config_paths():
    assert "kpss_questions.db" in str(config.DATABASE_PATH)
    assert "chroma_db" in str(config.CHROMA_DB_PATH)
    assert config.EMBEDDING_MODEL == "gemini-embedding-2"
    assert config.LLM_MODEL == "gemini-3.1-flash-lite"
    for core_ders in ["Tarih", "Coğrafya", "Vatandaşlık", "Güncel Bilgi"]:
        assert core_ders in config.DERS_LISTESI
    assert "KPSS Lisans" in config.SINAV_TURLERI
    assert "KPSS Önlisans" in config.SINAV_TURLERI
    assert "KPSS Ortaöğretim" in config.SINAV_TURLERI
    assert "YKS (TYT)" in config.SINAV_TURLERI
    assert "YÖKDİL" in config.SINAV_TURLERI
    assert "Önlisans KPSS" in config.VARSAYILAN_SINAV_DENEME_ADLARI
    assert "Lisans KPSS" in config.VARSAYILAN_SINAV_DENEME_ADLARI
    assert "Ortaöğretim KPSS" in config.VARSAYILAN_SINAV_DENEME_ADLARI

def test_embedding_model_is_supported():
    deprecated = {"text-embedding-004", "text-embedding-001"}
    supported = {"gemini-embedding-001", "gemini-embedding-2", "gemini-embedding-2-preview"}
    assert config.EMBEDDING_MODEL in supported
    assert config.EMBEDDING_MODEL not in deprecated

def test_anlatim_tarzlari_and_hizli_konular():
    assert hasattr(config, "ANLATIM_TARZLARI")
    assert len(config.ANLATIM_TARZLARI) == 4
    assert hasattr(config, "HIZLI_KONULAR")
    assert "Tarih" in config.HIZLI_KONULAR
    assert "Coğrafya" in config.HIZLI_KONULAR

