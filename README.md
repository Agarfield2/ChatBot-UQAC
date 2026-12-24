# ChatBot-UQAC

Chatbot RAG (Retrieval-Augmented Generation) qui répond aux questions sur le [Manuel de gestion de l'UQAC](https://www.uqac.ca/mgestion/) et cite ses sources. Le modèle de langage tourne en local : aucune question n'est envoyée à un service externe.

> **In English:** a RAG chatbot that answers questions about the UQAC management handbook, with source citations, conversation memory and a local LLM.

## Fonctionnalités

- **Réponses fondées sur les documents :** si l'information n'est pas dans le manuel, le chatbot a pour consigne de le dire.
- **Sources citées :** chaque réponse affiche les pages ou les PDF du manuel utilisés.
- **Mémoire de conversation :** les 6 derniers échanges sont pris en compte.
- **Historique :** les conversations sont enregistrées et peuvent être reprises ou supprimées.
- **LLM local :** Mistral 7B Instruct, exécuté avec GPT4All.

## Fonctionnement

```mermaid
flowchart LR
    A["Site UQAC<br/>HTML et PDF"] --> B["scraper.py"]
    B --> C[("SQLite<br/>documents")]
    C --> D["indexer.py<br/>découpage et embeddings"]
    D --> E[("ChromaDB<br/>index vectoriel")]
    Q["Question"] --> F["bot.py"]
    E --> F
    M[("SQLite<br/>mémoire")] --> F
    F --> L["Mistral 7B<br/>local"]
    L --> R["Réponse et sources"]
```

1. **Collecte :** le scraper parcourt les pages `/mgestion/` et les PDF du domaine `uqac.ca`, avec une pause entre les requêtes. Un hash SHA-256 évite de réenregistrer un document inchangé.
2. **Indexation :** le texte est découpé en morceaux de 800 caractères, avec 100 caractères de recouvrement, puis converti en vecteurs avec `all-MiniLM-L6-v2`.
3. **Réponse :** les 2 extraits les plus proches et l'historique récent sont transmis au LLM. Les sources sont ajoutées par le code, et non par le modèle, ce qui évite les liens inventés.

## Technologies

Python, LangChain, ChromaDB, Sentence Transformers, GPT4All, SQLite, Streamlit, Beautiful Soup, pypdf

## Installation

**Prérequis :** Python 3.10 ou plus récent, et environ 7 Go de mémoire vive pour le modèle.

```bash
git clone https://github.com/Agarfield2/ChatBot-UQAC.git
cd ChatBot-UQAC
python -m venv .venv
source .venv/bin/activate      # Windows : .venv\Scripts\activate
pip install -r requirements.txt
```

Téléchargez ensuite [`mistral-7b-instruct-v0.2.Q4_K_M.gguf`](https://huggingface.co/TheBloke/Mistral-7B-Instruct-v0.2-GGUF) (4,4 Go) et placez-le dans un dossier `models/`.

## Utilisation

```bash
python setup.py            # une seule fois : collecte des documents et création de l'index
streamlit run app.py       # interface web
```

La collecte est limitée à 600 URL et prend plusieurs minutes. Pour discuter dans le terminal, lancez `python bot.py`.

## Structure du projet

| Fichier | Rôle |
|---|---|
| `app.py` | Interface Streamlit et gestion des conversations |
| `bot.py` | Recherche des extraits, construction du prompt, réponse et sources |
| `prompts.py` | Consignes données au modèle |
| `scraper.py` | Collecte des pages HTML et des PDF |
| `indexer.py` | Découpage, embeddings et index ChromaDB |
| `db.py` | Documents, conversations et mémoire dans SQLite |
| `config.py` | Modèles, chemins et nombre d'extraits |
| `setup.py` | Première initialisation |
| `migrate_db.py` | Mise à jour d'une ancienne base |

## Limites et pistes d'amélioration

- La qualité des réponses n'est pas encore mesurée : un jeu de questions de référence permettrait de comparer les réglages.
- `all-MiniLM-L6-v2` est surtout entraîné sur de l'anglais. Un modèle multilingue pourrait mieux retrouver les textes français.
- Un reclassement des extraits (reranking) aiderait sur les questions qui touchent plusieurs sections.

## Auteurs

Projet réalisé en équipe à l'Université du Québec à Chicoutimi (UQAC), dans le cadre de la maîtrise en intelligence artificielle. Voir la [liste des contributeurs](https://github.com/Agarfield2/ChatBot-UQAC/graphs/contributors).

## Licence

[MIT](LICENSE)
