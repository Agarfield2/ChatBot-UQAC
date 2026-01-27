from typing import List
from dataclasses import dataclass

from langchain_core.documents import Document
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.llms import GPT4All

from config import CHROMA_DIR, MODEL_PATH, EMBEDDING_MODEL, TOP_K, COLLECTION
from prompts import SYSTEM_PROMPT
from db import load_recent_memory, save_memory_turn


class UQACBot:
    def __init__(self):
        self.embeddings = HuggingFaceEmbeddings(
            model_name=EMBEDDING_MODEL
        )

        self.vectordb = Chroma(
            persist_directory=CHROMA_DIR,
            collection_name=COLLECTION,
            embedding_function=self.embeddings
        )

        self.llm = GPT4All(
            model=MODEL_PATH,
            max_tokens=1024,
            temp=0.2,
            backend="llama-cuda"  # garde seulement le backend
        )



    def retrieve(self, question: str) -> List[Document]:
        return self.vectordb.similarity_search(
            question,
            k=TOP_K
        )

    def build_prompt(
        self,
        question: str,
        docs: List[Document],
        memory_turns: List[tuple]
    ) -> str:

        context = "\n\n".join(
            f"[Source {i+1}] (URL: {doc.metadata.get('source_url', 'inconnu')})\n{doc.page_content}"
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

Contexte (extraits du manuel):
{context}

Question:
{question}

Consignes:
- Réponds uniquement avec les informations du Contexte.
- Ne réponds pas si l'information n'est pas dans le Contexte.
- N'invente pas d'URLs.

Réponse:
"""

    def answer(self, question: str, conversation_id: int = None) -> dict:
        # 1) Charger mémoire récente de la conversation spécifique
        memory_turns = load_recent_memory(conversation_id, k=6) if conversation_id else []

        # 2) Récupération RAG
        docs = self.retrieve(question)

        # 3) Construction du prompt
        prompt = self.build_prompt(question, docs, memory_turns)

        # 4) Génération via LLM local
        response = self.llm.invoke(prompt).strip()

        # 5) Sauvegarde mémoire dans la conversation
        if conversation_id:
            save_memory_turn(question, response, conversation_id)

        # 6) Sources
        #sources = [doc.metadata.get("source", "inconnu") for doc in docs]
        sources = [doc.metadata.get("source_url") or doc.metadata.get("source") or "inconnu" for doc in docs]

        return {
            "answer": response,
            "sources": list(dict.fromkeys(sources))
        }


if __name__ == "__main__":
    bot = UQACBot()

    while True:
        q = input("Vous : ")
        if q.lower() in {"exit", "quit"}:
            break

        result = bot.answer(q)

        print("\nAssistant :")
        print(result["answer"])

        print("\nSources :")
        for s in result["sources"]:
            print("- ", s)
