import json
import pytest
from unittest.mock import MagicMock, patch
import database
import rag_engine


@pytest.fixture
def test_db(tmp_path):
    db_file = tmp_path / "test_kpss.db"
    database.init_db(db_file)
    return db_file


def _ekle(db, **overrides):
    q = {
        "ders": "Tarih",
        "soru_metni": "Test sorusu?",
        "dogru_cevap": "A",
        "sik_a": "Doğru",
        "kullanici_cevabi": None,
        "kpss_grubu": "Önlisans",
    }
    q.update(overrides)
    return database.add_question(q, db_path=db)


def test_kpss_grubu_default_önlisans(test_db):
    q_id = _ekle(test_db)
    row = database.get_question_by_id(q_id, db_path=test_db)
    assert row["kpss_grubu"] == "Önlisans"


def test_kpss_grubu_filtresi(test_db):
    _ekle(test_db, kpss_grubu="Lisans", soru_metni="Lisans sorusu")
    _ekle(test_db, kpss_grubu="Önlisans", soru_metni="Önlisans sorusu")

    hepsi = database.get_questions(db_path=test_db)
    assert len(hepsi) == 2

    sadece_lisans = database.get_questions(kpss_grubu="Lisans", db_path=test_db)
    assert len(sadece_lisans) == 1
    assert sadece_lisans[0]["soru_metni"] == "Lisans sorusu"

    tumu = database.get_questions(kpss_grubu="Tümü", db_path=test_db)
    assert len(tumu) == 2


def test_get_stats_grup_dagilimi(test_db):
    _ekle(test_db, kpss_grubu="Lisans")
    _ekle(test_db, kpss_grubu="Önlisans")
    _ekle(test_db, kpss_grubu="Önlisans")
    stats = database.get_stats(db_path=test_db)
    assert stats["by_grup"] == {"Lisans": 1, "Önlisans": 2}


def test_wrong_questions_cozulmemis_dahil(test_db):
    _ekle(test_db, kullanici_cevabi="B", soru_metni="Yanlış cevaplanan")  # yanlış
    _ekle(test_db, kullanici_cevabi="A", soru_metni="Doğru cevaplanan")   # doğru
    _ekle(test_db, kullanici_cevabi=None, soru_metni="Hiç çözülmemiş")    # boş

    yanlislar = database.get_wrong_questions(db_path=test_db)
    assert len(yanlislar) == 1

    genis = database.get_wrong_questions(include_unanswered=True, db_path=test_db)
    assert len(genis) == 2
    metinler = {q["soru_metni"] for q in genis}
    assert "Yanlış cevaplanan" in metinler
    assert "Hiç çözülmemiş" in metinler


def test_wrong_questions_grup_filtresi(test_db):
    _ekle(test_db, kullanici_cevabi="B", kpss_grubu="Lisans", soru_metni="Lisans yanlışı")
    _ekle(test_db, kullanici_cevabi="B", kpss_grubu="Önlisans", soru_metni="Önlisans yanlışı")
    sonuc = database.get_wrong_questions(kpss_grubu="Lisans", db_path=test_db)
    assert len(sonuc) == 1
    assert sonuc[0]["soru_metni"] == "Lisans yanlışı"


@patch("rag_engine.genai.Client")
@patch("rag_engine.KPSSVectorStore")
def test_benzer_mod_json_parse(mock_vstore_cls, mock_genai_cls):
    mock_vstore_inst = MagicMock()
    mock_vstore_cls.return_value = mock_vstore_inst
    mock_vstore_inst.search_similar.return_value = []

    uretilen = [
        {
            "ders": "Tarih",
            "soru_metni": "Kurtuluş Savaşı'nda ilk antlaşma?",
            "sik_a": "Gümrü", "sik_b": "Moskova", "sik_c": "Ankara", "sik_d": "Kars", "sik_e": "Lozan",
            "dogru_cevap": "A",
            "cozum": "Gümrü Antlaşması imzalanan ilk antlaşmadır."
        }
    ]
    mock_genai_inst = MagicMock()
    mock_genai_cls.return_value = mock_genai_inst
    mock_response = MagicMock()
    mock_response.text = "İşte sorular:\n" + json.dumps(uretilen, ensure_ascii=False)
    mock_genai_inst.models.generate_content.return_value = mock_response

    engine = rag_engine.KPSSRAGEngine(vector_store=mock_vstore_inst)
    res = engine.generate_response(
        user_query="Kurtuluş Savaşı antlaşmaları",
        api_key="fake",
        mode="benzer",
        generate_count=1
    )
    assert len(res["generated_questions"]) == 1
    assert res["generated_questions"][0]["dogru_cevap"] == "A"
    assert res["generated_questions"][0]["sik_e"] == "Lozan"


@patch("rag_engine.genai.Client")
@patch("rag_engine.KPSSVectorStore")
def test_sohbet_modu_exclude_ids_gecirilir(mock_vstore_cls, mock_genai_cls):
    mock_vstore_inst = MagicMock()
    mock_vstore_cls.return_value = mock_vstore_inst
    mock_vstore_inst.search_similar.return_value = []

    mock_genai_inst = MagicMock()
    mock_genai_cls.return_value = mock_genai_inst
    mock_response = MagicMock()
    mock_response.text = "yanıt"
    mock_genai_inst.models.generate_content.return_value = mock_response

    engine = rag_engine.KPSSRAGEngine(vector_store=mock_vstore_inst)
    engine.generate_response(
        user_query="konu",
        api_key="fake",
        exclude_ids=[5, 7],
        grup_filter="Lisans"
    )
    # İlk çağrı exclude'lu olmalı; sonuç boş dönünce excludesiz fallback yapılabilir
    kwargs = mock_vstore_inst.search_similar.call_args_list[0].kwargs
    assert kwargs["exclude_ids"] == [5, 7]
    assert kwargs["kpss_grubu"] == "Lisans"
    assert kwargs["diversify"] is True


@patch("rag_engine.genai.Client")
@patch("rag_engine.KPSSVectorStore")
def test_exclude_tukendi_yeniden_arama(mock_vstore_cls, mock_genai_cls):
    """Havuz tükenince (exclude ile sonuç yok) excludesiz yeniden aranır."""
    mock_vstore_inst = MagicMock()
    mock_vstore_cls.return_value = mock_vstore_inst
    kaynak = {"id": 1, "document": "doc", "metadata": {}}
    mock_vstore_inst.search_similar.side_effect = [[], [kaynak]]

    mock_genai_inst = MagicMock()
    mock_genai_cls.return_value = mock_genai_inst
    mock_response = MagicMock()
    mock_response.text = "yanıt"
    mock_genai_inst.models.generate_content.return_value = mock_response

    engine = rag_engine.KPSSRAGEngine(vector_store=mock_vstore_inst)
    res = engine.generate_response(user_query="konu", api_key="fake", exclude_ids=[1, 2, 3])
    assert len(res["sources"]) == 1
    assert mock_vstore_inst.search_similar.call_count == 2


@patch("rag_engine.database.get_wrong_questions")
@patch("rag_engine.genai.Client")
@patch("rag_engine.KPSSVectorStore")
def test_yanlis_modu_veritabanindan_bagar(mock_vstore_cls, mock_genai_cls, mock_wrong):
    mock_wrong.return_value = [
        {"ders": "Tarih", "soru_metni": "Soru?", "dogru_cevap": "A", "kullanici_cevabi": "C"}
    ]
    mock_vstore_inst = MagicMock()
    mock_vstore_cls.return_value = mock_vstore_inst

    mock_genai_inst = MagicMock()
    mock_genai_cls.return_value = mock_genai_inst
    mock_response = MagicMock()
    mock_response.text = "analiz"
    mock_genai_inst.models.generate_content.return_value = mock_response

    engine = rag_engine.KPSSRAGEngine(vector_store=mock_vstore_inst)
    res = engine.generate_response(user_query="analiz et", api_key="fake", mode="yanlis", ders_filter="Tarih")
    assert res["sources"] == []
    mock_wrong.assert_called_once()
    assert mock_wrong.call_args.kwargs.get("ders") == "Tarih"
    prompt = mock_genai_inst.models.generate_content.call_args.kwargs["contents"][1]
    assert "Soru?" in prompt
