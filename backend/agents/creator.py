"""Agente 1 — Criador/Apresentador: dá personalidade à charada vinda do RAG."""

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from backend.llm_fallback import LLMFallbackChain
from backend.prompts.creator_prompt import PROMPT_CRIADOR

_prompt = ChatPromptTemplate.from_template(PROMPT_CRIADOR)
_cadeia = LLMFallbackChain(_prompt, StrOutputParser())


def criar_apresentacao(charada: dict) -> str:
    """Recebe uma charada do retriever e devolve o texto que o Mestre vai falar."""
    return _cadeia.invoke(
        {"pergunta": charada["pergunta"], "resposta": charada["resposta"]}
    )
