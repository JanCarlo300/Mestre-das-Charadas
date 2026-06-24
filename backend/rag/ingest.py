"""Popula o ChromaDB com o catálogo de charadas de backend/data/charadas.json.

Execute com: python -m backend.rag.ingest
A operação é idempotente: charadas já indexadas (mesmo id) não são duplicadas.
"""

import json
from pathlib import Path

from langchain_chroma import Chroma
from langchain_core.documents import Document

from backend.config import settings
from backend.llm import get_embeddings

_CAMINHO_CATALOGO = Path(__file__).resolve().parent.parent / "data" / "charadas.json"


def _carregar_catalogo() -> list[dict]:
    with open(_CAMINHO_CATALOGO, encoding="utf-8") as arquivo:
        return json.load(arquivo)


def _montar_vectorstore() -> Chroma:
    return Chroma(
        collection_name="charadas",
        embedding_function=get_embeddings(),
        persist_directory=settings.chroma_dir,
    )


def ingerir_charadas() -> int:
    """Indexa as charadas do catálogo no ChromaDB. Retorna quantas foram inseridas."""
    catalogo = _carregar_catalogo()
    vectorstore = _montar_vectorstore()

    # Evita duplicar: consulta os ids já existentes na coleção.
    colecao = vectorstore._collection
    ids_existentes = set(colecao.get()["ids"])

    documentos: list[Document] = []
    ids_novos: list[str] = []
    for charada in catalogo:
        if charada["id"] in ids_existentes:
            continue
        documentos.append(
            Document(
                page_content=charada["pergunta"],
                metadata={
                    "id": charada["id"],
                    "resposta": charada["resposta"],
                    "tema": charada["tema"],
                    "dificuldade": charada["dificuldade"],
                    "sinonimos_aceitos": ",".join(charada["sinonimos_aceitos"]),
                },
            )
        )
        ids_novos.append(charada["id"])

    if documentos:
        vectorstore.add_documents(documents=documentos, ids=ids_novos)

    return len(documentos)


if __name__ == "__main__":
    total_inseridas = ingerir_charadas()
    print(f"Charadas novas inseridas: {total_inseridas}")
