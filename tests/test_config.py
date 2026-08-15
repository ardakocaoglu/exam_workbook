import os
import pytest
import config

def test_config_paths():
    assert "kpss_questions.db" in str(config.DATABASE_PATH)
    assert "chroma_db" in str(config.CHROMA_DB_PATH)
    assert config.EMBEDDING_MODEL == "gemini-embedding-2"
    assert config.LLM_MODEL == "gemini-3.1-flash-lite"
    assert config.DERS_LISTESI == ["Tarih", "Coğrafya", "Vatandaşlık", "Güncel Bilgi"]


def test_embedding_model_is_supported():
    deprecated = {"text-embedding-004", "text-embedding-001"}
    supported = {"gemini-embedding-001", "gemini-embedding-2", "gemini-embedding-2-preview"}
    assert config.EMBEDDING_MODEL in supported
    assert config.EMBEDDING_MODEL not in deprecated
