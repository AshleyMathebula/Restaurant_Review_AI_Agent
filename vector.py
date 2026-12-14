from langchain_ollama import OllamaEmbeddings
from langchain_chroma import Chroma
from langchain_core.documents import Document
import os
import pandas as pd

try:
    df = pd.read_csv("realistic_restaurant_reviews.csv")
except FileNotFoundError:
    raise FileNotFoundError("CSV file not found. Check the path.")

required_cols = {"Title", "Review", "Rating", "Date"}
missing = required_cols - set(df.columns)
if missing:
    raise ValueError(f"CSV missing columns: {missing}")

embeddings = OllamaEmbeddings(model="mxbai-embed-large")
db_location = "./chroma_db"

vector_store = Chroma(
    collection_name="restaurant_reviews",
    persist_directory=db_location,
    embedding_function=embeddings
)

if vector_store._collection.count() == 0:
    documents = []
    ids = []

    for i, row in df.iterrows():
        document = Document(
            page_content=row["Title"] + " " + row["Review"],
            metadata={"rating": row["Rating"], "date": row["Date"]},
            id=str(i)
        )
        ids.append(str(i))
        documents.append(document)

    vector_store.add_documents(documents, ids=ids)

retriever = vector_store.as_retriever(
    search_kwargs={"k": 5}
)