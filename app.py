import streamlit as st

# On réutilise le bot existant
from bot import UQACBot
from db import (
    create_conversation, 
    list_conversations, 
    delete_conversation, 
    load_full_conversation,
    update_conversation_title
)

st.set_page_config(page_title="ChatBot-UQAC", layout="wide")

@st.cache_resource
def load_bot():
    return UQACBot()

bot = load_bot()

# ===== SIDEBAR : Gestion des conversations =====
with st.sidebar:
    st.title("Conversations")
    
    # Bouton pour créer une nouvelle conversation
    if st.button("Nouvelle conversation", use_container_width=True):
        new_session_id = create_conversation()
        st.session_state.current_session_id = new_session_id
        st.session_state.messages = []
        st.rerun()
    
    st.divider()
    
    # Lister toutes les conversations
    conversations = list_conversations()
    
    if not conversations:
        st.info("Aucune conversation. Crée-en une nouvelle !")
        # Créer automatiquement une première conversation
        if "current_session_id" not in st.session_state:
            st.session_state.current_session_id = create_conversation()
            st.rerun()
    else:
        # Initialiser la session courante si nécessaire
        if "current_session_id" not in st.session_state:
            st.session_state.current_session_id = conversations[0][0]
        
        # Afficher chaque conversation
        for session_id, title, created_at, updated_at in conversations:
            col1, col2 = st.columns([4, 1])
            
            with col1:
                # Bouton pour sélectionner cette conversation
                is_current = (session_id == st.session_state.current_session_id)
                button_type = "primary" if is_current else "secondary"
                
                if st.button(
                    f"{'📌 ' if is_current else ''}{title}", 
                    key=f"conv_{session_id}",
                    use_container_width=True,
                    type=button_type
                ):
                    st.session_state.current_session_id = session_id
                    # Charger l'historique de cette conversation
                    history = load_full_conversation(session_id)
                    st.session_state.messages = []
                    for user_q, bot_a in history:
                        st.session_state.messages.append({"role": "user", "content": user_q})
                        st.session_state.messages.append({"role": "assistant", "content": bot_a, "sources": []})
                    st.rerun()
            
            with col2:
                # Bouton pour supprimer cette conversation
                if st.button("🗑️", key=f"del_{session_id}"):
                    delete_conversation(session_id)
                    if session_id == st.session_state.current_session_id:
                        # Si on supprime la conversation courante, en créer une nouvelle
                        st.session_state.current_session_id = create_conversation()
                        st.session_state.messages = []
                    st.rerun()

# ===== PAGE PRINCIPALE =====
st.title("🎓 ChatBot-UQAC - Manuel de gestion")

# Initialiser l'historique UI si nécessaire
if "messages" not in st.session_state:
    st.session_state.messages = []

# Charger l'historique persistant au démarrage si la liste est vide
if not st.session_state.messages and "current_session_id" in st.session_state:
    history = load_full_conversation(st.session_state.current_session_id)
    for user_q, bot_a in history:
        st.session_state.messages.append({"role": "user", "content": user_q})
        st.session_state.messages.append({"role": "assistant", "content": bot_a, "sources": []})

# Afficher l'historique
for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.write(m["content"])
        if m["role"] == "assistant" and m.get("sources"):
            st.caption("Sources")
            for s in m["sources"]:
                # affiche un lien cliquable si c'est une URL
                if isinstance(s, str) and s.startswith("http"):
                    st.markdown(f"- [{s}]({s})")
                else:
                    st.markdown(f"- {s}")

# Input utilisateur
question = st.chat_input("Pose une question sur le Manuel de gestion UQAC…")

if question:
    # Afficher message user
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.write(question)

    # Réponse bot
    with st.chat_message("assistant"):
        with st.spinner("Recherche + génération en cours…"):
            result = bot.answer(question, st.session_state.current_session_id)

        answer_text = result.get("answer", "").strip()
        sources = result.get("sources", []) or []

        st.write(answer_text)

        st.caption("Sources")
        for s in sources:
            if isinstance(s, str) and s.startswith("http"):
                st.markdown(f"- [{s}]({s})")
            else:
                st.markdown(f"- {s}")

    # Sauver dans l'historique UI
    st.session_state.messages.append(
        {"role": "assistant", "content": answer_text, "sources": sources}
    )
