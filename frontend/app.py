import requests
import streamlit as st
import uuid

STREAM_API_URL = "http://127.0.0.1:8000/chat/stream"
SOURCES_API_URL = "http://127.0.0.1:8000/chat/sources"


st.set_page_config(
    page_title="Pizza Guru",
    page_icon="🍕"
)


st.title("🍕 Pizza Guru")
st.write("Ask questions based on your restaurant review dataset.")


if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())


if "messages" not in st.session_state:
    st.session_state.messages = []


for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.write(message["content"])


question = st.chat_input("Ask about the restaurant reviews...")


if question:
    st.session_state.messages.append({
        "role": "user",
        "content": question
    })

    with st.chat_message("user"):
        st.write(question)

    with st.chat_message("assistant"):

        answer = ""

        with st.spinner("Fetching reviews..."):

            try:
                response = requests.post(
                    STREAM_API_URL,
                    json={
                        "question": question,
                        "session_id": st.session_state.session_id
                    },
                    stream=True,
                    timeout=120
                )

                response.raise_for_status()

                answer_placeholder = st.empty()

                for chunk in response.iter_content(
                    chunk_size=1,
                    decode_unicode=True
                ):
                    if chunk:
                        answer += chunk
                        answer_placeholder.markdown(answer)

            except requests.exceptions.RequestException as e:
                answer = "Sorry, I could not connect to the API."
                st.error(answer)
                st.code(str(e))

        try:
            source_response = requests.post(
                SOURCES_API_URL,
                json={
                    "question": question,
                    "session_id": st.session_state.session_id
                },
                timeout=60
            )

            source_response.raise_for_status()
            sources = source_response.json()["sources"]

            with st.expander("View review sources"):
                for source in sources:
                    st.markdown(
                        f"""
### 👤 {source["customer_name"]}

⭐ Rating: {source["rating"]}  
📅 Date: {source["review_date"]}

**{source["title"]}**

> {source["review_text"]}
"""
                    )

                    st.divider()

        except requests.exceptions.RequestException as e:
            st.warning("Answer generated, but sources could not be loaded.")
            st.code(str(e))

    st.session_state.messages.append({
        "role": "assistant",
        "content": answer
    })