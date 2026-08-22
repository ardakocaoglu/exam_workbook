import chromadb
from chromadb.config import Settings
from google import genai
from typing import List, Dict, Any, Optional
from pathlib import Path
import random
import config

def format_question_doc(q: Dict[str, Any]) -> str:
    lines = [
        f"Ders: {q.get('ders', '')}",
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
        self.client = chromadb.PersistentClient(
            path=self.chroma_dir,
            settings=Settings(anonymized_telemetry=False)
        )
        self.collection = self.client.get_or_create_collection(
            name="kpss_qa_collection",
            metadata={"hnsw:space": "cosine"}
        )

    def _get_embeddings(self, texts: List[str], api_key: str) -> List[List[float]]:
        """Google GenAI Embedding API ile toplu embedding alır."""
        if not texts:
            return []
        client = genai.Client(api_key=api_key)
        response = client.models.embed_content(
            model=config.EMBEDDING_MODEL,
            contents=texts
        )
        return [emb.values for emb in response.embeddings]

    def _get_embedding(self, text: str, api_key: str) -> List[float]:
        embeddings = self._get_embeddings([text], api_key)
        return embeddings[0] if embeddings else []

    def add_question(self, q_id: int, question_dict: Dict[str, Any], api_key: str):
        doc_text = format_question_doc(question_dict)
        embedding = self._get_embedding(doc_text, api_key)
        grup_val = question_dict.get("sinav_turu") or question_dict.get("kpss_grubu") or "KPSS Lisans"
        metadata = {
            "db_id": q_id,
            "ders": question_dict.get("ders", ""),
            "sinav_adi": question_dict.get("sinav_adi", "") or "",
            "yil": int(question_dict.get("yil") or 0),
            "kpss_grubu": grup_val,
            "sinav_turu": grup_val
        }
        self.collection.upsert(
            ids=[str(q_id)],
            embeddings=[embedding],
            documents=[doc_text],
            metadatas=[metadata]
        )

    def add_questions_batch(self, questions: List[Dict[str, Any]], api_key: str, chunk_size: int = 40):
        """Toplu soru listesini batch embedding ile hızla ChromaDB'ye ekler."""
        if not questions:
            return

        for i in range(0, len(questions), chunk_size):
            chunk = questions[i:i + chunk_size]
            docs = [format_question_doc(q) for q in chunk]
            ids = [str(q.get("id")) for q in chunk]
            metadatas = []
            for q in chunk:
                grup_val = q.get("sinav_turu") or q.get("kpss_grubu") or "KPSS Lisans"
                metadatas.append({
                    "db_id": int(q.get("id", 0)),
                    "ders": q.get("ders", ""),
                    "sinav_adi": q.get("sinav_adi", "") or "",
                    "yil": int(q.get("yil") or 0),
                    "kpss_grubu": grup_val,
                    "sinav_turu": grup_val
                })

            embeddings = self._get_embeddings(docs, api_key)
            self.collection.upsert(
                ids=ids,
                embeddings=embeddings,
                documents=docs,
                metadatas=metadatas
            )

    def delete_question(self, q_id: int):
        try:
            self.collection.delete(ids=[str(q_id)])
        except Exception:
            pass

    def search_similar(self, query_text: str, api_key: str, ders: Optional[str] = None, kpss_grubu: Optional[str] = None, sinav_turu: Optional[str] = None, top_k: int = 3, exclude_ids: Optional[List[int]] = None, diversify: bool = False, max_distance: Optional[float] = None) -> List[Dict[str, Any]]:
        if self.collection.count() == 0:
            return []

        query_embedding = self._get_embedding(query_text, api_key)

        conditions = []
        if ders and ders != "Tümü":
            conditions.append({"ders": ders})
        grup_val = sinav_turu or kpss_grubu
        if grup_val and grup_val != "Tümü":
            conditions.append({"kpss_grubu": grup_val})
        if exclude_ids:
            conditions.append({"db_id": {"$nin": [int(i) for i in exclude_ids]}})

        if len(conditions) > 1:
            where_clause = {"$and": conditions}
        elif len(conditions) == 1:
            where_clause = conditions[0]
        else:
            where_clause = None

        fetch_k = min(top_k * 3, self.collection.count()) if diversify else min(top_k, self.collection.count())

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=fetch_k,
            where=where_clause
        )

        formatted_results = []
        if results and results.get("ids") and len(results["ids"][0]) > 0:
            for i in range(len(results["ids"][0])):
                dist = results["distances"][0][i] if "distances" in results else 0.0
                if max_distance is not None and dist > max_distance:
                    continue
                formatted_results.append({
                    "id": int(results["ids"][0][i]),
                    "document": results["documents"][0][i],
                    "metadata": results["metadatas"][0][i],
                    "distance": dist
                })

        if diversify and len(formatted_results) > top_k:
            formatted_results = random.sample(formatted_results, top_k)
        return formatted_results

    def get_ids(self) -> set:
        """Vektör deposundaki tüm soru id'lerini döndürür (senkron kontrolü için)."""
        if self.collection.count() == 0:
            return set()
        ids = set()
        cursor = self.collection.get(include=[])
        for id_str in cursor.get("ids", []):
            try:
                ids.add(int(id_str))
            except (TypeError, ValueError):
                continue
        return ids

    def reindex(self, api_key: str, questions: List[Dict[str, Any]]):
        """SQLite'taki tüm soruları vektör deposunu sıfırlayarak toplu halde hızlıca yeniden indeksler."""
        self.client.delete_collection(self.collection.name)
        self.collection = self.client.get_or_create_collection(
            name="kpss_qa_collection",
            metadata={"hnsw:space": "cosine"}
        )
        self.add_questions_batch(questions, api_key)
