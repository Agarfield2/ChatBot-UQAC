import sqlite3
from pathlib import Path
from datetime import datetime, timezone
import uuid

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
    CREATE TABLE IF NOT EXISTS conversations (
        session_id TEXT PRIMARY KEY,
        title TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS memory_turns (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id TEXT NOT NULL,
        ts TEXT NOT NULL,
        user_q TEXT NOT NULL,
        bot_a TEXT NOT NULL,
        FOREIGN KEY (session_id) REFERENCES conversations(session_id)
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


# ===== Gestion des conversations =====

def create_conversation(title=None):
    """Crée une nouvelle conversation et retourne son session_id"""
    session_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    if title is None:
        title = f"Conversation {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    
    conn = get_conn()
    conn.execute(
        "INSERT INTO conversations(session_id, title, created_at, updated_at) VALUES (?, ?, ?, ?)",
        (session_id, title, now, now)
    )
    conn.commit()
    conn.close()
    return session_id

def list_conversations():
    """Liste toutes les conversations triées par date de mise à jour"""
    conn = get_conn()
    rows = conn.execute("""
        SELECT session_id, title, created_at, updated_at
        FROM conversations
        ORDER BY updated_at DESC
    """).fetchall()
    conn.close()
    return rows

def update_conversation_timestamp(session_id):
    """Met à jour le timestamp d'une conversation"""
    conn = get_conn()
    conn.execute(
        "UPDATE conversations SET updated_at = ? WHERE session_id = ?",
        (datetime.now(timezone.utc).isoformat(), session_id)
    )
    conn.commit()
    conn.close()

def delete_conversation(session_id):
    """Supprime une conversation et tous ses messages"""
    conn = get_conn()
    conn.execute("DELETE FROM memory_turns WHERE session_id = ?", (session_id,))
    conn.execute("DELETE FROM conversations WHERE session_id = ?", (session_id,))
    conn.commit()
    conn.close()

def get_conversation_title(session_id):
    """Récupère le titre d'une conversation"""
    conn = get_conn()
    row = conn.execute(
        "SELECT title FROM conversations WHERE session_id = ?",
        (session_id,)
    ).fetchone()
    conn.close()
    return row[0] if row else None

def update_conversation_title(session_id, title):
    """Met à jour le titre d'une conversation"""
    conn = get_conn()
    conn.execute(
        "UPDATE conversations SET title = ?, updated_at = ? WHERE session_id = ?",
        (title, datetime.now(timezone.utc).isoformat(), session_id)
    )
    conn.commit()
    conn.close()

# ===== Gestion de la mémoire conversationnelle =====

def save_memory_turn(session_id, user_q, bot_a):
    """Sauvegarde un tour de conversation"""
    conn = get_conn()
    conn.execute(
        "INSERT INTO memory_turns(session_id, ts, user_q, bot_a) VALUES (?, ?, ?, ?)",
        (session_id, datetime.now(timezone.utc).isoformat(), user_q, bot_a)
    )
    conn.commit()
    conn.close()
    
    # Met à jour le timestamp de la conversation
    update_conversation_timestamp(session_id)

def load_recent_memory(session_id, k=6):
    """Charge les k derniers tours d'une conversation spécifique"""
    conn = get_conn()
    rows = conn.execute("""
        SELECT user_q, bot_a
        FROM memory_turns
        WHERE session_id = ?
        ORDER BY id DESC
        LIMIT ?
    """, (session_id, k)).fetchall()
    conn.close()
    rows.reverse()
    return rows

def load_full_conversation(session_id):
    """Charge tous les messages d'une conversation"""
    conn = get_conn()
    rows = conn.execute("""
        SELECT user_q, bot_a
        FROM memory_turns
        WHERE session_id = ?
        ORDER BY id ASC
    """, (session_id,)).fetchall()
    conn.close()
    return rows