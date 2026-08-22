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
    q1 = {"ders": "Tarih", "soru_metni": "S1", "dogru_cevap": "A", "kullanici_cevabi": "A"}
    q2 = {"ders": "Tarih", "soru_metni": "S2", "dogru_cevap": "B", "kullanici_cevabi": "C"}
    q3 = {"ders": "Güncel Bilgi", "soru_metni": "S3", "dogru_cevap": "C"}
    database.add_question(q1, db_path=test_db)
    database.add_question(q2, db_path=test_db)
    database.add_question(q3, db_path=test_db)

    stats = database.get_stats(db_path=test_db)
    assert stats["total"] == 3
    assert stats["by_ders"]["Tarih"] == 2
    assert stats["by_ders"]["Güncel Bilgi"] == 1
    assert stats["dogru"] == 1
    assert stats["yanlis"] == 1
    assert stats["bos"] == 1
    assert stats["net"] == 0.75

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
    database.init_db(db_file, force=True)
    conn = sqlite3.connect(db_file)
    cols = [r[1] for r in conn.execute("PRAGMA table_info(questions)").fetchall()]
    assert "kullanici_cevabi" in cols
    conn.close()

def test_update_user_answer_sets_and_clears(test_db):
    q_id = database.add_question({"ders": "Tarih", "soru_metni": "S1", "dogru_cevap": "A"}, db_path=test_db)
    assert database.update_user_answer(q_id, "B", db_path=test_db) is True
    assert database.get_question_by_id(q_id, db_path=test_db)["kullanici_cevabi"] == "B"
    assert database.update_user_answer(q_id, None, db_path=test_db) is True
    assert database.get_question_by_id(q_id, db_path=test_db)["kullanici_cevabi"] is None

def test_update_user_answers_batch(test_db):
    ids = [database.add_question({"ders": "Tarih", "soru_metni": f"S{i}", "dogru_cevap": "A"}, db_path=test_db) for i in range(3)]
    count = database.update_user_answers({ids[0]: "A", ids[1]: "B"}, db_path=test_db)
    assert count == 2
    assert database.get_question_by_id(ids[0], db_path=test_db)["kullanici_cevabi"] == "A"
    assert database.get_question_by_id(ids[1], db_path=test_db)["kullanici_cevabi"] == "B"
    assert database.get_question_by_id(ids[2], db_path=test_db)["kullanici_cevabi"] is None

def test_get_wrong_questions(test_db):
    dogru_id = database.add_question({"ders": "Tarih", "soru_metni": "D", "dogru_cevap": "A", "kullanici_cevabi": "A"}, db_path=test_db)
    yanlis_id = database.add_question({"ders": "Tarih", "soru_metni": "Y", "dogru_cevap": "B", "kullanici_cevabi": "C"}, db_path=test_db)
    bos_id = database.add_question({"ders": "Tarih", "soru_metni": "B", "dogru_cevap": "C"}, db_path=test_db)
    wrong_ids = [w["id"] for w in database.get_wrong_questions(db_path=test_db)]
    assert yanlis_id in wrong_ids
    assert dogru_id not in wrong_ids
    assert bos_id not in wrong_ids

def test_bulk_add_questions(test_db):
    q_list = [
        {"ders": "Tarih", "soru_metni": "S1", "dogru_cevap": "A", "sik_a": "A"},
        {"ders": "Coğrafya", "soru_metni": "S2", "dogru_cevap": "B", "sik_b": "B"},
        {"ders": "Vatandaşlık", "soru_metni": "S3", "dogru_cevap": "C", "sik_c": "C"},
    ]
    ids = database.bulk_add_questions(q_list, db_path=test_db)
    assert len(ids) == 3
    all_qs = database.get_questions(db_path=test_db)
    assert len(all_qs) == 3

def test_update_question(test_db):
    q_id = database.add_question({"ders": "Tarih", "soru_metni": "Eski Metin", "dogru_cevap": "A"}, db_path=test_db)
    updated = database.update_question(q_id, {
        "ders": "Coğrafya",
        "soru_metni": "Yeni Metin",
        "sik_a": "Şık A",
        "sik_b": "Şık B",
        "sik_c": "Şık C",
        "sik_d": "Şık D",
        "sik_e": "Şık E",
        "dogru_cevap": "C",
        "cozum": "Yeni Çözüm",
        "sinav_adi": "Yeni Sınav",
        "yil": 2025,
        "kullanici_cevabi": "C",
        "kpss_grubu": "Lisans"
    }, db_path=test_db)
    assert updated is True
    row = database.get_question_by_id(q_id, db_path=test_db)
    assert row["ders"] == "Coğrafya"
    assert row["soru_metni"] == "Yeni Metin"
    assert row["dogru_cevap"] == "C"
    assert row["kpss_grubu"] == "Lisans"
    assert row["sinav_turu"] == "Lisans"

def test_sinav_turu_and_existing_helpers(test_db):
    database.add_question({
        "ders": "Türkçe / Dil Bilgisi",
        "soru_metni": "YKS Türkçe Sorusu",
        "dogru_cevap": "A",
        "sinav_turu": "YKS (TYT)",
        "sinav_adi": "3D TYT Simülasyon Denemesi",
        "yil": 2024
    }, db_path=test_db)

    database.add_question({
        "ders": "Yabancı Dil (İngilizce vb.)",
        "soru_metni": "YÖKDİL İngilizce Sorusu",
        "dogru_cevap": "B",
        "sinav_turu": "YÖKDİL",
        "sinav_adi": "2023 Sonbahar YÖKDİL",
        "yil": 2023
    }, db_path=test_db)

    # get_existing_exam_names
    exam_names = database.get_existing_exam_names(db_path=test_db)
    assert "3D TYT Simülasyon Denemesi" in exam_names
    assert "2023 Sonbahar YÖKDİL" in exam_names

    # get_existing_exam_types
    exam_types = database.get_existing_exam_types(db_path=test_db)
    assert "YKS (TYT)" in exam_types
    assert "YÖKDİL" in exam_types

    # get_questions with sinav_turu filter
    yks_qs = database.get_questions(sinav_turu="YKS (TYT)", db_path=test_db)
    assert len(yks_qs) == 1
    assert yks_qs[0]["sinav_turu"] == "YKS (TYT)"

    # stats includes sinav_turu
    stats = database.get_stats(db_path=test_db)
    assert stats["by_sinav_turu"]["YKS (TYT)"] == 1
    assert stats["by_sinav_turu"]["YÖKDİL"] == 1

