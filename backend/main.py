"""Aplicação FastAPI: serve o frontend estático e expõe os endpoints de IA."""

import logging
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.agents.creator import criar_apresentacao
from backend.agents.evaluator import avaliar
from backend.agents.hinter import gerar_dica, revelar_resposta
from backend.game import (
    calcular_nivel_dica,
    criar_sessao,
    deve_oferecer_dica,
    encerrar_sessao,
    obter_sessao,
    registrar_tentativa,
)
from backend.models import (
    AnswerRequest,
    AnswerResponse,
    GiveUpRequest,
    GiveUpResponse,
    HintRequest,
    HintResponse,
    StartRequest,
    StartResponse,
)
from backend.rag.retriever import buscar_charada

logger = logging.getLogger("mestre_das_charadas")
logging.basicConfig(level=logging.INFO)

app = FastAPI(title="Mestre das Charadas")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8000", "http://127.0.0.1:8000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mensagens amigáveis exibidas ao público durante a apresentação: o detalhe
# técnico (quota, rede, etc.) vai só para o log do servidor, nunca para a tela.
_ERRO_BUSCAR_CHARADA = "O Mestre não encontrou nenhuma charada nos seus pergaminhos antigos. Tente de novo!"
_ERRO_APRESENTAR = "O Mestre ficou sem voz por um instante. Respire e tente de novo!"
_ERRO_JULGAR = "O Mestre se distraiu julgando sua resposta. Tente novamente!"
_ERRO_DICA = "O Mestre não conseguiu pensar numa dica agora. Tente de novo em breve!"


@app.post("/api/start", response_model=StartResponse)
def iniciar(req: StartRequest = StartRequest()) -> StartResponse:
    """Busca uma charada no RAG, faz o Mestre apresentá-la e abre uma nova sessão."""
    try:
        charada = buscar_charada(tema=req.tema, dificuldade=req.dificuldade)
    except Exception:
        logger.exception("Falha ao buscar charada no RAG")
        raise HTTPException(status_code=502, detail=_ERRO_BUSCAR_CHARADA) from None

    try:
        apresentacao = criar_apresentacao(charada)
    except Exception:
        logger.exception("Falha ao chamar o LLM (criador)")
        raise HTTPException(status_code=502, detail=_ERRO_APRESENTAR) from None

    session_id = criar_sessao(charada)
    return StartResponse(
        session_id=session_id,
        charada_falada=apresentacao,
        tema=charada["tema"],
        dificuldade=charada["dificuldade"],
    )


@app.post("/api/answer", response_model=AnswerResponse)
def responder(req: AnswerRequest) -> AnswerResponse:
    """Avalia a tentativa do jogador e retorna a reação do Mestre (e dica, se cabível)."""
    try:
        sessao = obter_sessao(req.session_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    try:
        resultado = avaliar(
            sessao["pergunta"], sessao["resposta"], sessao["sinonimos"], req.transcricao
        )
    except Exception:
        logger.exception("Falha ao chamar o LLM (avaliador)")
        raise HTTPException(status_code=502, detail=_ERRO_JULGAR) from None

    tentativas = registrar_tentativa(req.session_id)

    if resultado.correto:
        encerrar_sessao(req.session_id)
        return AnswerResponse(
            correto=True,
            reacao=resultado.reacao,
            dica=None,
            tentativas=tentativas,
            encerrado=True,
        )

    dica = None
    if deve_oferecer_dica(tentativas):
        nivel = calcular_nivel_dica(tentativas)
        try:
            dica = gerar_dica(sessao["pergunta"], sessao["resposta"], nivel)
        except Exception:
            # Dica é um bônus: se falhar, o jogo continua sem ela.
            logger.warning("Falha ao gerar dica automática; seguindo sem dica.")
            dica = None

    return AnswerResponse(
        correto=False,
        reacao=resultado.reacao,
        dica=dica,
        tentativas=tentativas,
        encerrado=False,
    )


@app.post("/api/hint", response_model=HintResponse)
def pedir_dica(req: HintRequest) -> HintResponse:
    """Gera a próxima dica progressiva (nível máximo 3) para a sessão atual."""
    try:
        sessao = obter_sessao(req.session_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    nivel = min(sessao["nivel_dica_maximo_dado"] + 1, 3)

    try:
        dica = gerar_dica(sessao["pergunta"], sessao["resposta"], nivel)
    except Exception:
        logger.exception("Falha ao chamar o LLM (dica)")
        raise HTTPException(status_code=502, detail=_ERRO_DICA) from None

    sessao["nivel_dica_maximo_dado"] = nivel
    return HintResponse(dica=dica, nivel=nivel)


@app.post("/api/giveup", response_model=GiveUpResponse)
def desistir(req: GiveUpRequest) -> GiveUpResponse:
    """Encerra a sessão e revela a resposta com o deboche característico do Mestre."""
    try:
        sessao = obter_sessao(req.session_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    try:
        reacao = revelar_resposta(sessao["pergunta"], sessao["resposta"])
    except Exception:
        logger.exception("Falha ao chamar o LLM (revelação)")
        reacao = f"Ah, desistiu? A resposta era '{sessao['resposta']}'. Mais sorte na próxima!"

    resposta = sessao["resposta"]
    encerrar_sessao(req.session_id)
    return GiveUpResponse(resposta=resposta, reacao=reacao)


_DIR_FRONTEND = Path(__file__).resolve().parent.parent / "frontend"
app.mount("/", StaticFiles(directory=_DIR_FRONTEND, html=True), name="frontend")
