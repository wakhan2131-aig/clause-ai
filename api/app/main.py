<<<<<<< HEAD
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request

from app.schemas.agent import AgentReply, AskRequest
from app.services.agent import ClauseAgent


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.agent = await ClauseAgent.create()
    yield
    await app.state.agent.close()


app = FastAPI(title="Clause AI APIs", lifespan=lifespan)


@app.get("/")
async def health():
    return {"status": "ok"}


@app.post("/ask", response_model=AgentReply)
async def ask_query(body: AskRequest, req: Request) -> AgentReply:
    return await req.app.state.agent.ask(body.question, body.thread_id)


# cd api
# uv run fastapi dev app/main.py
=======
from fastapi import FastAPI, Request
from pydantic import BaseModel, StringConstraints
from typing import Annotated, AsyncIterator
from contextlib import asynccontextmanager
from app.services.chat import RAGService, Answer, Source

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.rag = RAGService()
    yield
    app.state.rag.close()

app = FastAPI(title = "Clause APIs", lifespan=lifespan)


class AskQuestion(BaseModel):
    question: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)
    ]

@app.get(path="/")
def health() -> dict[str, str]:
    return {"status": "ok"}

@app.post(path="/ask", response_model=Answer)
def ask_query(body: AskQuestion, req: Request) -> None:
    return req.app.state.rag.ask(body.question)
>>>>>>> d85e069b7760fac2c1aa75b48a0385d6e724d250
