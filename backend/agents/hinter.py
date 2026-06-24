"""Agente 3 — Gerador de dicas progressivas."""

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from backend.llm_fallback import LLMFallbackChain
from backend.prompts.hinter_prompt import PROMPT_DICA, PROMPT_REVELACAO

_prompt_dica = ChatPromptTemplate.from_template(PROMPT_DICA)
_cadeia_dica = LLMFallbackChain(_prompt_dica, StrOutputParser())

_prompt_revelacao = ChatPromptTemplate.from_template(PROMPT_REVELACAO)
_cadeia_revelacao = LLMFallbackChain(_prompt_revelacao, StrOutputParser())


def gerar_dica(pergunta: str, resposta: str, nivel: int) -> str:
    """Gera uma dica progressiva (nivel 1=sutil, 3=quase entrega) sem revelar a resposta."""
    return _cadeia_dica.invoke({"pergunta": pergunta, "resposta": resposta, "nivel": nivel})


def revelar_resposta(pergunta: str, resposta: str) -> str:
    """Gera a fala debochada do Mestre ao revelar a resposta quando o jogador desiste."""
    return _cadeia_revelacao.invoke({"pergunta": pergunta, "resposta": resposta})
