import sqlite3
from pathlib import Path
from datetime import datetime, timezone

DB_PATH = Path("uqac.db")

def get_conn():
    con = sqlite3.connect(DB_PATH)
    con.execute("PRAGMA journal_mode=WAL;")
    return con

def init_db():
    conn = get_conn()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS documents (
        url TEXT PRIMARY KEY,
        doc_type TEXT NOT NULL,
        title TEXT,
        content TEXT NOT NULL,
        content_hash TEXT NOT NULL,
        fetched_at TEXT NOT NULL
    )

    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS chunks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        url TEXT NOT NULL,
        doc_type TEXT NOT NULL,
        title TEXT,
        page INTEGER,
        chunk_text TEXT NOT NULL
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS memory_turns (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ts TEXT NOT NULL,
        user_q TEXT NOT NULL,
        bot_a TEXT NOT NULL
    )
    """)
    conn.commit()
    conn.close()

def upsert_document(url, doc_type, title, content, content_hash):
    conn = get_conn()
    conn.execute("""
        INSERT INTO documents (
            url, doc_type, title, content, content_hash, fetched_at
        )
        VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT(url) DO UPDATE SET
            doc_type = excluded.doc_type,
            title = excluded.title,
            content = excluded.content,
            content_hash = excluded.content_hash,
            fetched_at = excluded.fetched_at
    """, (
        url,
        doc_type,
        title,
        content,
        content_hash,
        datetime.now(timezone.utc).isoformat()
    ))
    conn.commit()
    conn.close()

def document_exist_same_hash(url, content_hash):
    conn = get_conn()
    row = conn.execute(
        "SELECT content_hash FROM documents WHERE url = ?",
        (url,)
    ).fetchone()
    conn.close()

    return row is not None and row[0] == content_hash


def save_memory_turn(user_q, bot_a):
    conn = get_conn()
    conn.execute(
        "INSERT INTO memory_turns(ts, user_q, bot_a) VALUES (?, ?, ?)",
        (datetime.now(timezone.utc).isoformat(), user_q, bot_a)
    )
    conn.commit()
    conn.close()

def load_recent_memory(k=6):
    conn = get_conn()
    rows = conn.execute("""
        SELECT user_q, bot_a
        FROM memory_turns
        ORDER BY id DESC
        LIMIT ?
    """, (k,)).fetchall()
    conn.close()
    rows.reverse()

    return rows