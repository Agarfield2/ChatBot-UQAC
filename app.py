"""
Interface web Streamlit pour le ChatBot UQAC
Style ChatGPT moderne avec gestion de la mémoire conversationnelle
"""

import streamlit as st
from bot import UQACBot

# Configuration de la page
st.set_page_config(
    page_title="ChatBot UQAC",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Style CSS personnalisé pour ressembler à ChatGPT
st.markdown("""
<style>
    /* Style général */
    .stApp {
        background-color: #343541;
    }
    
    /* Cacher le menu hamburger et le footer */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    
    /* Style pour les messages */
    .stChatMessage {
        background-color: #444654;
        border-radius: 8px;
        padding: 1rem;
        margin: 0.5rem 0;
    }
    
    /* Style pour la zone de saisie */
    .stChatInputContainer {
        background-color: #40414f;
        border-radius: 8px;
    }
    
    /* Titre */
    h1 {
        color: #ececf1;
        text-align: center;
        padding: 1rem 0;
    }
    
    /* Sources */
    .source-box {
        background-color: #2d2d39;
        border-left: 3px solid #10a37f;
        padding: 10px;
        margin: 10px 0;
        border-radius: 5px;
        font-size: 0.9em;
    }
    
    /* Sidebar */
    .css-1d391kg {
        background-color: #202123;
    }
</style>
""", unsafe_allow_html=True)

# Initialisation de la session state
if "messages" not in st.session_state:
    st.session_state.messages = []

if "bot" not in st.session_state:
    with st.spinner("🔄 Chargement du modèle et de la base de données..."):
        try:
            st.session_state.bot = UQACBot()
            st.session_state.bot_loaded = True
        except Exception as e:
            st.session_state.bot_loaded = False
            st.session_state.error_message = str(e)

# Sidebar
with st.sidebar:
    st.title("🎓 ChatBot UQAC")
    st.markdown("---")
    
    st.markdown("""
    ### À propos
    Assistant intelligent basé sur le **Manuel de gestion de l'UQAC**.
    
    Posez vos questions sur :
    - Les politiques institutionnelles
    - Les règlements
    - Les procédures administratives
    - Et bien plus !
    """)
    
    st.markdown("---")
    
    # Statistiques
    if st.session_state.messages:
        st.metric("Messages échangés", len(st.session_state.messages))
    
    st.markdown("---")
    
    # Bouton pour effacer la conversation
    if st.button("🗑️ Nouvelle conversation", use_container_width=True):
        st.session_state.messages = []
        st.rerun()
    
    st.markdown("---")
    st.caption("Projet - Atelier 2")
    st.caption("UQAC 2026")

# Header principal
st.title("💬 ChatBot UQAC")
st.caption("🚀 Posez vos questions sur le manuel de gestion de l'UQAC")

# Vérification si le bot est chargé
if not st.session_state.get("bot_loaded", False):
    st.error(f"""
    ❌ **Impossible de charger le bot**
    
    Erreur : {st.session_state.get('error_message', 'Erreur inconnue')}
    
    **Vérifiez que :**
    1. Le scraping a été effectué (`python scraper.py`)
    2. L'indexation est terminée (`python indexer.py`)
    3. Le modèle GPT4All est téléchargé dans `models/`
    4. Le fichier `config.py` pointe vers le bon modèle
    """)
    st.stop()

# Affichage de l'historique des messages
for message in st.session_state.messages:
    with st.chat_message(message["role"], avatar="👤" if message["role"] == "user" else "🤖"):
        st.markdown(message["content"])
        
        # Afficher les sources si présentes
        if "sources" in message and message["sources"]:
            with st.expander("📚 Sources", expanded=False):
                for i, source in enumerate(message["sources"], 1):
                    if source != "inconnu":
                        st.markdown(f"{i}. [{source}]({source})")
                    else:
                        st.markdown(f"{i}. Source inconnue")

# Zone de saisie
if prompt := st.chat_input("Posez votre question sur le manuel de gestion..."):
    # Ajouter le message utilisateur
    st.session_state.messages.append({
        "role": "user",
        "content": prompt
    })
    
    # Afficher le message utilisateur
    with st.chat_message("user", avatar="👤"):
        st.markdown(prompt)
    
    # Générer la réponse
    with st.chat_message("assistant", avatar="🤖"):
        with st.spinner("🔍 Recherche dans le manuel de gestion..."):
            try:
                # Appeler le bot
                result = st.session_state.bot.answer(prompt)
                
                # Afficher la réponse
                st.markdown(result["answer"])
                
                # Afficher les sources
                if result["sources"]:
                    with st.expander("📚 Sources", expanded=False):
                        for i, source in enumerate(result["sources"], 1):
                            if source != "inconnu":
                                st.markdown(f"{i}. [{source}]({source})")
                            else:
                                st.markdown(f"{i}. Source inconnue")
                
                # Ajouter la réponse à l'historique
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": result["answer"],
                    "sources": result["sources"]
                })
                
            except Exception as e:
                st.error(f"❌ Erreur lors de la génération de la réponse : {str(e)}")
                st.exception(e)

# Message d'accueil si pas de messages
if not st.session_state.messages:
    st.info("""
    👋 **Bienvenue !**
    
    Je suis votre assistant pour le Manuel de gestion de l'UQAC.
    
    **Exemples de questions :**
    - Quelle est la politique de planification stratégique ?
    - Comment fonctionne le processus d'admission ?
    - Quels sont les règlements concernant les étudiants ?
    
    Posez votre première question ci-dessous ! 👇
    """)
