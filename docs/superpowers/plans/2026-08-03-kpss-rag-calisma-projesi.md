# Önlisans KPSS Genel Kültür RAG Çalışma Projesi Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Streamlit web application with SQLite and ChromaDB vector store using Google Gemini API (`text-embedding-004` and `gemini-2.5-flash`) for storing past associate degree KPSS exam questions and enabling RAG-based study, AI explanations, and question bank management.

**Architecture:** A modular Python project consisting of `config.py` for settings, `database.py` for SQLite CRUD and statistics, `vector_store.py` for ChromaDB vector embeddings, `rag_engine.py` for Gemini Flash grounded QA/explanations, and a multi-tab Streamlit frontend (`app.py` and `components/`).

**Tech Stack:** Python 3.10+, Streamlit, SQLite3, ChromaDB, `google-genai` SDK, pytest, pandas, plotly.

## Global Constraints

- **Python Version:** 3.10 or higher
- **SDK:** Official Google GenAI SDK (`google-genai`)
- **Database:** Local SQLite database at `data/kpss_questions.db`
- **Vector DB:** Local ChromaDB at `data/chroma_db`
- **Language:** Turkish UI and prompts (KPSS Genel Kültür context)

---

### Task 1: Environment Setup & Project Configuration (`config.py` & `requirements.txt`)

**Files:**
- Create: `requirements.txt`
- Create: `config.py`
- Test: `tests/test_config.py`

**Interfaces:**
- Consumes: Environment variables (`GOOGLE_API_KEY`) or Streamlit secrets
- Produces: `config.DATABASE_PATH`, `config.CHROMA_DB_PATH`, `config.EMBEDDING_MODEL`, `config.LLM_MODEL`, `config.get_gemini_client(api_key=None)`

- [ ] **Step 1: Write failing test for config module**

```python
# tests/test_config.py
import os
import pytest
import config

def test_config_paths():
    assert "kpss_questions.db" in str(config.DATABASE_PATH)
    assert "chroma_db" in str(config.CHROMA_DB_PATH)
    assert config.EMBEDDING_MODEL == "text-embedding-004"
    assert config.LLM_MODEL == "gemini-2.5-flash"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_config.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'config'`

- [ ] **Step 3: Write requirements.txt and config.py implementation**

```text
# requirements.txt
streamlit>=1.35.0
google-genai>=0.1.1
chromadb>=0.5.0
pandas>=2.0.0
plotly>=5.20.0
python-dotenv>=1.0.0
pytest>=8.0.0
```

```python
# config.py
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).parent.resolve()
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

DATABASE_PATH = DATA_DIR / "kpss_questions.db"
CHROMA_DB_PATH = DATA_DIR / "chroma_db"

EMBEDDING_MODEL = "text-embedding-004"
LLM_MODEL = "gemini-2.5-flash"

DERS_LISTESI = ["Tarih", "Coğrafya", "Vatandaşlık"]

def get_api_key(custom_key: str = None) -> str:
    """Retrieve API key from explicit argument, environment variable, or return empty."""
    if custom_key and custom_key.strip():
        return custom_key.strip()
    return os.getenv("GOOGLE_API_KEY", "").strip()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_config.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add requirements.txt config.py tests/test_config.py
git commit -m "feat: add config module and requirements"
```

---

### Task 2: Database Layer (`database.py` with SQLite CRUD & Statistics)

**Files:**
- Create: `database.py`
- Test: `tests/test_database.py`

**Interfaces:**
- Consumes: `config.DATABASE_PATH`
- Produces: `init_db()`, `add_question(dict) -> int`, `get_questions(ders=None, konu=None, search=None) -> list[dict]`, `get_question_by_id(id) -> dict`, `delete_question(id) -> bool`, `get_stats() -> dict`

- [ ] **Step 1: Write failing tests for database CRUD and stats**

```python
# tests/test_database.py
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
        "konu": "Osmanlı Duraklama Dönemi",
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
        "konu": "İklim",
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
    q1 = {"ders": "Tarih", "konu": "İnkılap Tarihi", "soru_metni": "S1", "dogru_cevap": "A"}
    q2 = {"ders": "Tarih", "konu": "İnkılap Tarihi", "soru_metni": "S2", "dogru_cevap": "B"}
    q3 = {"ders": "Vatandaşlık", "konu": "Anayasa", "soru_metni": "S3", "dogru_cevap": "C"}
    database.add_question(q1, db_path=test_db)
    database.add_question(q2, db_path=test_db)
    database.add_question(q3, db_path=test_db)

    stats = database.get_stats(db_path=test_db)
    assert stats["total"] == 3
    assert stats["by_ders"]["Tarih"] == 2
    assert stats["by_ders"]["Vatandaşlık"] == 1
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_database.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'database'`

- [ ] **Step 3: Implement database.py**

```python
# database.py
import sqlite3
from pathlib import Path
from typing import List, Dict, Any, Optional
import config

def get_connection(db_path: Path = None) -> sqlite3.Connection:
    target_path = db_path or config.DATABASE_PATH
    conn = sqlite3.connect(target_path)
    conn.row_factory = sqlite3.Row
    return conn

def init_db(db_path: Path = None):
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ders TEXT NOT NULL,
            konu TEXT NOT NULL,
            soru_metni TEXT NOT NULL,
            sik_a TEXT,
            sik_b TEXT,
            sik_c TEXT,
            sik_d TEXT,
            sik_e TEXT,
            dogru_cevap TEXT NOT NULL,
            cozum TEXT,
            sinav_adi TEXT,
            yil INTEGER,
            eklenme_tarihi TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

def add_question(data: Dict[str, Any], db_path: Path = None) -> int:
    init_db(db_path)
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO questions (ders, konu, soru_metni, sik_a, sik_b, sik_c, sik_d, sik_e, dogru_cevap, cozum, sinav_adi, yil)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data.get("ders", "").strip(),
        data.get("konu", "").strip(),
        data.get("soru_metni", "").strip(),
        data.get("sik_a", "").strip() if data.get("sik_a") else None,
        data.get("sik_b", "").strip() if data.get("sik_b") else None,
        data.get("sik_c", "").strip() if data.get("sik_c") else None,
        data.get("sik_d", "").strip() if data.get("sik_d") else None,
        data.get("sik_e", "").strip() if data.get("sik_e") else None,
        data.get("dogru_cevap", "").strip().upper(),
        data.get("cozum", "").strip() if data.get("cozum") else None,
        data.get("sinav_adi", "").strip() if data.get("sinav_adi") else None,
        int(data["yil"]) if data.get("yil") else None
    ))
    q_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return q_id

def get_questions(ders: Optional[str] = None, konu: Optional[str] = None, search: Optional[str] = None, db_path: Path = None) -> List[Dict[str, Any]]:
    init_db(db_path)
    conn = get_connection(db_path)
    cursor = conn.cursor()

    query = "SELECT * FROM questions WHERE 1=1"
    params = []

    if ders and ders != "Tümü":
        query += " AND ders = ?"
        params.append(ders)
    if konu and konu != "Tümü":
        query += " AND konu = ?"
        params.append(konu)
    if search:
        query += " AND (soru_metni LIKE ? OR konu LIKE ? OR sinav_adi LIKE ?)"
        term = f"%{search}%"
        params.extend([term, term, term])

    query += " ORDER BY id DESC"
    cursor.execute(query, params)
    rows = cursor.fetchall()
    result = [dict(row) for row in rows]
    conn.close()
    return result

def get_question_by_id(q_id: int, db_path: Path = None) -> Optional[Dict[str, Any]]:
    init_db(db_path)
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM questions WHERE id = ?", (q_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def delete_question(q_id: int, db_path: Path = None) -> bool:
    init_db(db_path)
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM questions WHERE id = ?", (q_id,))
    affected = cursor.rowcount
    conn.commit()
    conn.close()
    return affected > 0

def get_stats(db_path: Path = None) -> Dict[str, Any]:
    init_db(db_path)
    conn = get_connection(db_path)
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM questions")
    total = cursor.fetchone()[0]

    cursor.execute("SELECT ders, COUNT(*) as count FROM questions GROUP BY ders")
    by_ders = {row["ders"]: row["count"] for row in cursor.fetchall()}

    cursor.execute("SELECT konu, COUNT(*) as count FROM questions GROUP BY konu ORDER BY count DESC LIMIT 10")
    by_konu = {row["konu"]: row["count"] for row in cursor.fetchall()}

    conn.close()
    return {
        "total": total,
        "by_ders": by_ders,
        "by_konu": by_konu
    }
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_database.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add database.py tests/test_database.py
git commit -m "feat: implement sqlite database CRUD and statistics"
```

---

### Task 3: Vector Store Layer (`vector_store.py` with ChromaDB & Gemini Embeddings)

**Files:**
- Create: `vector_store.py`
- Test: `tests/test_vector_store.py`

**Interfaces:**
- Consumes: `config.CHROMA_DB_PATH`, `config.EMBEDDING_MODEL`, `google-genai` SDK
- Produces: `KPSSVectorStore` class: `add_question(q_id, question_dict, api_key)`, `delete_question(q_id)`, `search_similar(query_text, api_key, ders=None, top_k=3)`

- [ ] **Step 1: Write unit tests for vector_store (with mocking for Gemini embeddings API)**

```python
# tests/test_vector_store.py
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
        "konu": "İnkılap Tarihi",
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
    # Mock embedding response from Gemini API
    mock_client_instance = MagicMock()
    mock_genai_client.return_value = mock_client_instance
    mock_embedding_res = MagicMock()
    mock_embedding_res.embeddings = [MagicMock(values=[0.1] * 768)]
    mock_client_instance.models.embed_content.return_value = mock_embedding_res

    vstore = vector_store.KPSSVectorStore(chroma_dir=mock_chroma_dir)
    q_data = {
        "ders": "Tarih", "konu": "Milli Mücadele",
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_vector_store.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'vector_store'`

- [ ] **Step 3: Implement vector_store.py**

```python
# vector_store.py
import chromadb
from chromadb.config import Settings
from google import genai
from typing import List, Dict, Any, Optional
from pathlib import Path
import config

def format_question_doc(q: Dict[str, Any]) -> str:
    lines = [
        f"Ders: {q.get('ders', '')}",
        f"Konu: {q.get('konu', '')}",
        f"Soru: {q.get('soru_metni', '')}"
    ]
    siks = []
    for opt in ['a', 'b', 'c', 'd', 'e']:
        val = q.get(f'sik_{opt}')
        if val:
            siks.append(f"{opt.upper()}) {val}")
    if siks:
        lines.append("Şıklar: " + " | ".join(siks))
    lines.append(f"Doğru Cevap: {q.get('dogru_cevap', '')}")
    if q.get('cozum'):
        lines.append(f"Ek Not/Çözüm: {q.get('cozum')}")
    return "\n".join(lines)

class KPSSVectorStore:
    def __init__(self, chroma_dir: Optional[Path] = None):
        self.chroma_dir = str(chroma_dir or config.CHROMA_DB_PATH)
        self.client = chromadb.PersistentClient(path=self.chroma_dir)
        self.collection = self.client.get_or_create_collection(
            name="kpss_qa_collection",
            metadata={"hnsw:space": "cosine"}
        )

    def _get_embedding(self, text: str, api_key: str) -> List[float]:
        client = genai.Client(api_key=api_key)
        response = client.models.embed_content(
            model=config.EMBEDDING_MODEL,
            contents=text
        )
        return response.embeddings[0].values

    def add_question(self, q_id: int, question_dict: Dict[str, Any], api_key: str):
        doc_text = format_question_doc(question_dict)
        embedding = self._get_embedding(doc_text, api_key)
        metadata = {
            "db_id": q_id,
            "ders": question_dict.get("ders", ""),
            "konu": question_dict.get("konu", ""),
            "sinav_adi": question_dict.get("sinav_adi", "") or "",
            "yil": int(question_dict.get("yil") or 0)
        }
        self.collection.upsert(
            ids=[str(q_id)],
            embeddings=[embedding],
            documents=[doc_text],
            metadatas=[metadata]
        )

    def delete_question(self, q_id: int):
        try:
            self.collection.delete(ids=[str(q_id)])
        except Exception:
            pass

    def search_similar(self, query_text: str, api_key: str, ders: Optional[str] = None, top_k: int = 3) -> List[Dict[str, Any]]:
        if self.collection.count() == 0:
            return []

        query_embedding = self._get_embedding(query_text, api_key)
        where_clause = None
        if ders and ders != "Tümü":
            where_clause = {"ders": ders}

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=min(top_k, self.collection.count()),
            where=where_clause
        )

        formatted_results = []
        if results and results.get("ids") and len(results["ids"][0]) > 0:
            for i in range(len(results["ids"][0])):
                formatted_results.append({
                    "id": int(results["ids"][0][i]),
                    "document": results["documents"][0][i],
                    "metadata": results["metadatas"][0][i],
                    "distance": results["distances"][0][i] if "distances" in results else 0.0
                })
        return formatted_results
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_vector_store.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add vector_store.py tests/test_vector_store.py
git commit -m "feat: implement vector_store using chromadb and google gemini embeddings"
```

---

### Task 4: RAG Engine Layer (`rag_engine.py` with Gemini Flash Pipeline)

**Files:**
- Create: `rag_engine.py`
- Test: `tests/test_rag_engine.py`

**Interfaces:**
- Consumes: `vector_store.KPSSVectorStore`, `database`, `google-genai` SDK
- Produces: `KPSSRAGEngine` class: `generate_response(user_query, api_key, ders_filter=None, top_k=3) -> dict`

- [ ] **Step 1: Write unit test for RAG Engine with mocked Gemini LLM & Vector Store**

```python
# tests/test_rag_engine.py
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
            "document": "Ders: Tarih\nKonu: Amasya Genelgesi\nSoru: Hangisi Amasya Genelgesi kararıdır?\nDoğru Cevap: A",
            "metadata": {"ders": "Tarih", "konu": "Amasya Genelgesi", "sinav_adi": "2022 Önlisans KPSS", "yil": 2022}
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_rag_engine.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'rag_engine'`

- [ ] **Step 3: Implement rag_engine.py**

```python
# rag_engine.py
from google import genai
from typing import Dict, Any, List, Optional
import config
from vector_store import KPSSVectorStore

SYSTEM_PROMPT = """Sen uzman bir Önlisans KPSS Genel Kültür (Tarih, Coğrafya, Vatandaşlık) öğretmenisin ve eğitim koçusun.
Sana verilen çıkmış/deneme soruları bağlamını (context) kullanarak kullanıcının sorularını açıkla, doğru cevapların gerekçesini belirt, KPSS müfredatına uygun püf noktalarını ve hafıza tekniklerini anlat.

Aşağıdaki kurallara kesinlikle uy:
1. Yanıtlarını Türkçe, net ve öğretmen edasıyla ver.
2. Bağlamda soru verilmişse, soru metni ve doğru cevaptan yola çıkarak konuyu ve çözümü detaylıca anlat.
3. Eğer bağlamda aranan konuyla ilgili doğrudan bir çıkmış soru yoksa, kendi KPSS Genel Kültür bilgini kullanarak soruyu yanıtla ve verisetinde henüz bu konuyla ilgili soru olmadığını nazikçe belirt.
4. Başlıklar ve maddeler kullanarak yanıtı okunabilir kıl.
"""

class KPSSRAGEngine:
    def __init__(self, vector_store: Optional[KPSSVectorStore] = None):
        self.vector_store = vector_store or KPSSVectorStore()

    def generate_response(self, user_query: str, api_key: str, ders_filter: Optional[str] = None, top_k: int = 3) -> Dict[str, Any]:
        # 1. Retrieve similar questions from Vector Store
        sources = self.vector_store.search_similar(
            query_text=user_query,
            api_key=api_key,
            ders=ders_filter,
            top_k=top_k
        )

        # 2. Build Context String
        context_str = ""
        if sources:
            context_blocks = []
            for idx, s in enumerate(sources, 1):
                meta = s.get("metadata", {})
                sinav_info = f" ({meta.get('sinav_adi', '')} {meta.get('yil', '')})".strip()
                context_blocks.append(f"--- KAYNAK SORU #{idx}{sinav_info} ---\n{s['document']}")
            context_str = "\n\n".join(context_blocks)
        else:
            context_str = "Verisetinde bu aramayla doğrudan eşleşen kayıtlı soru bulunamadı."

        # 3. Construct Final LLM Prompt
        prompt = f"""BAĞLAMDAKİ ÇIKMIŞ / DENEME SORULARI:
{context_str}

KULLANICININ SORUSU VEYA İSTEĞİ:
{user_query}

Lütfen yukarıdaki bağlam sorularını inceleyerek kullanıcının sorusunu KPSS Genel Kültür müfredatına uygun olarak ayrıntılı bir şekilde yanıtla ve açıkla.
"""

        # 4. Call Gemini LLM
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=config.LLM_MODEL,
            contents=[SYSTEM_PROMPT, prompt]
        )

        return {
            "text": response.text,
            "sources": sources
        }
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_rag_engine.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add rag_engine.py tests/test_rag_engine.py
git commit -m "feat: implement rag_engine pipeline using gemini-2.5-flash"
```

---

### Task 5: Streamlit Web UI (`app.py` & `components/`)

**Files:**
- Create: `components/__init__.py`
- Create: `components/tab_rag.py`
- Create: `components/tab_add_question.py`
- Create: `components/tab_question_bank.py`
- Create: `components/tab_stats.py`
- Create: `app.py`
- Test: `tests/test_ui_smoke.py`

**Interfaces:**
- Streamlit application multi-tab UI connecting UI forms to `database.py`, `vector_store.py`, and `rag_engine.py`.

- [ ] **Step 1: Write smoke test for app imports and tab modules**

```python
# tests/test_ui_smoke.py
import pytest

def test_imports():
    import app
    import components.tab_rag
    import components.tab_add_question
    import components.tab_question_bank
    import components.tab_stats
    assert hasattr(app, "main")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_ui_smoke.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'components'`

- [ ] **Step 3: Implement components/tab_rag.py**

```python
# components/tab_rag.py
import streamlit as st
import config
from rag_engine import KPSSRAGEngine

def render_tab_rag(api_key: str):
    st.header("🤖 KPSS Genel Kültür RAG Asistanı")
    st.caption("Verisetindeki çıkmış deneme soruları üzerinden KPSS konularını sorun, açıklama alın ve çözümleri inceleyin.")

    col1, col2 = st.columns([1, 1])
    with col1:
        selected_ders = st.selectbox("Ders Filtresi", ["Tümü"] + config.DERS_LISTESI, key="rag_ders_filter")
    with col2:
        top_k = st.slider("İncelenecek Soru Sayısı (Top-K)", min_value=1, max_value=10, value=3)

    if "messages" not in st.session_state:
        st.session_state.messages = []

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if "sources" in msg and msg["sources"]:
                with st.expander("📚 Kullanılan Kaynak Sorular"):
                    for src in msg["sources"]:
                        meta = src.get("metadata", {})
                        st.markdown(f"**[{meta.get('ders')}] {meta.get('konu')}** - {meta.get('sinav_adi')} ({meta.get('yil')})")
                        st.code(src.get("document"), language="text")

    user_input = st.chat_input("KPSS Genel Kültür sorunuzu veya öğrenmek istediğiniz konuyu yazın...")
    if user_input:
        if not api_key:
            st.error("⚠️ Lütfen sol menüden geçerli bir Google Gemini API anahtarı girin!")
            return

        st.session_state.messages.append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.markdown(user_input)

        with st.chat_message("assistant"):
            with st.spinner("KPSS veriseti sorgulanıyor ve yanıt hazırlanıyor..."):
                try:
                    engine = KPSSRAGEngine()
                    res = engine.generate_response(
                        user_query=user_input,
                        api_key=api_key,
                        ders_filter=selected_ders,
                        top_k=top_k
                    )
                    st.markdown(res["text"])
                    if res["sources"]:
                        with st.expander("📚 Kullanılan Kaynak Sorular"):
                            for src in res["sources"]:
                                meta = src.get("metadata", {})
                                st.markdown(f"**[{meta.get('ders')}] {meta.get('konu')}** - {meta.get('sinav_adi')} ({meta.get('yil')})")
                                st.code(src.get("document"), language="text")

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": res["text"],
                        "sources": res["sources"]
                    })
                except Exception as e:
                    st.error(f"Yanıt üretilirken bir hata oluştu: {e}")
```

- [ ] **Step 4: Implement components/tab_add_question.py**

```python
# components/tab_add_question.py
import streamlit as st
import json
import config
import database
from vector_store import KPSSVectorStore

def render_tab_add_question(api_key: str):
    st.header("➕ Soru Ekleme Ekranı")
    st.caption("Denemelerde çözdüğünüz soruları sisteme kaydedin. Çözüm açıklaması yazmak zorunlu değildir.")

    add_mode = st.radio("Ekleme Yöntemi", ["Tekli Soru Formu", "Toplu JSON Yükleme"], horizontal=True)

    if add_mode == "Tekli Soru Formu":
        with st.form("add_question_form", clear_on_submit=True):
            col1, col2 = st.columns(2)
            with col1:
                ders = st.selectbox("Ders *", config.DERS_LISTESI)
                konu = st.text_input("Konu *", placeholder="Örn: Osmanlı Islahatları, Türkiye İklimi")
                sinav_adi = st.text_input("Sınav / Deneme Adı", placeholder="Örn: 2022 Önlisans KPSS, Yediiklim Deneme 3")
            with col2:
                dogru_cevap = st.selectbox("Doğru Cevap *", ["A", "B", "C", "D", "E"])
                yil = st.number_input("Sınav Yılı", min_value=2000, max_value=2030, value=2024)

            soru_metni = st.text_area("Soru Metni *", placeholder="Soru kökünü buraya girin...", height=120)

            st.subheader("Şıklar (İsteğe Bağlı)")
            sc1, sc2, sc3 = st.columns(3)
            with sc1:
                sik_a = st.text_input("A Şıkkı")
                sik_b = st.text_input("B Şıkkı")
            with sc2:
                sik_c = st.text_input("C Şıkkı")
                sik_d = st.text_input("D Şıkkı")
            with sc3:
                sik_e = st.text_input("E Şıkkı")

            cozum = st.text_area("Ek Not / Özel Çözüm (İsteğe Bağlı)", placeholder="Boş bırakabilirsiniz, RAG asistanı LLM ile cevabı açıklayacaktır.", height=80)

            submitted = st.form_submit_button("💾 Soruyu Verisetine Kaydet")

            if submitted:
                if not soru_metni.strip() or not konu.strip():
                    st.error("❌ Lütfen Soru Metni ve Konu alanlarını doldurun.")
                    return

                q_data = {
                    "ders": ders,
                    "konu": konu,
                    "soru_metni": soru_metni,
                    "sik_a": sik_a, "sik_b": sik_b, "sik_c": sik_c, "sik_d": sik_d, "sik_e": sik_e,
                    "dogru_cevap": dogru_cevap,
                    "cozum": cozum,
                    "sinav_adi": sinav_adi,
                    "yil": int(yil)
                }

                try:
                    q_id = database.add_question(q_data)
                    if api_key:
                        vstore = KPSSVectorStore()
                        vstore.add_question(q_id, q_data, api_key)
                        st.success(f"✅ Soru #{q_id} başarıyla hem SQLite veritabanına hem ChromaDB vektör deposuna kaydedildi!")
                    else:
                        st.warning(f"⚠️ Soru #{q_id} SQLite veritabanına eklendi ancak API Anahtarı olmadığı için ChromaDB'ye eklenemedi!")
                except Exception as e:
                    st.error(f"Soru eklenirken hata oluştu: {e}")

    else:
        st.info("💡 JSON dosyanız her bir elemanı `ders`, `konu`, `soru_metni`, `dogru_cevap` içeren bir liste olmalıdır.")
        uploaded_file = st.file_uploader("JSON Soru Dosyası Yükleyin", type=["json"])
        if uploaded_file:
            try:
                questions_list = json.load(uploaded_file)
                if isinstance(questions_list, list):
                    if st.button(f"📥 {len(questions_list)} Adet Soruyu İçe Aktar"):
                        vstore = KPSSVectorStore() if api_key else None
                        added_count = 0
                        for q in questions_list:
                            q_id = database.add_question(q)
                            if vstore and api_key:
                                vstore.add_question(q_id, q, api_key)
                            added_count += 1
                        st.success(f"🎉 Toplam {added_count} soru verisetine başarıyla eklendi!")
                else:
                    st.error("JSON formatı bir liste [ { ... } ] olmalıdır.")
            except Exception as e:
                st.error(f"JSON okuma hatası: {e}")
```

- [ ] **Step 5: Implement components/tab_question_bank.py**

```python
# components/tab_question_bank.py
import streamlit as st
import pandas as pd
import config
import database
from vector_store import KPSSVectorStore

def render_tab_question_bank(api_key: str):
    st.header("📚 Soru Bankası & Veriseti Yönetimi")
    st.caption("Kaydedilen tüm soruları filtreleyin, arayın veya silin.")

    col1, col2, col3 = st.columns([1, 1, 2])
    with col1:
        f_ders = st.selectbox("Ders Filtresi", ["Tümü"] + config.DERS_LISTESI, key="bank_ders")
    with col2:
        search_query = st.text_input("Arama (Soru, Konu, Sınav)", placeholder="Kelime yazın...", key="bank_search")

    questions = database.get_questions(ders=f_ders, search=search_query)
    st.markdown(f"**Bulunan Soru Sayısı:** {len(questions)}")

    if questions:
        df = pd.DataFrame(questions)
        st.dataframe(
            df[["id", "ders", "konu", "soru_metni", "dogru_cevap", "sinav_adi", "yil", "eklenme_tarihi"]],
            use_container_width=True
        )

        st.subheader("🗑️ Soru Sil")
        q_ids = [q["id"] for q in questions]
        selected_delete_id = st.selectbox("Silinecek Soru ID Seçin", q_ids)
        if st.button("🔴 Seçili Soruyu Sil", type="secondary"):
            database.delete_question(selected_delete_id)
            vstore = KPSSVectorStore()
            vstore.delete_question(selected_delete_id)
            st.success(f"Soru #{selected_delete_id} silindi!")
            st.rerun()
    else:
        st.info("Henüz verisetine kaydedilmiş soru bulunmuyor.")
```

- [ ] **Step 6: Implement components/tab_stats.py**

```python
# components/tab_stats.py
import streamlit as st
import plotly.express as px
import database

def render_tab_stats():
    st.header("📈 Gelişim & İstatistikler")
    st.caption("Verisetinizdeki soruların ders ve konu bazlı dağılımı.")

    stats = database.get_stats()
    m1, m2 = st.columns(2)
    m1.metric("Toplam Kayıtlı Soru", stats["total"])
    m2.metric("Ekli Ders Sayısı", len(stats["by_ders"]))

    if stats["total"] > 0:
        c1, c2 = st.columns(2)

        with c1:
            st.subheader("Ders Dağılımı")
            ders_data = {"Ders": list(stats["by_ders"].keys()), "Sayı": list(stats["by_ders"].values())}
            fig_pie = px.pie(ders_data, names="Ders", values="Sayı", color="Ders", hole=0.4)
            st.plotly_chart(fig_pie, use_container_width=True)

        with c2:
            st.subheader("En Çok Soru Eklenen Konular (Top 10)")
            konu_data = {"Konu": list(stats["by_konu"].keys()), "Soru Sayısı": list(stats["by_konu"].values())}
            fig_bar = px.bar(konu_data, x="Soru Sayısı", y="Konu", orientation="h", color="Soru Sayısı")
            st.plotly_chart(fig_bar, use_container_width=True)
    else:
        st.info("İstatistikleri görüntülemek için lütfen soru ekleyin.")
```

- [ ] **Step 7: Implement app.py**

```python
# app.py
import streamlit as st
import config
from components.tab_rag import render_tab_rag
from components.tab_add_question import render_tab_add_question
from components.tab_question_bank import render_tab_question_bank
from components.tab_stats import render_tab_stats

st.set_page_config(
    page_title="Önlisans KPSS Genel Kültür RAG",
    page_icon="🎓",
    layout="wide"
)

def main():
    st.title("🎓 Önlisans KPSS Genel Kültür Çalışma & RAG Asistanı")

    # Sidebar Configuration
    with st.sidebar:
        st.image("https://img.icons8.com/isometric/100/graduation-cap.png", width=70)
        st.title("Ayarlar")

        api_key = config.get_api_key()
        custom_key = st.text_input(
            "Google Gemini API Key",
            value=api_key,
            type="password",
            help="Google AI Studio'dan aldığınız API Anahtarını girin."
        )

        active_api_key = config.get_api_key(custom_key)

        if active_api_key:
            st.success("⚡ API Anahtarı Aktif")
        else:
            st.warning("⚠️ API Anahtarı Girilmedi")

        st.divider()
        st.markdown("### 📌 KPSS Dersleri")
        for d in config.DERS_LISTESI:
            st.markdown(f"- {d}")

    # Tabs Navigation
    tab1, tab2, tab3, tab4 = st.tabs([
        "🤖 RAG Konu Asistanı",
        "➕ Soru Ekle",
        "📚 Soru Bankası",
        "📈 İstatistikler"
    ])

    with tab1:
        render_tab_rag(active_api_key)

    with tab2:
        render_tab_add_question(active_api_key)

    with tab3:
        render_tab_question_bank(active_api_key)

    with tab4:
        render_tab_stats()

if __name__ == "__main__":
    main()
```

- [ ] **Step 8: Run unit and smoke tests**

Run: `pytest -v`
Expected: ALL PASS

- [ ] **Step 9: Commit**

```bash
git add app.py components/ tests/test_ui_smoke.py
git commit -m "feat: complete streamlit multi-tab UI application"
```
