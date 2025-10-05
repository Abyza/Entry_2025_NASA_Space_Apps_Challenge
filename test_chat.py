from chatbot_core import ask_chat_bot, chat_bot_messages, load_agent
load_agent()
# --- Ask the chatbot ---
a, b, output = ask_chat_bot("what is bio science")

print("\n--- Tokens and Cost ---")
print("Prompt Tokens:", a)
print("Total Cost (USD):", b)

print("\n--- Chatbot Messages ---")
messages = chat_bot_messages(output)



