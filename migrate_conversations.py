"""Script pour migrer les conversations de uqac.db vers conv.db"""
import sqlite3
from pathlib import Path

# Connexions
uqac_conn = sqlite3.connect("uqac.db")
conv_conn = sqlite3.connect("conv.db")

print("🔄 Migration des conversations de uqac.db vers conv.db...")

try:
    # Copier les conversations
    conversations = uqac_conn.execute("SELECT * FROM conversations").fetchall()
    print(f"📋 {len(conversations)} conversations trouvées")
    
    for conv in conversations:
        conv_conn.execute(
            "INSERT OR IGNORE INTO conversations (id, title, created_at, updated_at) VALUES (?, ?, ?, ?)",
            conv
        )
    
    # Copier les messages
    messages = uqac_conn.execute("SELECT * FROM memory_turns").fetchall()
    print(f"💬 {len(messages)} messages trouvés")
    
    for msg in messages:
        conv_conn.execute(
            "INSERT OR IGNORE INTO memory_turns (id, conversation_id, ts, user_q, bot_a) VALUES (?, ?, ?, ?, ?)",
            msg
        )
    
    conv_conn.commit()
    print("✅ Migration terminée!")
    
    # Supprimer les tables de uqac.db
    print("\n🗑️ Suppression des tables conversations de uqac.db...")
    uqac_conn.execute("DROP TABLE IF EXISTS memory_turns")
    uqac_conn.execute("DROP TABLE IF EXISTS conversations")
    uqac_conn.commit()
    print("✅ Tables supprimées de uqac.db")
    
except Exception as e:
    print(f"❌ Erreur: {e}")
finally:
    uqac_conn.close()
    conv_conn.close()

print("\n🎉 Terminé! Les conversations sont maintenant dans conv.db")
