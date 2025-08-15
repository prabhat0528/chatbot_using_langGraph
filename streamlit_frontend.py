import streamlit as st
from backend_langgraph import chatbot
from langchain_core.messages import HumanMessage
import uuid


# ***************************Utility Functions***********************************

def generate_thread_id():
    return str(uuid.uuid4())

def reset_chat():
    """Start a new chat thread with placeholder title."""
    thread_id = generate_thread_id()
    st.session_state['thread_id'] = thread_id
    st.session_state['message_history'] = []
    add_thread(thread_id, title="(empty)")

def add_thread(thread_id, title):
    """Add a new thread if it doesn't exist."""
    if not any(t["id"] == thread_id for t in st.session_state['previous_chat_ids']):
        st.session_state['previous_chat_ids'].append({"id": thread_id, "title": title})

def get_previous_conversation(thread_id):
    """Get stored messages for a given thread."""
    state = chatbot.get_state(config={'configurable': {'thread_id': thread_id}})
    return state.values.get('messages', [])


# **************************Session State Initialization**************************
if 'message_history' not in st.session_state:
    st.session_state['message_history'] = []

if 'thread_id' not in st.session_state:
    st.session_state['thread_id'] = generate_thread_id()

if 'previous_chat_ids' not in st.session_state:
    st.session_state['previous_chat_ids'] = []

# Ensure current thread exists
add_thread(st.session_state['thread_id'], "(empty)")


# ******************************Sidebar*******************************************
st.sidebar.title("ChatBot")
if st.sidebar.button("New Chat", key="new_chat"):
    reset_chat()

st.sidebar.header("My Chats")
for chat in st.session_state['previous_chat_ids']:
    if st.sidebar.button(chat["title"], key=chat["id"]):  # ✅ Unique key fix
        st.session_state['thread_id'] = chat["id"]
        messages = get_previous_conversation(chat["id"])

        temp_messages = []
        for msg in messages:
            role = "user" if isinstance(msg, HumanMessage) else "assistant"
            temp_messages.append({"role": role, "content": msg.content})

        st.session_state['message_history'] = temp_messages


# ******************************Main Chat Window**********************************
for message in st.session_state['message_history']:
    with st.chat_message(message['role']):
        st.text(message['content'])


# ******************************User Input****************************************
user_input = st.chat_input('Type here')

if user_input:
    CONFIG = {'configurable': {'thread_id': st.session_state['thread_id']}}

    # If first message for this thread, update its title
    for chat in st.session_state['previous_chat_ids']:
        if chat["id"] == st.session_state['thread_id'] and chat["title"] == "(empty)":
            chat["title"] = user_input[:25] + ("..." if len(user_input) > 25 else "")
            break

    # Append user's message
    st.session_state['message_history'].append({'role': 'user', 'content': user_input})
    with st.chat_message('user'):
        st.text(user_input)

    # Generate assistant response
    with st.chat_message('assistant'):
        ai_message = st.write_stream(
            message_chunk.content for message_chunk, metadata in chatbot.stream(
                {'messages': [HumanMessage(content=user_input)]},
                config=CONFIG,
                stream_mode='messages'
            )
        )

    st.session_state['message_history'].append({'role': 'assistant', 'content': ai_message})
