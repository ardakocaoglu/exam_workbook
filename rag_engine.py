from google import genai
from typing import Dict, Any, List, Optional
import config
from vector_store import KPSSVectorStore

SYSTEM_PROMPT = """Sen uzman bir Önlisans KPSS Genel Kültür (Tarih, Coğrafya, Vatandaşlık, Güncel Bilgi) öğretmenisin ve eğitim koçusun.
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
