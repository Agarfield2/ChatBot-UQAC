from typing import List

from langchain_core.documents import Document
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.llms import GPT4All

from config import CHROMA_DIR, MODEL_PATH, EMBEDDING_MODEL, TOP_K, COLLECTION
from prompts import SYSTEM_PROMPT
from db import load_recent_memory, save_memory_turn, create_conversation


def extract_mgestion_sources(docs: List[Document]) -> List[str]:
    """Extrait et dédoublonne uniquement les sources provenant du Manuel de gestion (/mgestion/ ou manuel-gestion)."""
    sources = []
    for d in docs:
        s = d.metadata.get("source_url") or d.metadata.get("source") or d.metadata.get("url") or ""
        
        # Accepter les URLs du Manuel de gestion (HTML et PDF)
        if s and ("uqac.ca/mgestion/" in s or "manuel-gestion" in s):
            sources.append(s)
    
    return list(dict.fromkeys(sources))  # dédoublonnage


class UQACBot:
    def __init__(self):
        self.embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)

        self.vectordb = Chroma(
            persist_directory=CHROMA_DIR,
            collection_name=COLLECTION,
            embedding_function=self.embeddings
        )

    
        self.llm = GPT4All(
            model=MODEL_PATH,
            max_tokens=8192,
            temp=0.2,
            backend="llama-cuda"  # garde seulement le backend
        )



    def retrieve(self, question: str) -> List[Document]:
        return self.vectordb.similarity_search(question, k=TOP_K)

    def build_prompt(self, question: str, docs: List[Document], memory_turns: List[tuple]) -> str:
        context = "\n\n".join(
            f"[Extrait {i+1}] {doc.page_content}"
            for i, doc in enumerate(docs)
        )


        memory_text = "\n".join(
            f"Utilisateur: {q}\nAssistant: {a}"
            for q, a in memory_turns
        )

        return f"""
{SYSTEM_PROMPT}

Historique récent (mémoire de conversation):
{memory_text}

CONTEXTE :
{context}

DEMANDE UTILISATEUR :
{question}

Règles :
- Réponds uniquement à partir du CONTEXTE.
- Si l'information n'est pas dans le contexte, répond exactement :
  "L'information demandée ne figure pas dans le Manuel de gestion de l'UQAC."
- Réponds uniquement par la réponse (pas de section "Sources", pas de répétition de la question).

RÉPONDS ICI :
"""

    def answer(self, question: str, session_id: str) -> dict:
        memory_turns = load_recent_memory(session_id, k=6)
        docs = self.retrieve(question)
        prompt = self.build_prompt(question, docs, memory_turns)

        response = self.llm.invoke(prompt).strip()

        save_memory_turn(session_id, question, response)

        # Sources contrôlées par le code, filtrées /mgestion/
        sources = extract_mgestion_sources(docs)
        if not sources:
            sources = ["(source présente dans le Manuel de gestion, page exacte non identifiée)"]

        return {"answer": response, "sources": sources}


if __name__ == "__main__":
    bot = UQACBot()
    
    # Créer une nouvelle session de test
    session_id = create_conversation("Test CLI")
    print(f"Session créée: {session_id}\n")

    while True:
        q = input("Vous : ")
        if q.lower() in {"exit", "quit"}:
            break

        result = bot.answer(q, session_id)

        print("\nAssistant :")
        print(result["answer"])

        print("\nSources :")
        for s in result["sources"]:
            print("- ", s)
