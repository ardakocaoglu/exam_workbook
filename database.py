import sqlite3
from pathlib import Path
from typing import List, Dict, Any, Optional
import config

_INITIALIZED_DBS = set()

def get_connection(db_path: Path = None) -> sqlite3.Connection:
    target_path = db_path or config.DATABASE_PATH
    conn = sqlite3.connect(target_path)
    conn.row_factory = sqlite3.Row
    return conn

def init_db(db_path: Path = None, force: bool = False):
    target_path = str(db_path or config.DATABASE_PATH)
    if not force and target_path in _INITIALIZED_DBS:
        return

    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ders TEXT NOT NULL,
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
            kullanici_cevabi TEXT,
            kpss_grubu TEXT DEFAULT 'KPSS Lisans',
            sinav_turu TEXT DEFAULT 'KPSS Lisans',
            eklenme_tarihi TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    columns = [row[1] for row in cursor.execute("PRAGMA table_info(questions)").fetchall()]
    if "konu" in columns:
        cursor.execute("ALTER TABLE questions DROP COLUMN konu")
    if "sik_a" not in columns:
        cursor.execute("ALTER TABLE questions ADD COLUMN sik_a TEXT")
    if "sik_b" not in columns:
        cursor.execute("ALTER TABLE questions ADD COLUMN sik_b TEXT")
    if "sik_c" not in columns:
        cursor.execute("ALTER TABLE questions ADD COLUMN sik_c TEXT")
    if "sik_d" not in columns:
        cursor.execute("ALTER TABLE questions ADD COLUMN sik_d TEXT")
    if "sik_e" not in columns:
        cursor.execute("ALTER TABLE questions ADD COLUMN sik_e TEXT")
    if "cozum" not in columns:
        cursor.execute("ALTER TABLE questions ADD COLUMN cozum TEXT")
    if "sinav_adi" not in columns:
        cursor.execute("ALTER TABLE questions ADD COLUMN sinav_adi TEXT")
    if "yil" not in columns:
        cursor.execute("ALTER TABLE questions ADD COLUMN yil INTEGER")
    if "kullanici_cevabi" not in columns:
        cursor.execute("ALTER TABLE questions ADD COLUMN kullanici_cevabi TEXT")
    if "kpss_grubu" not in columns:
        cursor.execute("ALTER TABLE questions ADD COLUMN kpss_grubu TEXT DEFAULT 'KPSS Lisans'")
    if "sinav_turu" not in columns:
        cursor.execute("ALTER TABLE questions ADD COLUMN sinav_turu TEXT DEFAULT 'KPSS Lisans'")
        cursor.execute("UPDATE questions SET sinav_turu = kpss_grubu WHERE sinav_turu IS NULL OR sinav_turu = ''")
    cursor.execute("UPDATE questions SET sinav_turu = kpss_grubu WHERE (sinav_turu IS NULL OR sinav_turu = '') AND kpss_grubu IS NOT NULL")
    cursor.execute("UPDATE questions SET kpss_grubu = sinav_turu WHERE (kpss_grubu IS NULL OR kpss_grubu = '') AND sinav_turu IS NOT NULL")

    # İndeksler (Sorgu performansı ve filtreleme hızlandırma)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_questions_ders_grup ON questions(ders, sinav_turu, kpss_grubu)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_questions_user_ans ON questions(kullanici_cevabi, dogru_cevap)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_questions_sinav_yil ON questions(sinav_adi, yil)")

    conn.commit()
    conn.close()
    _INITIALIZED_DBS.add(target_path)

def add_question(data: Dict[str, Any], db_path: Path = None) -> int:
    init_db(db_path)
    conn = get_connection(db_path)
    cursor = conn.cursor()
    grup_val = data.get("sinav_turu") or data.get("kpss_grubu") or "KPSS Lisans"
    cursor.execute("""
        INSERT INTO questions (ders, soru_metni, sik_a, sik_b, sik_c, sik_d, sik_e, dogru_cevap, cozum, sinav_adi, yil, kullanici_cevabi, kpss_grubu, sinav_turu)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data.get("ders", "").strip(),
        data.get("soru_metni", "").strip(),
        data.get("sik_a", "").strip() if data.get("sik_a") else None,
        data.get("sik_b", "").strip() if data.get("sik_b") else None,
        data.get("sik_c", "").strip() if data.get("sik_c") else None,
        data.get("sik_d", "").strip() if data.get("sik_d") else None,
        data.get("sik_e", "").strip() if data.get("sik_e") else None,
        data.get("dogru_cevap", "").strip().upper(),
        data.get("cozum", "").strip() if data.get("cozum") else None,
        data.get("sinav_adi", "").strip() if data.get("sinav_adi") else None,
        int(data["yil"]) if data.get("yil") else None,
        data.get("kullanici_cevabi", "").strip().upper() if data.get("kullanici_cevabi") else None,
        grup_val,
        grup_val
    ))
    q_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return q_id

def bulk_add_questions(questions: List[Dict[str, Any]], db_path: Path = None) -> List[int]:
    """Birden fazla soruyu tek bir veritabanı işleminde (transaction) hızlıca ekler."""
    if not questions:
        return []
    init_db(db_path)
    conn = get_connection(db_path)
    cursor = conn.cursor()
    inserted_ids = []
    try:
        for data in questions:
            grup_val = data.get("sinav_turu") or data.get("kpss_grubu") or "KPSS Lisans"
            cursor.execute("""
                INSERT INTO questions (ders, soru_metni, sik_a, sik_b, sik_c, sik_d, sik_e, dogru_cevap, cozum, sinav_adi, yil, kullanici_cevabi, kpss_grubu, sinav_turu)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                data.get("ders", "").strip() or "Güncel Bilgi",
                data.get("soru_metni", "").strip(),
                data.get("sik_a", "").strip() if data.get("sik_a") else None,
                data.get("sik_b", "").strip() if data.get("sik_b") else None,
                data.get("sik_c", "").strip() if data.get("sik_c") else None,
                data.get("sik_d", "").strip() if data.get("sik_d") else None,
                data.get("sik_e", "").strip() if data.get("sik_e") else None,
                str(data.get("dogru_cevap", "")).strip().upper()[:1],
                data.get("cozum", "").strip() if data.get("cozum") else None,
                data.get("sinav_adi", "").strip() if data.get("sinav_adi") else None,
                int(data["yil"]) if data.get("yil") else None,
                data.get("kullanici_cevabi", "").strip().upper() if data.get("kullanici_cevabi") else None,
                grup_val,
                grup_val
            ))
            inserted_ids.append(cursor.lastrowid)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    return inserted_ids

def update_question(q_id: int, data: Dict[str, Any], db_path: Path = None) -> bool:
    """Mevcut bir sorunun tüm alanlarını günceller."""
    init_db(db_path)
    conn = get_connection(db_path)
    cursor = conn.cursor()
    grup_val = data.get("sinav_turu") or data.get("kpss_grubu") or "KPSS Lisans"
    cursor.execute("""
        UPDATE questions SET
            ders = ?,
            soru_metni = ?,
            sik_a = ?,
            sik_b = ?,
            sik_c = ?,
            sik_d = ?,
            sik_e = ?,
            dogru_cevap = ?,
            cozum = ?,
            sinav_adi = ?,
            yil = ?,
            kullanici_cevabi = ?,
            kpss_grubu = ?,
            sinav_turu = ?
        WHERE id = ?
    """, (
        data.get("ders", "").strip(),
        data.get("soru_metni", "").strip(),
        data.get("sik_a", "").strip() if data.get("sik_a") else None,
        data.get("sik_b", "").strip() if data.get("sik_b") else None,
        data.get("sik_c", "").strip() if data.get("sik_c") else None,
        data.get("sik_d", "").strip() if data.get("sik_d") else None,
        data.get("sik_e", "").strip() if data.get("sik_e") else None,
        data.get("dogru_cevap", "").strip().upper(),
        data.get("cozum", "").strip() if data.get("cozum") else None,
        data.get("sinav_adi", "").strip() if data.get("sinav_adi") else None,
        int(data["yil"]) if data.get("yil") else None,
        data.get("kullanici_cevabi", "").strip().upper() if data.get("kullanici_cevabi") else None,
        grup_val,
        grup_val,
        q_id
    ))
    affected = cursor.rowcount
    conn.commit()
    conn.close()
    return affected > 0

def get_questions(ders: Optional[str] = None, search: Optional[str] = None, kpss_grubu: Optional[str] = None, sinav_turu: Optional[str] = None, db_path: Path = None) -> List[Dict[str, Any]]:
    init_db(db_path)
    conn = get_connection(db_path)
    cursor = conn.cursor()

    query = "SELECT * FROM questions WHERE 1=1"
    params = []

    if ders and ders != "Tümü":
        query += " AND ders = ?"
        params.append(ders)
    
    grup_filter = sinav_turu or kpss_grubu
    if grup_filter and grup_filter != "Tümü":
        query += " AND (sinav_turu = ? OR kpss_grubu = ?)"
        params.extend([grup_filter, grup_filter])
        
    if search:
        query += " AND (soru_metni LIKE ? OR sinav_adi LIKE ?)"
        term = f"%{search}%"
        params.extend([term, term])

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

    cursor.execute("SELECT COALESCE(sinav_turu, kpss_grubu, 'KPSS Lisans') as grup, COUNT(*) as count FROM questions GROUP BY COALESCE(sinav_turu, kpss_grubu, 'KPSS Lisans')")
    by_grup = {row["grup"] or "KPSS Lisans": row["count"] for row in cursor.fetchall()}

    # Performans & Başarı Metrikleri
    cursor.execute("""
        SELECT
            COUNT(CASE WHEN kullanici_cevabi IS NOT NULL AND kullanici_cevabi != '' THEN 1 END) as cozulmus,
            COUNT(CASE WHEN kullanici_cevabi IS NOT NULL AND kullanici_cevabi = dogru_cevap THEN 1 END) as dogru,
            COUNT(CASE WHEN kullanici_cevabi IS NOT NULL AND kullanici_cevabi != '' AND kullanici_cevabi != dogru_cevap THEN 1 END) as yanlis,
            COUNT(CASE WHEN kullanici_cevabi IS NULL OR kullanici_cevabi = '' THEN 1 END) as bos
        FROM questions
    """)
    perf_row = cursor.fetchone()
    cozulmus = perf_row["cozulmus"] or 0
    dogru = perf_row["dogru"] or 0
    yanlis = perf_row["yanlis"] or 0
    bos = perf_row["bos"] or 0
    net = max(0.0, round(dogru - (yanlis * 0.25), 2))
    basari_orani = round((dogru / cozulmus * 100), 1) if cozulmus > 0 else 0.0

    # Ders bazlı başarı dağılımı
    cursor.execute("""
        SELECT
            ders,
            COUNT(*) as total,
            COUNT(CASE WHEN kullanici_cevabi IS NOT NULL AND kullanici_cevabi = dogru_cevap THEN 1 END) as dogru,
            COUNT(CASE WHEN kullanici_cevabi IS NOT NULL AND kullanici_cevabi != '' AND kullanici_cevabi != dogru_cevap THEN 1 END) as yanlis,
            COUNT(CASE WHEN kullanici_cevabi IS NULL OR kullanici_cevabi = '' THEN 1 END) as bos
        FROM questions
        GROUP BY ders
    """)
    by_ders_perf = {}
    for r in cursor.fetchall():
        d_total = r["total"]
        d_dogru = r["dogru"]
        d_yanlis = r["yanlis"]
        d_bos = r["bos"]
        d_cozulen = d_dogru + d_yanlis
        d_net = max(0.0, round(d_dogru - (d_yanlis * 0.25), 2))
        d_oran = round((d_dogru / d_cozulen * 100), 1) if d_cozulen > 0 else 0.0
        by_ders_perf[r["ders"]] = {
            "total": d_total,
            "dogru": d_dogru,
            "yanlis": d_yanlis,
            "bos": d_bos,
            "net": d_net,
            "basari_orani": d_oran
        }

    conn.close()
    return {
        "total": total,
        "by_ders": by_ders,
        "by_grup": by_grup,
        "by_sinav_turu": by_grup,
        "cozulmus": cozulmus,
        "dogru": dogru,
        "yanlis": yanlis,
        "bos": bos,
        "net": net,
        "basari_orani": basari_orani,
        "by_ders_perf": by_ders_perf
    }

def update_user_answer(q_id: int, cevap: Optional[str] = None, db_path: Path = None) -> bool:
    init_db(db_path)
    conn = get_connection(db_path)
    cursor = conn.cursor()
    val = cevap.strip().upper() if cevap and cevap.strip() else None
    cursor.execute("UPDATE questions SET kullanici_cevabi = ? WHERE id = ?", (val, q_id))
    affected = cursor.rowcount
    conn.commit()
    conn.close()
    return affected > 0

def update_user_answers(answers: Dict[int, str], db_path: Path = None) -> int:
    init_db(db_path)
    conn = get_connection(db_path)
    cursor = conn.cursor()
    count = 0
    try:
        for q_id, cevap in answers.items():
            val = cevap.strip().upper() if cevap and cevap.strip() else None
            cursor.execute("UPDATE questions SET kullanici_cevabi = ? WHERE id = ?", (val, q_id))
            count += cursor.rowcount
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    return count

def get_wrong_questions(ders: Optional[str] = None, kpss_grubu: Optional[str] = None, sinav_turu: Optional[str] = None, include_unanswered: bool = False, db_path: Path = None) -> List[Dict[str, Any]]:
    init_db(db_path)
    conn = get_connection(db_path)
    cursor = conn.cursor()
    query = "SELECT * FROM questions WHERE (kullanici_cevabi IS NOT NULL AND kullanici_cevabi != dogru_cevap)"
    params = []
    if include_unanswered:
        query = "SELECT * FROM questions WHERE (kullanici_cevabi IS NOT NULL AND kullanici_cevabi != dogru_cevap) OR kullanici_cevabi IS NULL"
    if ders and ders != "Tümü":
        query += " AND ders = ?"
        params.append(ders)
    
    grup_filter = sinav_turu or kpss_grubu
    if grup_filter and grup_filter != "Tümü":
        query += " AND (sinav_turu = ? OR kpss_grubu = ?)"
        params.extend([grup_filter, grup_filter])
        
    query += " ORDER BY id DESC"
    cursor.execute(query, params)
    rows = cursor.fetchall()
    result = [dict(row) for row in rows]
    conn.close()
    return result

def get_existing_exam_names(db_path: Path = None) -> List[str]:
    """Veritabanında daha önce kaydedilmiş tekil sınav/deneme adlarını listeler."""
    init_db(db_path)
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT sinav_adi FROM questions WHERE sinav_adi IS NOT NULL AND sinav_adi != '' ORDER BY sinav_adi ASC")
    names = [row[0] for row in cursor.fetchall()]
    conn.close()
    return names

def get_existing_exam_types(db_path: Path = None) -> List[str]:
    """Veritabanında kayıtlı tekil sınav türlerini listeler."""
    init_db(db_path)
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT COALESCE(sinav_turu, kpss_grubu) as grup FROM questions WHERE grup IS NOT NULL AND grup != '' ORDER BY grup ASC")
    types = [row[0] for row in cursor.fetchall() if row[0]]
    conn.close()
    return types

