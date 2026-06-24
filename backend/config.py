"""Carrega variáveis de ambiente e expõe as configurações da aplicação."""

import os
from pathlib import Path

from dotenv import load_dotenv

# Carrega o .env a partir da raiz do projeto, independente de onde o
# script for executado.
_RAIZ_PROJETO = Path(__file__).resolve().parent.parent
load_dotenv(_RAIZ_PROJETO / ".env")


class Settings:
    """Agrupa todas as configurações lidas do .env."""

    def __init__(self) -> None:
        # --- Chaves de API dos provedores (preencha ao menos uma) ---
        self.gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
        self.groq_api_key: str = os.getenv("GROQ_API_KEY", "")
        self.openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
        self.xai_api_key: str = os.getenv("XAI_API_KEY", "")

        # --- Modelos padrão de cada provedor ---
        self.gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
        self.groq_model: str = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
        self.openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        self.xai_model: str = os.getenv("XAI_MODEL", "grok-3-mini")

        # --- Diretório do ChromaDB ---
        self.chroma_dir: str = os.getenv("CHROMA_DIR", "./chroma_db")

        # Valida que ao menos uma chave está configurada.
        if not any([self.gemini_api_key, self.groq_api_key,
                     self.openai_api_key, self.xai_api_key]):
            raise ValueError(
                "Nenhuma API key de LLM encontrada. Configure ao menos uma "
                "(GEMINI_API_KEY, GROQ_API_KEY, OPENAI_API_KEY ou XAI_API_KEY) "
                "no arquivo .env antes de iniciar a aplicação."
            )


settings = Settings()
