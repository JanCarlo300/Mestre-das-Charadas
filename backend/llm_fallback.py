"""Lógica de fallback multi-provedor: tenta provedores em ordem ao esgotar cota."""

import logging
from typing import Any

logger = logging.getLogger(__name__)


def _is_quota_error(exc: Exception) -> bool:
    """Detecta erros de cota/rate-limit de qualquer provedor."""
    type_name = type(exc).__name__.lower()
    msg = str(exc).lower()
    return (
        "429" in msg
        or "resourceexhausted" in type_name
        or "ratelimit" in type_name
        or "quota" in msg
        or "exhausted" in msg
        or "rate limit" in msg
        or "too many requests" in msg
    )


class LLMFallbackChain:
    """Chain com fallback automático entre provedores ao receber erro de cota."""

    def __init__(self, prompt: Any, output_parser: Any = None) -> None:
        self._prompt = prompt
        self._parser = output_parser

    def invoke(self, input_dict: dict) -> Any:
        from backend.llm import build_providers

        providers = build_providers()
        last_exc: Exception | None = None

        for i, (name, llm) in enumerate(providers):
            try:
                chain = self._prompt | llm
                if self._parser is not None:
                    chain = chain | self._parser
                result = chain.invoke(input_dict)
                if i > 0:
                    logger.info("[LLM] Provedor ativo: %s", name)
                return result
            except Exception as exc:
                last_exc = exc
                if _is_quota_error(exc) and i < len(providers) - 1:
                    next_name = providers[i + 1][0]
                    logger.warning(
                        "[LLM] %s: cota esgotada — fazendo fallback para %s...",
                        name,
                        next_name,
                    )
                    continue
                raise

        raise RuntimeError(
            f"Todos os provedores de LLM falharam. Último erro: {last_exc}"
        )
