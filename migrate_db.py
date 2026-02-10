"""
migrate_db.py
-------------
Script de migration pour mettre à jour la base de données existante
vers le nouveau schéma avec gestion des conversations.

À lancer si il existe une base de données uqac.db avec l'ancien schéma.
"""

import sqlite3
from pathlib import Path
from datetime import datetime, timezone
import uuid

DB_PATH = Path("uqac.db")

def migrate():
    if not DB_PATH.exists():
        print("Aucune base de données trouvée. Lance setup.py pour créer une nouvelle base.")
        return
    
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    
    print("Migration de la base de données...")
    
    # Vérifier si la table conversations existe déjà
    table_check = cur.execute("""
        SELECT name FROM sqlite_master 
        WHERE type='table' AND name='conversations'
    """).fetchone()
    
    if table_check:
        print("La base de données est déjà à jour!")
        conn.close()
        return
    
    # Créer la table conversations
    print("   - Création de la table conversations...")
    cur.execute("""
        CREATE TABLE conversations (
            session_id TEXT PRIMARY KEY,
            title TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)
    
    # Vérifier si la colonne session_id existe déjà dans memory_turns
    columns = cur.execute("PRAGMA table_info(memory_turns)").fetchall()
    column_names = [col[1] for col in columns]
    
    if 'session_id' not in column_names:
        print("   - Migration des anciennes conversations...")
        
        # Créer une nouvelle table memory_turns avec session_id
        cur.execute("""
            CREATE TABLE memory_turns_new (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                ts TEXT NOT NULL,
                user_q TEXT NOT NULL,
                bot_a TEXT NOT NULL,
                FOREIGN KEY (session_id) REFERENCES conversations(session_id)
            )
        """)
        
        # Créer une conversation par défaut pour les anciens messages
        default_session_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        
        # Compter les anciens messages
        count = cur.execute("SELECT COUNT(*) FROM memory_turns").fetchone()[0]
        
        if count > 0:
            cur.execute("""
                INSERT INTO conversations(session_id, title, created_at, updated_at)
                VALUES (?, ?, ?, ?)
            """, (default_session_id, "Conversations précédentes", now, now))
            
            # Copier les anciens messages dans la nouvelle table avec le session_id par défaut
            cur.execute("""
                INSERT INTO memory_turns_new(session_id, ts, user_q, bot_a)
                SELECT ?, ts, user_q, bot_a
                FROM memory_turns
            """, (default_session_id,))
            
            print(f"   ✓ {count} messages migrés vers une nouvelle conversation")
        
        # Remplacer l'ancienne table par la nouvelle
        cur.execute("DROP TABLE memory_turns")
        cur.execute("ALTER TABLE memory_turns_new RENAME TO memory_turns")
    
    conn.commit()
    conn.close()
    
    print("\nMigration terminée avec succès!")
    print("   Tu peux maintenant utiliser streamlit run app.py")

if __name__ == "__main__":
    migrate()
