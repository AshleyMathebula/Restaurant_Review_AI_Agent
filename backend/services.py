import ollama

from db import database
from config import OLLAMA_EMBED_MODEL, OLLAMA_CHAT_MODEL


def generate_embedding(text: str):
    response = ollama.embeddings(
        model=OLLAMA_EMBED_MODEL,
        prompt=text
    )
    return response["embedding"]


def detect_filter(question: str):
    q = question.lower()

    if any(word in q for word in ["best", "good", "great", "excellent", "recommend"]):
        return "best"

    if any(word in q for word in ["bad", "worst", "complaint", "complaints", "poor", "terrible"]):
        return "complaints"

    return "general"


def search_reviews(question: str, k: int = 5):
    question_embedding = generate_embedding(question)
    intent = detect_filter(question)

    conn = database()

    try:
        with conn.cursor() as cur:
            if intent == "best":
                cur.execute(
                    """
                    SELECT
                        r.review_id,
                        c.customer_name,
                        r.title,
                        r.review_text,
                        r.rating,
                        r.review_date,
                        r.embedding <=> %s::vector AS distance
                    FROM reviews r
                    JOIN customers c ON r.customer_id = c.customer_id
                    WHERE r.rating = 5
                    ORDER BY r.embedding <=> %s::vector
                    LIMIT %s;
                    """,
                    (question_embedding, question_embedding, k)
                )

            elif intent == "complaints":
                cur.execute(
                    """
                    SELECT
                        r.review_id,
                        c.customer_name,
                        r.title,
                        r.review_text,
                        r.rating,
                        r.review_date,
                        r.embedding <=> %s::vector AS distance
                    FROM reviews r
                    JOIN customers c ON r.customer_id = c.customer_id
                    WHERE r.rating <= 2
                    ORDER BY r.embedding <=> %s::vector
                    LIMIT %s;
                    """,
                    (question_embedding, question_embedding, k)
                )

            else:
                cur.execute(
                    """
                    SELECT
                        r.review_id,
                        c.customer_name,
                        r.title,
                        r.review_text,
                        r.rating,
                        r.review_date,
                        r.embedding <=> %s::vector AS distance
                    FROM reviews r
                    JOIN customers c ON r.customer_id = c.customer_id
                    ORDER BY r.embedding <=> %s::vector
                    LIMIT %s;
                    """,
                    (question_embedding, question_embedding, k)
                )

            rows = cur.fetchall()

        return [
            {
                "review_id": row[0],
                "customer_name": row[1],
                "title": row[2],
                "review_text": row[3],
                "rating": row[4],
                "review_date": str(row[5]),
                "distance": float(row[6]),
            }
            for row in rows
        ]

    finally:
        conn.close()


def build_reviews_context(reviews):
    return "\n\n".join(
        f"Review ID: {review['review_id']}\n"
        f"Customer: {review['customer_name']}\n"
        f"Rating: {review['rating']}\n"
        f"Date: {review['review_date']}\n"
        f"Title: {review['title']}\n"
        f"Review: {review['review_text']}"
        for review in reviews
    )


def save_chat_message(session_id: str, role: str, message: str):
    conn = database()

    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO chat_messages (session_id, role, message)
                VALUES (%s, %s, %s);
                """,
                (session_id, role, message)
            )

        conn.commit()

    finally:
        conn.close()


def get_recent_chat_history(session_id: str, limit: int = 6):
    conn = database()

    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT role, message
                FROM chat_messages
                WHERE session_id = %s
                ORDER BY created_at DESC
                LIMIT %s;
                """,
                (session_id, limit)
            )

            rows = cur.fetchall()

        rows.reverse()

        return [
            {"role": row[0], "message": row[1]}
            for row in rows
        ]

    finally:
        conn.close()


def build_history_context(history):
    if not history:
        return "No previous conversation."

    return "\n".join(
        f"{item['role'].capitalize()}: {item['message']}"
        for item in history
    )


def build_prompt(question: str, reviews_context: str, history_context: str):
    return f"""
You are an assistant answering questions about pizza restaurant reviews.

Use the conversation history only for context.
Use only the reviews below as evidence for restaurant answers.

Answer in 5 bullet points maximum.
Use clean markdown bullet points.
Each bullet must be on its own line.
Be concise.
Do not over-explain.
Do not mention Review IDs in the answer.
When citing evidence, use the customer name instead.

Conversation history:
{history_context}

Reviews:
{reviews_context}

Current question:
{question}

Answer:
"""


def answer_question(question: str, session_id: str):
    save_chat_message(session_id, "user", question)

    history = get_recent_chat_history(session_id)
    reviews = search_reviews(question)

    reviews_context = build_reviews_context(reviews)
    history_context = build_history_context(history)

    prompt = build_prompt(
        question=question,
        reviews_context=reviews_context,
        history_context=history_context
    )

    response = ollama.chat(
        model=OLLAMA_CHAT_MODEL,
        messages=[
            {"role": "user", "content": prompt}
        ]
    )

    answer = response["message"]["content"]

    save_chat_message(session_id, "assistant", answer)

    return {
        "answer": answer,
        "sources": reviews
    }


def stream_answer_question(question: str, session_id: str):
    save_chat_message(session_id, "user", question)

    history = get_recent_chat_history(session_id)
    reviews = search_reviews(question)

    reviews_context = build_reviews_context(reviews)
    history_context = build_history_context(history)

    prompt = build_prompt(
        question=question,
        reviews_context=reviews_context,
        history_context=history_context
    )

    full_answer = ""

    stream = ollama.chat(
        model=OLLAMA_CHAT_MODEL,
        messages=[
            {"role": "user", "content": prompt}
        ],
        stream=True
    )

    for chunk in stream:
        token = chunk["message"]["content"]
        full_answer += token
        yield token

    save_chat_message(session_id, "assistant", full_answer)