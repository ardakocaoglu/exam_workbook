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
            "sinav_adi": question_dict.get("sinav_adi", "") or "",
            "yil": int(question_dict.get("yil") or 0),
            "kpss_grubu": question_dict.get("kpss_grubu") or "Önlisans"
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

    def search_similar(self, query_text: str, api_key: str, ders: Optional[str] = None, kpss_grubu: Optional[str] = None, top_k: int = 3, exclude_ids: Optional[List[int]] = None, diversify: bool = False) -> List[Dict[str, Any]]:
        if self.collection.count() == 0:
            return []

        query_embedding = self._get_embedding(query_text, api_key)

        conditions = []
        if ders and ders != "Tümü":
            conditions.append({"ders": ders})
        if kpss_grubu and kpss_grubu != "Tümü":
            conditions.append({"kpss_grubu": kpss_grubu})
        if exclude_ids:
            conditions.append({"db_id": {"$nin": [int(i) for i in exclude_ids]}})

        if len(conditions) > 1:
            where_clause = {"$and": conditions}
        elif len(conditions) == 1:
            where_clause = conditions[0]
        else:
            where_clause = None

        # Çeşitlilik modunda daha fazla sonuç çekip aralarından rastgele seçim yapılır,
        # böylece aynı soru tekrar sorulduğunda farklı kaynaklar gelir.
        fetch_k = min(top_k * 3, self.collection.count()) if diversify else min(top_k, self.collection.count())

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=fetch_k,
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
        """SQLite'taki tüm soruları vektör deposunu sıfırlayarak yeniden indeksler."""
        self.client.delete_collection(self.collection.name)
        self.collection = self.client.get_or_create_collection(
            name="kpss_qa_collection",
            metadata={"hnsw:space": "cosine"}
        )
        for q in questions:
            self.add_question(q["id"], q, api_key)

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
