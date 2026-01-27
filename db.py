import sqlite3
from pathlib import Path
from datetime import datetime, timezone

DB_PATH = Path("uqac.db")
CONV_DB_PATH = Path("conv.db")

def get_conn():
    """Connexion pour les documents (scraping)"""
    con = sqlite3.connect(DB_PATH)
    con.execute("PRAGMA journal_mode=WAL;")
    return con

def get_conv_conn():
    """Connexion pour les conversations"""
    con = sqlite3.connect(CONV_DB_PATH)
    con.execute("PRAGMA journal_mode=WAL;")
    return con

def init_db():
    # Base documents (uqac.db)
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
    
    conn.commit()
    conn.close()
    
    # Base conversations (conv.db)
    conv_conn = get_conv_conn()
    conv_cur = conv_conn.cursor()

    conv_cur.execute("""
    CREATE TABLE IF NOT EXISTS conversations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )
    """)

    conv_cur.execute("""
    CREATE TABLE IF NOT EXISTS memory_turns (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        conversation_id INTEGER NOT NULL,
        ts TEXT NOT NULL,
        user_q TEXT NOT NULL,
        bot_a TEXT NOT NULL,
        FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
    )
    """)
    
    conv_conn.commit()
    conv_conn.close()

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


def save_memory_turn(user_q, bot_a, conversation_id):
    """Sauvegarde un tour de conversation dans une conversation spécifique"""
    conn = get_conv_conn()
    conn.execute(
        "INSERT INTO memory_turns(conversation_id, ts, user_q, bot_a) VALUES (?, ?, ?, ?)",
        (conversation_id, datetime.now(timezone.utc).isoformat(), user_q, bot_a)
    )
    # Mettre à jour updated_at de la conversation
    conn.execute(
        "UPDATE conversations SET updated_at = ? WHERE id = ?",
        (datetime.now(timezone.utc).isoformat(), conversation_id)
    )
    conn.commit()
    conn.close()

def load_recent_memory(conversation_id, k=6):
    """Charge les k derniers tours d'une conversation spécifique"""
    conn = get_conv_conn()
    rows = conn.execute("""
        SELECT user_q, bot_a
        FROM memory_turns
        WHERE conversation_id = ?
        ORDER BY id DESC
        LIMIT ?
    """, (conversation_id, k)).fetchall()
    conn.close()
    rows.reverse()
    return rows


# Gestion des conversations
def create_conversation(title="Nouvelle conversation"):
    """Crée une nouvelle conversation et retourne son ID"""
    conn = get_conv_conn()
    now = datetime.now(timezone.utc).isoformat()
    cur = conn.execute(
        "INSERT INTO conversations(title, created_at, updated_at) VALUES (?, ?, ?)",
        (title, now, now)
    )
    conversation_id = cur.lastrowid
    conn.commit()
    conn.close()
    return conversation_id

def get_all_conversations():
    """Récupère toutes les conversations triées par date de modification"""
    conn = get_conv_conn()
    rows = conn.execute("""
        SELECT id, title, created_at, updated_at
        FROM conversations
        ORDER BY updated_at DESC
    """).fetchall()
    conn.close()
    return rows

def get_conversation(conversation_id):
    """Récupère les détails d'une conversation"""
    conn = get_conv_conn()
    row = conn.execute(
        "SELECT id, title, created_at, updated_at FROM conversations WHERE id = ?",
        (conversation_id,)
    ).fetchone()
    conn.close()
    return row

def update_conversation_title(conversation_id, new_title):
    """Met à jour le titre d'une conversation"""
    conn = get_conv_conn()
    conn.execute(
        "UPDATE conversations SET title = ?, updated_at = ? WHERE id = ?",
        (new_title, datetime.now(timezone.utc).isoformat(), conversation_id)
    )
    conn.commit()
    conn.close()

def delete_conversation(conversation_id):
    """Supprime une conversation et tous ses messages"""
    conn = get_conv_conn()
    conn.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))
    conn.commit()
    conn.close()

def get_conversation_messages(conversation_id):
    """Récupère tous les messages d'une conversation"""
    conn = get_conv_conn()
    rows = conn.execute("""
        SELECT ts, user_q, bot_a
        FROM memory_turns
        WHERE conversation_id = ?
        ORDER BY id ASC
    """, (conversation_id,)).fetchall()
    conn.close()
    return rows

def reset_conversations():
    """Supprime toutes les conversations et les messages"""
    conn = get_conv_conn()
    conn.execute("DELETE FROM memory_turns")
    conn.execute("DELETE FROM conversations")
    conn.commit()
    conn.close()