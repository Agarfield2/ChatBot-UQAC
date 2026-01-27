"""Script pour créer des conversations de test"""
from db import create_conversation, save_memory_turn
from datetime import datetime, timezone

# Créer première conversation
conv1_id = create_conversation("bonjour")
print(f"✅ Conversation 1 créée (ID: {conv1_id})")

# Ajouter message à la première conversation
save_memory_turn("bonjour", "bonjour", conv1_id)
print(f"✅ Message ajouté à conversation 1")

# Créer deuxième conversation
conv2_id = create_conversation("au revoir")
print(f"✅ Conversation 2 créée (ID: {conv2_id})")

# Ajouter message à la deuxième conversation
save_memory_turn("au revoir", "au revoir", conv2_id)
print(f"✅ Message ajouté à conversation 2")

print("\n🎉 Deux conversations de test créées avec succès!")
