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
from typing import List
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
from pathlib import Path

from config import DB_PATH, PERSIST_DIR, COLLECTION, EMB_MODEL, CHROMA_DIR, MODEL_PATH, EMBEDDING_MODEL, TOP_K


# ---------- Lecture SQLite ----------
def fetch_docs_from_sqlite(db_path) -> List[Document]:
    """
    Charge les documents depuis SQLite et les convertit en objets Document (LangChain).
    Chaque Document conserve la source URL dans metadata (obligatoire pour citer la source).
    """
    if isinstance(db_path, str):
        db_path = Path(db_path)
    
    if not db_path.exists():
        raise FileNotFoundError(
            f"Base SQLite introuvable: {db_path}. "
            "Lance d'abord scraper.py pour remplir la table documents."
        )

    conn = sqlite3.connect(str(db_path))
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
            "source": url,       # clé attendue par bot.py
            "url": url,          # alias pratique
            "source_url": url,   # rétro-compat si  l'utilisé ailleurs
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
        chunk_size=800,      # taille de chunk (caractères) réduit pour respecter contexte LLaMA
        chunk_overlap=100,   # recouvrement pour conserver le contexte
    )
    chunks = splitter.split_documents(docs)

    embeddings = HuggingFaceEmbeddings(
        model_name=EMB_MODEL,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )

    # Chroma persistant
    vectordb = Chroma(
        collection_name=COLLECTION,
        persist_directory=PERSIST_DIR,
        embedding_function=embeddings,
    )

    # Ajouter les chunks par batches pour respecter la limite de ChromaDB
    batch_size = 5000
    for i in range(0, len(chunks), batch_size):
        batch = chunks[i:i + batch_size]
        vectordb.add_documents(batch)
    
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