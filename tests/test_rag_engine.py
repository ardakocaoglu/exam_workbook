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
