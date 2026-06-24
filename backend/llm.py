"""Fábrica de LLMs com suporte a múltiplos provedores e fallback automático."""

import logging
from typing import Any

from langchain_google_genai import GoogleGenerativeAIEmbeddings

from backend.config import settings

logger = logging.getLogger(__name__)


def build_providers() -> list[tuple[str, Any]]:
    """Retorna lista ordenada de (nome, LLM) para os provedores com key configurada."""
    providers: list[tuple[str, Any]] = []

    if settings.gemini_api_key:
        from langchain_google_genai import ChatGoogleGenerativeAI
        providers.append((
            "Gemini",
            ChatGoogleGenerativeAI(
                model=settings.gemini_model,
                google_api_key=settings.gemini_api_key,
                temperature=1.0,
            ),
        ))

    if settings.groq_api_key:
        from langchain_groq import ChatGroq
        providers.append((
            "Groq",
            ChatGroq(
                model=settings.groq_model,
                groq_api_key=settings.groq_api_key,
                temperature=1.0,
            ),
        ))

    if settings.openai_api_key:
        from langchain_openai import ChatOpenAI
        providers.append((
            "OpenAI",
            ChatOpenAI(
                model=settings.openai_model,
                api_key=settings.openai_api_key,
                temperature=1.0,
            ),
        ))

    if settings.xai_api_key:
        from langchain_openai import ChatOpenAI
        providers.append((
            "xAI Grok",
            ChatOpenAI(
                model=settings.xai_model,
                api_key=settings.xai_api_key,
                base_url="https://api.x.ai/v1",
                temperature=1.0,
            ),
        ))

    return providers


def get_llm() -> Any:
    """Retorna o LLM do primeiro provedor disponível (sem fallback)."""
    providers = build_providers()
    if not providers:
        raise RuntimeError("Nenhum provedor de LLM disponível.")
    name, llm = providers[0]
    logger.info("[LLM] Usando: %s", name)
    return llm


def get_embeddings() -> GoogleGenerativeAIEmbeddings:
    """Retorna o modelo de embeddings (sempre Gemini)."""
    return GoogleGenerativeAIEmbeddings(
        model="models/gemini-embedding-001",
        google_api_key=settings.gemini_api_key,
    )
