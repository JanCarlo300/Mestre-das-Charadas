"""Estado de sessão de jogo, mantido em memória (sem banco de dados)."""

import uuid

LIMIAR_ERROS_PARA_DICA = 2

sessions: dict[str, dict] = {}


def criar_sessao(charada: dict) -> str:
    """Cria uma nova sessão de jogo a partir de uma charada do RAG. Retorna o session_id."""
    session_id = str(uuid.uuid4())
    sessions[session_id] = {
        "pergunta": charada["pergunta"],
        "resposta": charada["resposta"],
        "sinonimos": charada["sinonimos_aceitos"],
        "tema": charada["tema"],
        "dificuldade": charada["dificuldade"],
        "tentativas": 0,
        "nivel_dica_maximo_dado": 0,
    }
    return session_id


def obter_sessao(session_id: str) -> dict:
    """Retorna os dados da sessão ou levanta KeyError se ela não existir."""
    sessao = sessions.get(session_id)
    if sessao is None:
        raise KeyError(f"Sessão '{session_id}' não encontrada.")
    return sessao


def registrar_tentativa(session_id: str) -> int:
    """Incrementa o contador de tentativas da sessão e retorna o novo total."""
    sessao = obter_sessao(session_id)
    sessao["tentativas"] += 1
    return sessao["tentativas"]


def deve_oferecer_dica(tentativas: int) -> bool:
    """A partir do segundo erro, o Mestre passa a oferecer dicas."""
    return tentativas >= LIMIAR_ERROS_PARA_DICA


def calcular_nivel_dica(tentativas: int) -> int:
    """Nível de dica cresce com as tentativas, limitado a 3 (quase entrega)."""
    return min(tentativas - 1, 3)


def encerrar_sessao(session_id: str) -> None:
    """Remove a sessão da memória (chamado ao acertar ou desistir)."""
    sessions.pop(session_id, None)
