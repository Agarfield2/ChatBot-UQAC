import streamlit as st

# On réutilise le bot existant
from bot import UQACBot

st.set_page_config(page_title="ChatBot-UQAC", layout="wide")
st.title("ChatBot-UQAC (RAG) — Manuel de gestion")

@st.cache_resource
def load_bot():
    return UQACBot()

bot = load_bot()

# Historique UI (Streamlit)
if "messages" not in st.session_state:
    st.session_state.messages = []  # [{"role":"user"/"assistant", "content": "...", "sources":[...]}]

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
            result = bot.answer(question)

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

# Bouton reset
st.divider()
if st.button("Réinitialiser la conversation"):
    st.session_state.messages = []
    st.rerun()
