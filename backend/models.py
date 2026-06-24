"""Schemas Pydantic de requisição/resposta da API."""

from pydantic import BaseModel


class StartRequest(BaseModel):
    """Corpo opcional para filtrar a charada por tema/dificuldade."""

    tema: str | None = None
    dificuldade: str | None = None


class StartResponse(BaseModel):
    session_id: str
    charada_falada: str
    tema: str
    dificuldade: str


class AnswerRequest(BaseModel):
    session_id: str
    transcricao: str


class AnswerResponse(BaseModel):
    correto: bool
    reacao: str
    dica: str | None = None
    tentativas: int
    encerrado: bool


class HintRequest(BaseModel):
    session_id: str


class HintResponse(BaseModel):
    dica: str
    nivel: int


class GiveUpRequest(BaseModel):
    session_id: str


class GiveUpResponse(BaseModel):
    resposta: str
    reacao: str
