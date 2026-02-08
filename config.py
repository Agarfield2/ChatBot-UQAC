from pathlib import Path
CHROMA_DIR = "chroma_db"
MODEL_PATH = "models/mistral-7b-instruct-v0.2.Q4_K_M.gguf"

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
TOP_K = 3
DB_PATH = Path("uqac.db")
PERSIST_DIR = "chroma_db" 
COLLECTION = "uqac_mgestion"
EMB_MODEL = "sentence-transformers/all-MiniLM-L6-v2"