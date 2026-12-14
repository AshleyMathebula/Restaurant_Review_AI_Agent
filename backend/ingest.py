import pandas as pd
import ollama

from db import database
from config import OLLAMA_EMBED_MODEL


CSV_PATH = "../data/realistic_restaurant_reviews.csv"


def generate_embedding(text: str):
    response = ollama.embeddings(
        model=OLLAMA_EMBED_MODEL,
        prompt=text
    )

    return response["embedding"]


def get_or_create_customer(conn, customer_name):
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO customers (customer_name)
            VALUES (%s)
            ON CONFLICT (customer_name)
            DO UPDATE SET customer_name = EXCLUDED.customer_name
            RETURNING customer_id;
            """,
            (customer_name,)
        )

        return cur.fetchone()[0]


def insert_review(
    conn,
    customer_id,
    title,
    review_text,
    rating,
    review_date,
    embedding
):
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO reviews (
                customer_id,
                title,
                review_text,
                rating,
                review_date,
                embedding
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                customer_id,
                title,
                review_text,
                rating,
                review_date,
                embedding
            )
        )


def ingest_reviews():
    df = pd.read_csv(CSV_PATH)

    conn = database()

    total_rows = len(df)

    try:
        for index, row in df.iterrows():

            print(f"\nProcessing row {index + 1}/{total_rows}...")

            customer_name = str(row["CustomerName"]).strip()

            title = str(row["Title"]).strip()

            review_text = str(row["Review"]).strip()

            rating = int(row["Rating"])

            review_date = row["Date"]

            print(f"Customer: {customer_name}")

            print("Generating embedding...")

            embedding_text = f"{title}\n{review_text}"

            embedding = generate_embedding(embedding_text)

            print("Embedding generated.")

            customer_id = get_or_create_customer(
                conn,
                customer_name
            )

            insert_review(
                conn=conn,
                customer_id=customer_id,
                title=title,
                review_text=review_text,
                rating=rating,
                review_date=review_date,
                embedding=embedding
            )

            print(f"Inserted review for {customer_name}")

        conn.commit()

        print("\nReviews successfully ingested.")

    finally:
        conn.close()


if __name__ == "__main__":
    ingest_reviews()