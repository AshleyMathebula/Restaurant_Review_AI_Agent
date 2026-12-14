from fastapi import FastAPI
from fastapi.responses import StreamingResponse

from models import ChatRequest, ChatResponse
from services import answer_question, stream_answer_question, search_reviews


app = FastAPI(title="Pizza Reviews RAG API")


@app.get("/")
def health_check():
    return {"status": "API is running"}


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    return answer_question(
        question=request.question,
        session_id=request.session_id
    )


@app.post("/chat/stream")
def chat_stream(request: ChatRequest):
    return StreamingResponse(
        stream_answer_question(
            question=request.question,
            session_id=request.session_id
        ),
        media_type="text/plain"
    )


@app.post("/chat/sources")
def chat_sources(request: ChatRequest):
    sources = search_reviews(request.question)
    return {"sources": sources}