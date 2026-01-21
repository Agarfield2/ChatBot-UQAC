# ChatBot-UQAC
Implémentation d’un chatbot avec les connaisssances de l'UQAC
Structure proposée :

uqac_rag_bot/
├── scraper.py          # Moissonnage (crawl) + extraction HTML/PDF
├── db.py               # Base de données SQLite (documents, chunks, mémoire)
├── indexer.py          # Chunking + embeddings locaux + indexation vectorielle
├── bot.py              # Chatbot (LangGraph, RAG, mémoire, citations des sources)
├── prompts.py          # prompts système / templates
├── config.py           # chemins, paramètres globaux
├── models/             # Modèle LLM local (GPT4All, format .gguf)
├── chroma_db/          # Base vectorielle persistée (ChromaDB)
└── uqac.db             # Base SQLite persistée

N’hésitez pas à me dire si vous voyez une meilleure organisation ou des ajustements à faire.
