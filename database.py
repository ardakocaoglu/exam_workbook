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
            eklenme_tarihi TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    columns = [row[1] for row in cursor.execute("PRAGMA table_info(questions)").fetchall()]
    if "konu" in columns:
        cursor.execute("ALTER TABLE questions DROP COLUMN konu")
    if "kullanici_cevabi" not in columns:
        cursor.execute("ALTER TABLE questions ADD COLUMN kullanici_cevabi TEXT")
    if "kpss_grubu" not in columns:
        cursor.execute("ALTER TABLE questions ADD COLUMN kpss_grubu TEXT DEFAULT 'Önlisans'")
        cursor.execute("UPDATE questions SET kpss_grubu = 'Önlisans' WHERE kpss_grubu IS NULL")
    conn.commit()
    conn.close()

def add_question(data: Dict[str, Any], db_path: Path = None) -> int:
    init_db(db_path)
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO questions (ders, soru_metni, sik_a, sik_b, sik_c, sik_d, sik_e, dogru_cevap, cozum, sinav_adi, yil, kullanici_cevabi, kpss_grubu)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
        data.get("kpss_grubu") or "Önlisans"
    ))
    q_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return q_id

def get_questions(ders: Optional[str] = None, search: Optional[str] = None, kpss_grubu: Optional[str] = None, db_path: Path = None) -> List[Dict[str, Any]]:
    init_db(db_path)
    conn = get_connection(db_path)
    cursor = conn.cursor()

    query = "SELECT * FROM questions WHERE 1=1"
    params = []

    if ders and ders != "Tümü":
        query += " AND ders = ?"
        params.append(ders)
    if kpss_grubu and kpss_grubu != "Tümü":
        query += " AND kpss_grubu = ?"
        params.append(kpss_grubu)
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

    cursor.execute("SELECT kpss_grubu, COUNT(*) as count FROM questions GROUP BY kpss_grubu")
    by_grup = {row["kpss_grubu"] or "Önlisans": row["count"] for row in cursor.fetchall()}

    conn.close()
    return {
        "total": total,
        "by_ders": by_ders,
        "by_grup": by_grup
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

def get_wrong_questions(ders: Optional[str] = None, kpss_grubu: Optional[str] = None, include_unanswered: bool = False, db_path: Path = None) -> List[Dict[str, Any]]:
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
    if kpss_grubu and kpss_grubu != "Tümü":
        query += " AND kpss_grubu = ?"
        params.append(kpss_grubu)
    query += " ORDER BY id DESC"
    cursor.execute(query, params)
    rows = cursor.fetchall()
    result = [dict(row) for row in rows]
    conn.close()
    return result
