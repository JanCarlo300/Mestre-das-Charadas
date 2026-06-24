"""Recupera charadas do ChromaDB para o Agente Criador."""

import random

from langchain_chroma import Chroma

from backend.config import settings
from backend.llm import get_embeddings


def _montar_vectorstore() -> Chroma:
    return Chroma(
        collection_name="charadas",
        embedding_function=get_embeddings(),
        persist_directory=settings.chroma_dir,
    )


def buscar_charada(tema: str | None = None, dificuldade: str | None = None) -> dict:
    """Busca uma charada do catálogo, filtrando por tema e/ou dificuldade.

    Faz seleção pseudo-aleatória entre as candidatas para não repetir sempre
    a mesma charada. Retorna um dict com pergunta, resposta, sinônimos, tema
    e dificuldade.
    """
    vectorstore = _montar_vectorstore()
    colecao = vectorstore._collection

    filtro = {}
    if tema and dificuldade:
        filtro = {"$and": [{"tema": tema}, {"dificuldade": dificuldade}]}
    elif tema:
        filtro = {"tema": tema}
    elif dificuldade:
        filtro = {"dificuldade": dificuldade}

    resultado = colecao.get(where=filtro or None)
    documentos = resultado["documents"]
    metadados = resultado["metadatas"]

    if not documentos:
        # Sem resultados para o filtro pedido: cai para o catálogo completo.
        resultado = colecao.get()
        documentos = resultado["documents"]
        metadados = resultado["metadatas"]

    indice_escolhido = random.randrange(len(documentos))
    meta = metadados[indice_escolhido]

    return {
        "id": meta["id"],
        "pergunta": documentos[indice_escolhido],
        "resposta": meta["resposta"],
        "sinonimos_aceitos": meta["sinonimos_aceitos"].split(","),
        "tema": meta["tema"],
        "dificuldade": meta["dificuldade"],
    }
