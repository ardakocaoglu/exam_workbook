import pytest
from unittest.mock import MagicMock, patch
import rag_engine

@patch("rag_engine.genai.Client")
@patch("rag_engine.KPSSVectorStore")
def test_rag_engine_generate_response(mock_vstore_cls, mock_genai_cls):
    mock_vstore_inst = MagicMock()
    mock_vstore_cls.return_value = mock_vstore_inst
    mock_vstore_inst.search_similar.return_value = [
        {
            "id": 1,
            "document": "Ders: Tarih\nSoru: Hangisi Amasya Genelgesi kararıdır?\nDoğru Cevap: A",
            "metadata": {"ders": "Tarih", "sinav_adi": "2022 Önlisans KPSS", "yil": 2022}
        }
    ]

    mock_genai_inst = MagicMock()
    mock_genai_cls.return_value = mock_genai_inst
    mock_response = MagicMock()
    mock_response.text = "Amasya Genelgesi'nde vatanın bütünlüğü milletin bağımsızlığı vurgulanmıştır."
    mock_genai_inst.models.generate_content.return_value = mock_response

    engine = rag_engine.KPSSRAGEngine(vector_store=mock_vstore_inst)
    result = engine.generate_response(
        user_query="Amasya Genelgesi önemi nedir?",
        api_key="fake-key",
        ders_filter="Tarih"
    )

    assert "text" in result
    assert "sources" in result
    assert len(result["sources"]) == 1
    assert result["sources"][0]["id"] == 1

@patch("rag_engine.genai.Client")
@patch("rag_engine.KPSSVectorStore")
def test_rag_engine_stream_response(mock_vstore_cls, mock_genai_cls):
    mock_vstore_inst = MagicMock()
    mock_vstore_cls.return_value = mock_vstore_inst
    mock_vstore_inst.search_similar.return_value = [
        {
            "id": 2,
            "document": "Ders: Tarih\nSoru: Test\nDoğru Cevap: B",
            "metadata": {"ders": "Tarih", "sinav_adi": "2023", "yil": 2023}
        }
    ]

    mock_genai_inst = MagicMock()
    mock_genai_cls.return_value = mock_genai_inst
    chunk1 = MagicMock(text="Parça 1 ")
    chunk2 = MagicMock(text="Parça 2")
    mock_genai_inst.models.generate_content_stream.return_value = [chunk1, chunk2]

    engine = rag_engine.KPSSRAGEngine(vector_store=mock_vstore_inst)
    stream_gen, sources = engine.stream_response(
        user_query="Test sorusu",
        api_key="fake-key",
        ders_filter="Tarih"
    )

    chunks = list(stream_gen)
    assert chunks == ["Parça 1 ", "Parça 2"]
    assert len(sources) == 1
    assert sources[0]["id"] == 2


@patch("rag_engine.genai.Client")
@patch("rag_engine.KPSSVectorStore")
def test_anlatim_tarzi_prompt_customization(mock_vstore_cls, mock_genai_cls):
    mock_vstore_inst = MagicMock()
    mock_vstore_cls.return_value = mock_vstore_inst
    mock_vstore_inst.search_similar.return_value = []

    mock_genai_inst = MagicMock()
    mock_genai_cls.return_value = mock_genai_inst
    mock_response = MagicMock()
    mock_response.text = "Hap bilgi yanıtı"
    mock_genai_inst.models.generate_content.return_value = mock_response

    engine = rag_engine.KPSSRAGEngine(vector_store=mock_vstore_inst)
    res = engine.generate_response(
        user_query="Lozan Barış Antlaşması",
        api_key="fake",
        mode="sohbet",
        anlatim_tarzi="hap_bilgi"
    )
    prompt_sent = mock_genai_inst.models.generate_content.call_args.kwargs["contents"][0]
    assert "HAP BİLGİ" in prompt_sent or "PÜF NOKTA" in prompt_sent or "Hap Bilgi" in prompt_sent


@patch("rag_engine.database.get_question_by_id")
@patch("rag_engine.genai.Client")
@patch("rag_engine.KPSSVectorStore")
def test_manual_reference_questions_support(mock_vstore_cls, mock_genai_cls, mock_get_q):
    mock_vstore_inst = MagicMock()
    mock_vstore_cls.return_value = mock_vstore_inst

    mock_get_q.return_value = {
        "id": 42,
        "ders": "Tarih",
        "soru_metni": "Manuel referans soru",
        "dogru_cevap": "A",
        "sik_a": "A şıkkı"
    }

    mock_genai_inst = MagicMock()
    mock_genai_cls.return_value = mock_genai_inst
    mock_response = MagicMock()
    mock_response.text = '[{"ders":"Tarih","soru_metni":"Benzer soru","dogru_cevap":"A","sik_a":"Cevap"}]'
    mock_genai_inst.models.generate_content.return_value = mock_response

    engine = rag_engine.KPSSRAGEngine(vector_store=mock_vstore_inst)
    res = engine.generate_response(
        user_query="Tarih soruları",
        api_key="fake",
        mode="benzer",
        manual_ref_ids=[42]
    )
    mock_get_q.assert_called_with(42)
    prompt_sent = mock_genai_inst.models.generate_content.call_args.kwargs["contents"][1]
    assert "Manuel referans soru" in prompt_sent


@pytest.mark.parametrize("tarz,expected_str", [
    ("hafiza", "HAFIZA TEKNİKLERİ"),
    ("karsilastirma", "KARŞILAŞTIRMA"),
    ("kapsamli", "KAPSAMLI")
])
@patch("rag_engine.genai.Client")
@patch("rag_engine.KPSSVectorStore")
def test_anlatim_tarzi_variations(mock_vstore_cls, mock_genai_cls, tarz, expected_str):
    mock_vstore_inst = MagicMock()
    mock_vstore_cls.return_value = mock_vstore_inst
    mock_vstore_inst.search_similar.return_value = []

    mock_genai_inst = MagicMock()
    mock_genai_cls.return_value = mock_genai_inst
    mock_response = MagicMock(text="Yanıt")
    mock_genai_inst.models.generate_content.return_value = mock_response

    engine = rag_engine.KPSSRAGEngine(vector_store=mock_vstore_inst)
    engine.generate_response(
        user_query="Coğrafya iklim tipleri",
        api_key="fake",
        mode="sohbet",
        anlatim_tarzi=tarz
    )
    prompt_sent = mock_genai_inst.models.generate_content.call_args.kwargs["contents"][0]
    assert expected_str in prompt_sent


@patch("rag_engine.database.get_question_by_id")
@patch("rag_engine.genai.Client")
@patch("rag_engine.KPSSVectorStore")
def test_stream_response_with_manual_ref_ids(mock_vstore_cls, mock_genai_cls, mock_get_q):
    mock_vstore_inst = MagicMock()
    mock_vstore_cls.return_value = mock_vstore_inst
    mock_get_q.return_value = {
        "id": 99,
        "ders": "Vatandaşlık",
        "soru_metni": "Anayasa Mahkemesi üye sayısı",
        "dogru_cevap": "C"
    }

    mock_genai_inst = MagicMock()
    mock_genai_cls.return_value = mock_genai_inst
    mock_genai_inst.models.generate_content_stream.return_value = [MagicMock(text="Chunk1")]

    engine = rag_engine.KPSSRAGEngine(vector_store=mock_vstore_inst)
    stream_gen, sources = engine.stream_response(
        user_query="Anayasa hukuku",
        api_key="fake",
        mode="benzer",
        manual_ref_ids=[99]
    )

    chunks = list(stream_gen)
    assert chunks == ["Chunk1"]
    assert len(sources) == 1
    assert sources[0]["id"] == 99
    prompt_sent = mock_genai_inst.models.generate_content_stream.call_args.kwargs["contents"][1]
    assert "Anayasa Mahkemesi üye sayısı" in prompt_sent



