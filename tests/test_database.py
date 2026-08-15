import os
import pytest
import sqlite3
from pathlib import Path
import database

@pytest.fixture
def test_db(tmp_path):
    db_file = tmp_path / "test_kpss.db"
    database.init_db(db_file)
    return db_file

def test_add_and_get_question(test_db):
    q_data = {
        "ders": "Tarih",
        "soru_metni": "17. yüzyılda Celali Islahatlarını yapan kimdir?",
        "sik_a": "Kuyucu Murat Paşa",
        "sik_b": "Köprülü Mehmet Paşa",
        "sik_c": "Tarhuncu Ahmet Paşa",
        "sik_d": "Genç Osman",
        "sik_e": "IV. Murat",
        "dogru_cevap": "A",
        "cozum": "Kuyucu Murat Paşa sert tedbirlerle Celali isyanlarını bastırmıştır.",
        "sinav_adi": "2022 Önlisans KPSS",
        "yil": 2022
    }
    q_id = database.add_question(q_data, db_path=test_db)
    assert q_id > 0

    questions = database.get_questions(db_path=test_db)
    assert len(questions) == 1
    assert questions[0]["soru_metni"] == q_data["soru_metni"]
    assert questions[0]["ders"] == "Tarih"

def test_delete_question(test_db):
    q_data = {
        "ders": "Coğrafya",
        "soru_metni": "Türkiye'de Karadeniz iklimi nerede görülür?",
        "sik_a": "Doğu Anadolu", "sik_b": "Karadeniz Kıyıları",
        "sik_c": "Ege", "sik_d": "Marmara", "sik_e": "Akdeniz",
        "dogru_cevap": "B", "cozum": "", "sinav_adi": "Deneme 1", "yil": 2024
    }
    q_id = database.add_question(q_data, db_path=test_db)
    deleted = database.delete_question(q_id, db_path=test_db)
    assert deleted is True
    assert len(database.get_questions(db_path=test_db)) == 0

def test_get_stats(test_db):
    q1 = {"ders": "Tarih", "soru_metni": "S1", "dogru_cevap": "A"}
    q2 = {"ders": "Tarih", "soru_metni": "S2", "dogru_cevap": "B"}
    q3 = {"ders": "Güncel Bilgi", "soru_metni": "S3", "dogru_cevap": "C"}
    database.add_question(q1, db_path=test_db)
    database.add_question(q2, db_path=test_db)
    database.add_question(q3, db_path=test_db)

    stats = database.get_stats(db_path=test_db)
    assert stats["total"] == 3
    assert stats["by_ders"]["Tarih"] == 2
    assert stats["by_ders"]["Güncel Bilgi"] == 1

def test_add_question_persists_user_answer(test_db):
    q = {"ders": "Tarih", "soru_metni": "S1", "dogru_cevap": "A", "kullanici_cevabi": "c"}
    q_id = database.add_question(q, db_path=test_db)
    row = database.get_question_by_id(q_id, db_path=test_db)
    assert row["kullanici_cevabi"] == "C"

def test_add_question_without_user_answer_is_null(test_db):
    q = {"ders": "Tarih", "soru_metni": "S2", "dogru_cevap": "A"}
    q_id = database.add_question(q, db_path=test_db)
    row = database.get_question_by_id(q_id, db_path=test_db)
    assert row["kullanici_cevabi"] is None

def test_migration_adds_user_answer_column(tmp_path):
    db_file = tmp_path / "migrate.db"
    conn = sqlite3.connect(db_file)
    conn.execute("CREATE TABLE questions (id INTEGER PRIMARY KEY AUTOINCREMENT, ders TEXT NOT NULL, soru_metni TEXT NOT NULL, dogru_cevap TEXT NOT NULL)")
    conn.commit()
    conn.close()
    database.init_db(db_file)
    conn = sqlite3.connect(db_file)
    cols = [r[1] for r in conn.execute("PRAGMA table_info(questions)").fetchall()]
    assert "kullanici_cevabi" in cols
    conn.close()
