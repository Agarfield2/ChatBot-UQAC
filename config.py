from pathlib import Path
CHROMA_DIR = "chroma_db"
MODEL_PATH = "models/mistral-7b-instruct-v0.2.Q4_K_M.gguf"

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
TOP_K = 2


DB_PATH = Path("uqac.db")               # SQLite (persistée)
PERSIST_DIR = "chroma_db"              # Chroma (persisté)
COLLECTION = "uqac_mgestion"           # Nom de collection
EMB_MODEL = "sentence-transformers/all-MiniLM-L6-v2"  # embeddings locaux (rapide)
