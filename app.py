"""
Interface web Streamlit pour le ChatBot UQAC avec gestion de conversations multiples
Design minimaliste
"""

import streamlit as st
from datetime import datetime
from bot import UQACBot
from db import (
    create_conversation, 
    get_all_conversations, 
    get_conversation_messages,
    delete_conversation,
    update_conversation_title,
    init_db
)

# Initialisation de la base de données
init_db()

# Configuration de la page
st.set_page_config(
    page_title="ChatBot UQAC",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Style CSS professionnel inspiré de Claude
st.markdown("""
<style>
    /* Import de Google Fonts */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
    
    /* Reset et base */
    * {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    }
    
    /* Background principal */
    .stApp {
        background: linear-gradient(135deg, #f5f7fa 0%, #e8ecf1 100%);
    }
    
    /* Header custom */
    .main-header {
        text-align: center;
        padding: 2rem 0 1.5rem 0;
        background: white;
        border-bottom: 1px solid #e5e7eb;
        margin-bottom: 2rem;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
    }
    
    .main-title {
        font-size: 1.75rem;
        font-weight: 700;
        color: #1a1a1a;
        margin: 0;
        letter-spacing: -0.02em;
    }
    
    .main-subtitle {
        font-size: 0.95rem;
        color: #6b7280;
        margin-top: 0.5rem;
        font-weight: 400;
    }
    
    /* Messages utilisateur et assistant */
    .stChatMessage {
        background: transparent !important;
        border: none !important;
        padding: 1.5rem 0 !important;
        display: flex !important;
    }
    
    /* Message utilisateur - aligné à droite */
    [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) {
        justify-content: flex-end !important;
    }
    
    [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) > div {
        flex-direction: row-reverse !important;
    }
    
    /* Message assistant - aligné à gauche */
    [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-assistant"]) {
        justify-content: flex-start !important;
    }
    
    [data-testid="stChatMessageContent"] {
        background: white;
        border-radius: 12px;
        padding: 1.25rem 1.5rem;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
        border: 1px solid #e5e7eb;
        line-height: 1.7;
        color: #1f2937;
        max-width: 70%;
        margin: 0 0.5rem;
    }
    
    /* Message utilisateur - style différent */
    [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) [data-testid="stChatMessageContent"] {
        background: #f0f4f8;
        border-color: #d1d5db;
        margin-right: 0;
    }
    
    /* Zone de saisie */
    .stChatInputContainer {
        border-top: 1px solid #e5e7eb;
        padding: 1.5rem 0;
        background: white;
    }
    
    .stChatInputContainer textarea {
        border-radius: 12px !important;
        border: 1.5px solid #d1d5db !important;
        padding: 0.875rem 1rem !important;
        font-size: 0.95rem !important;
        line-height: 1.5 !important;
        box-shadow: 0 1px 2px rgba(0, 0, 0, 0.05) !important;
        transition: all 0.2s ease;
    }
    
    .stChatInputContainer textarea:focus {
        border-color: #3b82f6 !important;
        box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1) !important;
        outline: none !important;
    }
    
    /* Expander pour les sources */
    .streamlit-expanderHeader {
        background: #f9fafb;
        border-radius: 8px;
        border: 1px solid #e5e7eb;
        padding: 0.75rem 1rem;
        font-weight: 500;
        color: #374151;
        font-size: 0.9rem;
    }
    
    .streamlit-expanderContent {
        background: #fefefe;
        border: 1px solid #e5e7eb;
        border-top: none;
        border-radius: 0 0 8px 8px;
        padding: 1rem;
    }
    
    /* Liens */
    a {
        color: #3b82f6;
        text-decoration: none;
        transition: color 0.2s;
    }
    
    a:hover {
        color: #2563eb;
        text-decoration: underline;
    }
    
    /* Sidebar - TOUJOURS VISIBLE ET FORCÉE */
    section[data-testid="stSidebar"] {
        background: white !important;
        border-right: 1px solid #e5e7eb !important;
        min-width: 300px !important;
        max-width: 300px !important;
        transform: none !important;
        transition: none !important;
    }
    
    section[data-testid="stSidebar"] > div {
        background: white !important;
        width: 300px !important;
    }
    
    /* Forcer l'affichage même si collapsed */
    section[data-testid="stSidebar"][aria-expanded="false"] {
        margin-left: 0 !important;
        transform: translateX(0) !important;
    }
    
    /* Cacher le bouton de collapse */
    button[kind="header"] {
        display: none !important;
    }
    
    [data-testid="collapsedControl"] {
        display: none !important;
    }
    
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {
        color: #374151;
    }
    
    /* Boutons dans sidebar - style liste de conversations */
    section[data-testid="stSidebar"] .stButton button {
        width: 100%;
        text-align: left;
        border-radius: 8px;
        padding: 0.75rem 1rem;
        margin-bottom: 0.5rem;
        font-weight: 400;
        border: 1px solid transparent;
        background: transparent;
        color: #374151;
        transition: all 0.2s ease;
    }
    
    section[data-testid="stSidebar"] .stButton button:hover {
        background: #f3f4f6;
        border-color: #e5e7eb;
    }
    
    /* Boutons principaux */
    .stButton button {
        border-radius: 8px;
        font-weight: 500;
        transition: all 0.2s ease;
        border: 1px solid #d1d5db;
        background: white;
        color: #374151;
    }
    
    .stButton button:hover {
        background: #f3f4f6;
        border-color: #9ca3af;
    }
    
    /* Messages d'info/erreur */
    .stAlert {
        border-radius: 12px;
        border: 1px solid #e5e7eb;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
    }
    
    /* Cacher éléments Streamlit par défaut */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    
    /* Spinner */
    .stSpinner > div {
        border-top-color: #3b82f6 !important;
    }
    
    /* Metrics dans sidebar */
    [data-testid="stMetricValue"] {
        font-size: 1.5rem;
        font-weight: 600;
        color: #1f2937;
    }
    
    /* Conversation item active */
    .conversation-active button {
        background: #eff6ff !important;
        border-color: #3b82f6 !important;
        color: #1e40af !important;
        font-weight: 500 !important;
    }
</style>
""", unsafe_allow_html=True)

# Initialisation de la session state
if "bot" not in st.session_state:
    with st.spinner("Chargement du modèle..."):
        try:
            st.session_state.bot = UQACBot()
            st.session_state.bot_loaded = True
        except Exception as e:
            st.session_state.bot_loaded = False
            st.session_state.error_message = str(e)

# Initialiser current_conversation_id s'il n'existe pas
if "current_conversation_id" not in st.session_state:
    # Charger les conversations existantes
    conversations = get_all_conversations()
    if conversations:
        # Utiliser la conversation la plus récente
        st.session_state.current_conversation_id = conversations[0][0]
    else:
        # Créer une première conversation
        st.session_state.current_conversation_id = create_conversation("Première conversation")

# Initialiser messages si nécessaire
if "messages" not in st.session_state:
    st.session_state.messages = []

# Fonction pour charger les messages d'une conversation
def load_conversation_messages(conversation_id):
    """Charge les messages depuis la base de données"""
    messages = []
    db_messages = get_conversation_messages(conversation_id)
    for ts, user_q, bot_a in db_messages:
        messages.append({"role": "user", "content": user_q})
        messages.append({"role": "assistant", "content": bot_a, "sources": []})
    return messages

# Fonction pour créer une nouvelle conversation
def new_conversation():
    """Crée une nouvelle conversation et bascule dessus"""
    title = f"Conversation {datetime.now().strftime('%d/%m %H:%M')}"
    new_id = create_conversation(title)
    st.session_state.current_conversation_id = new_id
    st.session_state.messages = []

# Sidebar avec liste des conversations
with st.sidebar:
    st.markdown("### 💬 Conversations")
    
    # Bouton nouvelle conversation
    if st.button("➕ Nouvelle conversation", use_container_width=True, key="new_conv"):
        new_conversation()
        st.rerun()
    
    st.markdown("---")
    
    # Liste des conversations
    conversations = get_all_conversations()
    
    if conversations:
        st.markdown("**Historique**")
        
        for conv_id, title, created_at, updated_at in conversations:
            # Déterminer si c'est la conversation active
            is_active = (conv_id == st.session_state.current_conversation_id)
            
            # Définir les emojis en dehors des f-strings
            icon = "📍" if is_active else "💬"
            display_title = f"{title[:30]}..." if len(title) > 30 else title
            
            col1, col2 = st.columns([4, 1])
            
            with col1:
                # Bouton de conversation avec style conditionnel
                button_key = f"conv_{conv_id}"
                if st.button(
                    f"{icon} {display_title}",
                    key=button_key,
                    use_container_width=True
                ):
                    if conv_id != st.session_state.current_conversation_id:
                        st.session_state.current_conversation_id = conv_id
                        st.session_state.messages = load_conversation_messages(conv_id)
                        st.rerun()
            
            with col2:
                # Bouton supprimer (sauf pour la conversation active s'il n'y en a qu'une)
                if len(conversations) > 1:
                    if st.button("🗑️", key=f"del_{conv_id}", help="Supprimer"):
                        delete_conversation(conv_id)
                        # Si on supprime la conversation active, basculer sur une autre
                        if conv_id == st.session_state.current_conversation_id:
                            remaining = [c for c in conversations if c[0] != conv_id]
                            if remaining:
                                st.session_state.current_conversation_id = remaining[0][0]
                                st.session_state.messages = load_conversation_messages(remaining[0][0])
                        st.rerun()
    else:
        st.info("Aucune conversation pour le moment")
    
    st.markdown("---")
    st.caption("🎓 UQAC - 2026")

# Header principal propre
st.markdown("""
<div class="main-header">
    <h1 class="main-title">ChatBot UQAC</h1>
    <p class="main-subtitle">Assistant intelligent basé sur le Manuel de gestion de l'université</p>
</div>
""", unsafe_allow_html=True)

# Vérification si le bot est chargé
if not st.session_state.get("bot_loaded", False):
    st.error(f"""
    **Impossible de charger le bot**
    
    {st.session_state.get('error_message', 'Erreur inconnue')}
    
    Vérifiez que le scraping et l'indexation ont été effectués.
    """)
    st.stop()

# Charger les messages de la conversation actuelle si vide
if not st.session_state.messages:
    st.session_state.messages = load_conversation_messages(st.session_state.current_conversation_id)

# Affichage de l'historique des messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        
        # Afficher les sources si présentes
        if message["role"] == "assistant" and "sources" in message and message["sources"]:
            with st.expander("📚 Sources"):
                for i, source in enumerate(message["sources"], 1):
                    if source != "inconnu":
                        st.markdown(f"**{i}.** [{source}]({source})")
                    else:
                        st.markdown(f"**{i}.** Source non disponible")

# Zone de saisie
if prompt := st.chat_input("Posez votre question sur le manuel de gestion..."):
    # Ajouter le message utilisateur
    st.session_state.messages.append({
        "role": "user",
        "content": prompt
    })
    
    # Afficher le message utilisateur
    with st.chat_message("user"):
        st.markdown(prompt)
    
    # Générer la réponse
    with st.chat_message("assistant"):
        with st.spinner("Recherche en cours..."):
            try:
                # Appeler le bot avec l'ID de conversation
                result = st.session_state.bot.answer(prompt, st.session_state.current_conversation_id)
                
                # Afficher la réponse
                st.markdown(result["answer"])
                
                # Afficher les sources
                if result["sources"]:
                    with st.expander("📚 Sources"):
                        for i, source in enumerate(result["sources"], 1):
                            if source != "inconnu":
                                st.markdown(f"**{i}.** [{source}]({source})")
                            else:
                                st.markdown(f"**{i}.** Source non disponible")
                
                # Ajouter la réponse à l'historique
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": result["answer"],
                    "sources": result["sources"]
                })
                
            except Exception as e:
                st.error(f"Erreur lors de la génération : {str(e)}")
                st.exception(e)

# Message d'accueil si pas de messages
if not st.session_state.messages:
    st.info("""
    **Bienvenue sur le ChatBot UQAC**
    
    Je suis votre assistant pour le Manuel de gestion de l'UQAC.
    
    Posez votre première question ci-dessous pour commencer.
    """)
