import pytest
from streamlit.testing.v1 import AppTest
import database
import config

def test_imports():
    import app
    import components.tab_rag
    import components.tab_test
    import components.tab_add_question
    import components.tab_question_bank
    import components.tab_stats
    assert hasattr(app, "main")

def test_tab_add_question_ui(tmp_path, monkeypatch):
    db_file = tmp_path / "smoke_add.db"
    database.init_db(db_file)
    monkeypatch.setattr(config, "DATABASE_PATH", db_file)

    def app_fn():
        from components.tab_add_question import render_tab_add_question
        render_tab_add_question("")

    at = AppTest.from_function(app_fn)
    at.run()
    assert not at.exception
    # Check that Sınav Türü and Sınav / Deneme Adı selectboxes are present
    assert any("Sınav Türü" in s.label for s in at.selectbox)
    assert any("Sınav / Deneme Adı" in s.label for s in at.selectbox)

def test_tab_question_bank_ui(tmp_path, monkeypatch):
    db_file = tmp_path / "smoke_bank.db"
    database.init_db(db_file)
    database.add_question({
        "ders": "Tarih",
        "soru_metni": "Örnek soru",
        "dogru_cevap": "A",
        "sinav_turu": "KPSS Lisans",
        "sinav_adi": "Lisans KPSS"
    }, db_path=db_file)
    monkeypatch.setattr(config, "DATABASE_PATH", db_file)

    def app_fn():
        from components.tab_question_bank import render_tab_question_bank
        render_tab_question_bank("")

    at = AppTest.from_function(app_fn)
    at.run()
    assert not at.exception

def test_tab_stats_ui(tmp_path, monkeypatch):
    db_file = tmp_path / "smoke_stats.db"
    database.init_db(db_file)
    database.add_question({
        "ders": "Tarih",
        "soru_metni": "Örnek soru",
        "dogru_cevap": "A",
        "sinav_turu": "YKS (TYT)",
        "sinav_adi": "YKS (TYT) Denemesi"
    }, db_path=db_file)
    monkeypatch.setattr(config, "DATABASE_PATH", db_file)

    def app_fn():
        from components.tab_stats import render_tab_stats
        render_tab_stats()

    at = AppTest.from_function(app_fn)
    at.run()
    assert not at.exception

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
        render_tab_rag("")

    at = AppTest.from_function(app_fn)
    at.run()
    assert not at.exception
    # Verify Anlatım Tarzı selectbox is present
    assert any("Anlatım Tarzı" in s.label for s in at.selectbox)


