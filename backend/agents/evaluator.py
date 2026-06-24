"""Agente 2 — Avaliador semântico: julga se a tentativa do jogador está correta."""

import json
import re

from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel

from backend.llm_fallback import LLMFallbackChain
from backend.prompts.evaluator_prompt import PROMPT_AVALIADOR

_prompt = ChatPromptTemplate.from_template(PROMPT_AVALIADOR)
_cadeia = LLMFallbackChain(_prompt)


class ResultadoAvaliacao(BaseModel):
    """Resultado estruturado do julgamento do Mestre sobre a tentativa do jogador."""

    correto: bool
    confianca: float
    reacao: str


def _limpar_cercas_markdown(texto: str) -> str:
    """Remove blocos ```json ... ``` que o modelo às vezes adiciona em volta do JSON."""
    texto = texto.strip()
    texto = re.sub(r"^```(json)?\s*", "", texto)
    texto = re.sub(r"\s*```$", "", texto)
    return texto.strip()


def avaliar(pergunta: str, resposta: str, sinonimos: list[str], tentativa: str) -> ResultadoAvaliacao:
    """Avalia semanticamente a tentativa do jogador e retorna o julgamento do Mestre."""
    saida = _cadeia.invoke(
        {
            "pergunta": pergunta,
            "resposta": resposta,
            "sinonimos": ", ".join(sinonimos),
            "tentativa": tentativa,
        }
    )

    texto_limpo = _limpar_cercas_markdown(saida.content)
    try:
        dados = json.loads(texto_limpo)
        return ResultadoAvaliacao(**dados)
    except (json.JSONDecodeError, ValueError):
        return ResultadoAvaliacao(
            correto=False,
            confianca=0.0,
            reacao="Hmm, até eu me confundi com essa resposta! Tenta de novo.",
        )
