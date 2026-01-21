"""
indexer.py
---------
Rôle:
- Lire les documents (HTML + PDF) stockés dans SQLite (uqac.db) par scraper.py
- Découper le texte en "chunks" (morceaux) adaptés au RAG
- Calculer des embeddings localement (SentenceTransformers)
- Indexer/persister les chunks dans une base vectorielle locale (ChromaDB)

Pré-requis:
- scraper.py a déjà rempli la table `documents` (url, doc_type, title, content, ...)
- pip install chromadb sentence-transformers langchain langchain-community
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from langchain_community.vectorstores import Chroma
from sentence_transformers import SentenceTransformer


# ---------- Configuration ----------
DB_PATH = Path("uqac.db")               # SQLite (persistée)
PERSIST_DIR = "chroma_db"              # Chroma (persisté)
COLLECTION = "uqac_mgestion"           # Nom de collection
EMB_MODEL = "sentence-transformers/all-MiniLM-L6-v2"  # embeddings locaux (rapide)


# ---------- Lecture SQLite ----------
def fetch_docs_from_sqlite(db_path: Path) -> List[Document]:
    """
    Charge les documents depuis SQLite et les convertit en objets Document (LangChain).
    Chaque Document conserve la source URL dans metadata (obligatoire pour citer la source).
    """
    if not db_path.exists():
        raise FileNotFoundError(
            f"Base SQLite introuvable: {db_path}. "
            "Lance d'abord scraper.py pour remplir la table documents."
        )

    conn = sqlite3.connect(db_path)
    rows = conn.execute(
        "SELECT url, doc_type, COALESCE(title, ''), content FROM documents"
    ).fetchall()
    conn.close()

    docs: List[Document] = []
    for url, doc_type, title, content in rows:
        # Défense: ignorer contenu vide
        if not content or not content.strip():
            continue

        docs.append(
            Document(
                page_content=content,
                metadata={
                    "source_url": url,
                    "doc_type": doc_type,
                    "title": title,
                },
            )
        )

    return docs


# ---------- Indexation ----------
def build_chroma_index(docs: List[Document]) -> int:
    """
    Chunking + embeddings locaux + persistance Chroma.
    Retourne le nombre de chunks indexés.
    """
    # Chunking: adapter selon le modèle et la taille moyenne des textes
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1100,     # taille de chunk (caractères)
        chunk_overlap=150,   # recouvrement pour conserver le contexte
    )
    chunks = splitter.split_documents(docs)

    # Embeddings locaux (zéro coût API)
    st = SentenceTransformer(EMB_MODEL)

    def embed(texts: List[str]):
        # normalize_embeddings=True améliore souvent la similarité cosinus
        return st.encode(texts, normalize_embeddings=True).tolist()

    # Chroma persistant (si déjà existant, il va ajouter — à gérer la stratégie )
    vectordb = Chroma(
        collection_name=COLLECTION,
        persist_directory=PERSIST_DIR,
        embedding_function=embed,
    )

    vectordb.add_documents(chunks)
    vectordb.persist()

    return len(chunks)


def main():
    docs = fetch_docs_from_sqlite(DB_PATH)
    if not docs:
        print("Aucun document trouvé dans SQLite (table documents vide ?).")
        return

    n_chunks = build_chroma_index(docs)
    print(f"Indexation terminée : {n_chunks} chunks ajoutés dans {PERSIST_DIR}/{COLLECTION}")


if __name__ == "__main__":
    main()
