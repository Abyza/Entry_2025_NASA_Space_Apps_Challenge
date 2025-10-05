import streamlit as st
from chatbot_core import ask_chat_bot, chat_bot_messages, get_link_by_title  # your existing backend
import html

# --- Page setup ---
st.set_page_config(page_title="NASA Bioscience Chatbot", page_icon="🧬", layout="centered")
st.title("🧬 NASA Bioscience Chatbot")

# --- Sidebar ---
st.sidebar.title("Settings")
debug = st.sidebar.checkbox("Enable Debug Mode", value=False)

# --- Session state for chat history ---
if "messages" not in st.session_state:
    st.session_state.messages = []

# --- Display previous chat messages ---
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"], unsafe_allow_html=True)

# --- Chat input ---
user_input = st.chat_input("Ask a question about NASA bioscience...")

if user_input:
    # Display user message
    st.chat_message("user").markdown(user_input)
    st.session_state.messages.append({"role": "user", "content": user_input})

    with st.spinner("Thinking..."):
        # Placeholder response - replace with real response logic
        a, b, c ,data_source= ask_chat_bot(user_input)
        print("==ask_chat_bot==")
        pretty_printed_messages = chat_bot_messages(c)
        print("==chat_bot_messages==")

        # Choose what to show based on debug mode
        if debug:
            combined_message = "\n".join(pretty_printed_messages[1:])
        else:
            combined_message = pretty_printed_messages[-1]
            combined_message = "\n".join(combined_message.splitlines()[2:]).lstrip()

        # Prepare response
        response_with_line_breaks = html.escape(combined_message).replace("\n", "<br>")
        token_info = f"<br><br><sub>🔢 Tokens used: {a} | 💰 Cost: ${b:.5f}</sub>"

      
        # ✅ Add your data_source display here (with clickable links)
        if data_source:
            # Remove duplicates while preserving order
            seen = set()
            unique_sources = []
            for topic in data_source:
                if topic not in seen:
                    seen.add(topic)
                    unique_sources.append(topic)

            link_items = []
            for topic in unique_sources:
                link = get_link_by_title(topic)
                if link:
                    link_items.append(f'<a href="{link}" target="_blank">{html.escape(topic)}</a>')
                else:
                    link_items.append(html.escape(topic) + " (no link)")

            links_html = ", ".join(link_items)
            response = f"{response_with_line_breaks}{token_info}<br><sub>📚 Retrieved Topics: {links_html}</sub>"
        else:
            response = f"{response_with_line_breaks}{token_info}"


    # Display assistant reply
    st.chat_message("assistant").markdown(response, unsafe_allow_html=True)
    st.session_state.messages.append({"role": "assistant", "content": response})
