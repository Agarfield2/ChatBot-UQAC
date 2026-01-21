from typing import List
from dataclasses import dataclass

from langchain.memory import ConversationBufferMemory
from langchain_core.documents import Document
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.llms import GPT4All

from config import CHROMA_DIR, MODEL_PATH, EMBEDDING_MODEL, TOP_K
from prompts import SYSTEM_PROMPT

class UQACBot:
    def __init__(self):
        self.embeddings = HuggingFaceEmbeddings(
            model_name=EMBEDDING_MODEL
        )

        self.vectordb = Chroma(
            persist_directory=CHROMA_DIR,
            embedding_function=self.embeddings
        )

        self.llm = GPT4All(
            model=MODEL_PATH,
            max_tokens=512,
            temp=0.2
        )

        self.memory = ConversationBufferMemory(
            return_messages=True
        )

    def retrieve(self, question: str) -> List[Document]:
        return self.vectordb.similarity_search(
            question,
            k=TOP_K
        )

    def build_prompt(self, question: str, docs: List[Document]) -> str:
        context = "\n\n".join(
            f"[Source {i+1}] {doc.page_content}"
            for i, doc in enumerate(docs)
        )

        return f"""
{SYSTEM_PROMPT}

Contexte:
{context}

Question:
{question}

Réponse:
"""

    def answer(self, question: str) -> dict:
        docs = self.retrieve(question)
        prompt = self.build_prompt(question, docs)

        response = self.llm(prompt)

        sources = [
            doc.metadata.get("source", "inconnu")
            for doc in docs
        ]

        return {
            "answer": response.strip(),
            "sources": list(set(sources))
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
