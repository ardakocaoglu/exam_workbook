from google import genai
from typing import Dict, Any, List, Optional
import json
import re
import config
import database
from vector_store import KPSSVectorStore, format_question_doc

SYSTEM_PROMPT = """Sen uzman bir KPSS Genel Kültür (Tarih, Coğrafya, Vatandaşlık, Güncel Bilgi) öğretmenisin ve eğitim koçusun.
Sana verilen çıkmış/deneme soruları bağlamını (context) kullanarak kullanıcının sorularını açıkla, doğru cevapların gerekçesini belirt, KPSS müfredatına uygun püf noktalarını ve hafıza tekniklerini anlat.

Aşağıdaki kurallara kesinlikle uy:
1. Yanıtlarını Türkçe, net ve öğretmen edasıyla ver.
2. Bağlamda soru verilmişse, soru metni ve doğru cevaptan yola çıkarak konuyu ve çözümü detaylıca anlat.
3. Eğer bağlamda aranan konuyla ilgili doğrudan bir çıkmış soru yoksa, kendi KPSS Genel Kültür bilgini kullanarak soruyu yanıtla ve verisetinde henüz bu konuyla ilgili soru olmadığını nazikçe belirt.
4. Başlıklar ve maddeler kullanarak yanıtı okunabilir kıl.
"""

BENZER_SORU_PROMPT = """Sen uzman bir KPSS Genel Kültür soru yazarısın.
Kullanıcı bir konu belirtti; verisetindeki örnek soruları stil ve zorluk referansı olarak kullan.

Kurallar:
1. Bağlamdaki soruların BİREBİR AKTARIMI YASAK: aynı bilgiyi soran farklı sorular üret.
2. KPSS formatına uygun 5 şıklı (A-E) sorular üret, tek doğru cevap olsun.
3. Her soruya kısa bir çözüm açıklaması ekle.
4. ÇIKTI FORMATINA kesinlikle uy; format dışına hiçbir şey yazma.

ÇIKTI FORMATI (sadece geçerli JSON, başka metin yok):
[
  {
    "ders": "<Tarih/Coğrafya/Vatandaşlık/Güncel Bilgi>",
    "soru_metni": "...",
    "sik_a": "...", "sik_b": "...", "sik_c": "...", "sik_d": "...", "sik_e": "...",
    "dogru_cevap": "<A-E>",
    "cozum": "..."
  }
]
"""

YANLIS_ANALIZ_PROMPT = """Sen uzman bir KPSS Genel Kültür öğretmeni ve eğitim koçusun.
Bağlamda kullanıcının denemelerde yanlış cevapladığı sorular listeleniyor.

Görevin:
1. Bu yanlışlardan yola çıkarak kullanıcının zayıf olduğu konuları/kazanımları teşhis et.
2. Her zayıf konu için neden yanılıyor olabileceğini (kavram karışıklığı, bilgi eksiği, dikkat hatası vb.) değerlendir.
3. Öncelik sırasına koymuş, uygulanabilir bir çalışma planı öner (konu anlatımı kaynağı, hangi konudan kaç soru çözülmeli).
4. Bağlamdaki soruların doğru cevaplarını da kısaca açıkla.
Yanıtını başlıklar ve maddelerle okunabilir şekilde Türkçe ver.
"""


class KPSSRAGEngine:
    def __init__(self, vector_store: Optional[KPSSVectorStore] = None):
        self.vector_store = vector_store or KPSSVectorStore()

    def _retrieve(self, user_query: str, api_key: str, ders_filter: Optional[str], grup_filter: Optional[str], top_k: int, exclude_ids: Optional[List[int]]) -> List[Dict[str, Any]]:
        """Exclude listesiyle arama yapar; havuz tükenirse exclude yokken tekrar dener."""
        sources = self.vector_store.search_similar(
            query_text=user_query,
            api_key=api_key,
            ders=ders_filter,
            kpss_grubu=grup_filter,
            top_k=top_k,
            exclude_ids=exclude_ids,
            diversify=True
        )
        if not sources and exclude_ids:
            # Havuz tükendi: geçmiş exclude listesi sıfırlanmış gibi baştan başlanır
            sources = self.vector_store.search_similar(
                query_text=user_query,
                api_key=api_key,
                ders=ders_filter,
                kpss_grubu=grup_filter,
                top_k=top_k,
                diversify=True
            )
        return sources

    def _build_context(self, sources: List[Dict[str, Any]]) -> str:
        if not sources:
            return "Verisetinde bu aramayla doğrudan eşleşen kayıtlı soru bulunamadı."
        context_blocks = []
        for idx, s in enumerate(sources, 1):
            meta = s.get("metadata", {})
            sinav_info = f" ({meta.get('sinav_adi', '')} {meta.get('yil', '')})".strip()
            context_blocks.append(f"--- KAYNAK SORU #{idx}{sinav_info} ---\n{s['document']}")
        return "\n\n".join(context_blocks)

    def _call_llm(self, api_key: str, system_prompt: str, prompt: str) -> str:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=config.LLM_MODEL,
            contents=[system_prompt, prompt]
        )
        return response.text

    def generate_response(self, user_query: str, api_key: str, ders_filter: Optional[str] = None, grup_filter: Optional[str] = None, top_k: int = 3, exclude_ids: Optional[List[int]] = None, mode: str = "sohbet", generate_count: int = 3) -> Dict[str, Any]:
        """mode: 'sohbet' (konu anlatımı), 'benzer' (benzer soru üret), 'yanlis' (yanlış analizi)"""
        if mode == "yanlis":
            yanlislar = database.get_wrong_questions(ders=ders_filter, kpss_grubu=grup_filter)
            yanlislar = yanlislar[:top_k]
            context_str = "\n\n".join(
                f"--- YANLIŞ SORU #{i} ---\n{format_question_doc(q)}\n(Kullanıcının cevabı: {q.get('kullanici_cevabi') or '?'}, Doğru cevap: {q.get('dogru_cevabi')})"
                for i, q in enumerate(yanlislar, 1)
            ) or "Verisetinde yanlış işaretlenmiş soru bulunmuyor."
            prompt = f"""BAĞLAM - KULLANICININ YANLIŞ CEVAPLADIĞI SORULAR:
{context_str}

KULLANICININ İSTEĞİ:
{user_query}
"""
            text = self._call_llm(api_key, YANLIS_ANALIZ_PROMPT, prompt)
            return {"text": text, "sources": [], "generated_questions": []}

        sources = self._retrieve(user_query, api_key, ders_filter, grup_filter, top_k, exclude_ids)
        context_str = self._build_context(sources)

        if mode == "benzer":
            ders_notu = f" Sorular şu derse ait olsun: {ders_filter}." if ders_filter and ders_filter != "Tümü" else ""
            prompt = f"""BAĞLAM - VERİSETİNDEKİ ÖRNEK SORULAR:
{context_str}

KULLANICININ KONUSU / İSTEĞİ:
{user_query}
{ders_notu} Tam olarak {generate_count} adet YENİ soru üret.
"""
            raw = self._call_llm(api_key, BENZER_SORU_PROMPT, prompt)
            generated = self._parse_generated_questions(raw)
            return {"text": raw, "sources": sources, "generated_questions": generated}

        prompt = f"""BAĞLAMDAKİ ÇIKMIŞ / DENEME SORULARI:
{context_str}

KULLANICININ SORUSU VEYA İSTEĞİ:
{user_query}

Lütfen yukarıdaki bağlam sorularını inceleyerek kullanıcının sorusunu KPSS Genel Kültür müfredatına uygun olarak ayrıntılı bir şekilde yanıtla ve açıkla.
"""
        text = self._call_llm(api_key, SYSTEM_PROMPT, prompt)
        return {"text": text, "sources": sources, "generated_questions": []}

    def _parse_generated_questions(self, raw: str) -> List[Dict[str, Any]]:
        """LLM yanıtından JSON soru listesini çıkarır; parse edilemezse boş liste döner."""
        match = re.search(r"\[.*\]", raw, re.DOTALL)
        if not match:
            return []
        try:
            data = json.loads(match.group(0))
        except json.JSONDecodeError:
            return []
        questions = []
        if isinstance(data, list):
            for q in data:
                if not isinstance(q, dict) or not q.get("soru_metni") or not q.get("dogru_cevap"):
                    continue
                questions.append({
                    "ders": q.get("ders") or "Güncel Bilgi",
                    "soru_metni": q.get("soru_metni", ""),
                    "sik_a": q.get("sik_a"), "sik_b": q.get("sik_b"), "sik_c": q.get("sik_c"),
                    "sik_d": q.get("sik_d"), "sik_e": q.get("sik_e"),
                    "dogru_cevap": str(q.get("dogru_cevap", "")).strip().upper()[:1],
                    "cozum": q.get("cozum"),
                })
        return questions
