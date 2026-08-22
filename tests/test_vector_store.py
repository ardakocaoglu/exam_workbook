import pytest
from unittest.mock import MagicMock, patch
from pathlib import Path
import vector_store

@pytest.fixture
def mock_chroma_dir(tmp_path):
    return tmp_path / "test_chroma"

def test_formatted_text():
    q_data = {
        "ders": "Tarih",
        "soru_metni": "Amasya Genelgesi hangi tarihtedir?",
        "sik_a": "22 Haziran 1919", "sik_b": "23 Nisan 1920",
        "sik_c": "19 Mayıs 1919", "sik_d": "30 Ağustos 1922", "sik_e": "29 Ekim 1923",
        "dogru_cevap": "A"
    }
    formatted = vector_store.format_question_doc(q_data)
    assert "Ders: Tarih" in formatted
    assert "Amasya Genelgesi" in formatted
    assert "A) 22 Haziran 1919" in formatted

@patch("vector_store.genai.Client")
def test_vector_store_add_and_search(mock_genai_client, mock_chroma_dir):
    mock_client_instance = MagicMock()
    mock_genai_client.return_value = mock_client_instance
    mock_embedding_res = MagicMock()
    mock_embedding_res.embeddings = [MagicMock(values=[0.1] * 768)]
    mock_client_instance.models.embed_content.return_value = mock_embedding_res

    vstore = vector_store.KPSSVectorStore(chroma_dir=mock_chroma_dir)
    q_data = {
        "ders": "Tarih",
        "soru_metni": "Sivas Kongresi ne zaman toplandı?",
        "sik_a": "4-11 Eylül 1919", "sik_b": "23 Temmuz 1919",
        "sik_c": "19 Mayıs 1919", "sik_d": "23 Nisan 1920", "sik_e": "11 Ekim 1922",
        "dogru_cevap": "A"
    }

    vstore.add_question(q_id=1, question_dict=q_data, api_key="fake-key")

    results = vstore.search_similar(query_text="Sivas Kongresi", api_key="fake-key", top_k=1)
    assert len(results) == 1
    assert results[0]["id"] == 1
    assert results[0]["metadata"]["ders"] == "Tarih"

@patch("vector_store.genai.Client")
def test_vector_store_batch_and_reindex(mock_genai_client, mock_chroma_dir):
    mock_client_instance = MagicMock()
    mock_genai_client.return_value = mock_client_instance
    mock_embedding_res = MagicMock()
    mock_embedding_res.embeddings = [MagicMock(values=[0.1] * 768), MagicMock(values=[0.2] * 768)]
    mock_client_instance.models.embed_content.return_value = mock_embedding_res

    vstore = vector_store.KPSSVectorStore(chroma_dir=mock_chroma_dir)
    questions = [
        {"id": 10, "ders": "Tarih", "soru_metni": "S1", "dogru_cevap": "A"},
        {"id": 20, "ders": "Coğrafya", "soru_metni": "S2", "dogru_cevap": "B"}
    ]

    vstore.reindex(api_key="fake-key", questions=questions)
    ids = vstore.get_ids()
    assert ids == {10, 20}
