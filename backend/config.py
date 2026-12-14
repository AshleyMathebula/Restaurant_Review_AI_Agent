from dotenv import load_dotenv
import os

load_dotenv()

DATABASE= os.getenv("DATABASE_URL")

OLLAMA_CHAT_MODEL = "llama3.2"
OLLAMA_EMBED_MODEL = "nomic-embed-text"