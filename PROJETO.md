# Mestre das Charadas — Documentação Técnica Completa

> Jogo interativo por voz onde um personagem de IA apresenta charadas, avalia respostas semanticamente e dá dicas progressivas. Construído com FastAPI + LangChain + ChromaDB + Web Speech API, com fallback automático entre 4 provedores de LLM.

---

## Índice

1. [Visão Geral](#1-visão-geral)
2. [Estrutura de Arquivos](#2-estrutura-de-arquivos)
3. [Arquitetura do Sistema](#3-arquitetura-do-sistema)
4. [APIs e Endpoints](#4-apis-e-endpoints)
5. [Agentes de IA](#5-agentes-de-ia)
6. [Sistema de Fallback Multi-Provedor](#6-sistema-de-fallback-multi-provedor)
7. [RAG — Recuperação de Charadas](#7-rag--recuperação-de-charadas)
8. [Frontend](#8-frontend)
9. [Variáveis de Ambiente](#9-variáveis-de-ambiente)
10. [Como Executar](#10-como-executar)
11. [Status das API Keys](#11-status-das-api-keys)

---

## 1. Visão Geral

O **Mestre das Charadas** é uma aplicação web fullstack onde:

1. O jogador clica em **Nova charada** → o backend busca uma charada no banco vetorial (ChromaDB), passa para o Agente Criador que a narra com personalidade, e o frontend fala o texto em voz alta (TTS nativo do navegador).
2. O jogador responde por **voz** (microfone via Web Speech API) ou por **texto** (fallback para navegadores sem STT).
3. O Agente Avaliador julga a resposta **semanticamente** — aceita sinônimos e formulações equivalentes — e reage com humor.
4. Se o jogador errar várias vezes, o Agente Dica gera sugestões **progressivas** (nível 1 = sutil, nível 3 = quase entrega).
5. O jogador pode desistir; o Mestre revela a resposta com deboche.

**Diferenciais de robustez para apresentação:**
- Fallback automático entre 4 provedores de LLM sem pausa perceptível
- Mensagens amigáveis em caso de falha total (nenhuma tela de erro técnico)
- Dicas tratadas como bônus: se falharem, o jogo continua normalmente
- Timeout de 15 s nas chamadas de rede para não travar a interface

---

## 2. Estrutura de Arquivos

```
Mestre das Charadas/
│
├── backend/
│   ├── main.py              # FastAPI: rotas, tratamento de erros, serve o frontend
│   ├── config.py            # Leitura do .env e validação das API keys
│   ├── llm.py               # Fábrica de LLMs: build_providers() + get_embeddings()
│   ├── llm_fallback.py      # LLMFallbackChain: fallback automático entre provedores
│   ├── game.py              # Gerenciamento de sessões em memória
│   ├── models.py            # Schemas Pydantic de request/response
│   │
│   ├── agents/
│   │   ├── creator.py       # Agente 1: apresenta a charada com personalidade
│   │   ├── evaluator.py     # Agente 2: avalia a resposta semanticamente
│   │   └── hinter.py        # Agente 3: gera dicas progressivas e revela resposta
│   │
│   ├── prompts/
│   │   ├── creator_prompt.py
│   │   ├── evaluator_prompt.py
│   │   └── hinter_prompt.py
│   │
│   ├── rag/
│   │   ├── ingest.py        # Popula ChromaDB a partir de charadas.json
│   │   └── retriever.py     # Busca charadas no ChromaDB com filtros opcionais
│   │
│   └── data/
│       └── charadas.json    # Catálogo: 27 charadas | 5 temas | 3 dificuldades
│
├── frontend/
│   ├── index.html           # Interface do jogo
│   ├── styles.css           # Tema escuro roxo/dourado
│   └── app.js               # Lógica: STT, TTS, fetch para a API
│
├── chroma_db/               # Banco vetorial persistido em disco
├── .env                     # API keys (não commitar)
├── .env.example             # Template com instruções
├── requirements.txt         # Dependências Python
└── PROJETO.md               # Este arquivo
```

---

## 3. Arquitetura do Sistema

```
┌─────────────────────────────────────────────────┐
│                  FRONTEND (browser)              │
│  index.html + styles.css + app.js               │
│                                                  │
│  Web Speech API (STT)  ←→  SpeechSynthesis (TTS)│
│           ↕                                      │
│     fetch() com timeout 15s                      │
└────────────────────┬────────────────────────────┘
                     │ HTTP POST /api/*
┌────────────────────▼────────────────────────────┐
│              BACKEND — FastAPI                   │
│  /api/start  /api/answer  /api/hint  /api/giveup │
│                    │                             │
│         ┌──────────▼──────────┐                 │
│         │   game.py (sessões) │                 │
│         └──────────┬──────────┘                 │
│                    │                             │
│    ┌───────────────┼───────────────┐             │
│    ▼               ▼               ▼             │
│ creator.py    evaluator.py    hinter.py           │
│    │               │               │             │
│    └───────────────┴───────────────┘             │
│                    │                             │
│         LLMFallbackChain.invoke()                │
│                    │                             │
│    ┌───────────────▼───────────────────────┐    │
│    │           build_providers()            │    │
│    │  1. Gemini  2. Groq  3. OpenAI  4. xAI│    │
│    └───────────────────────────────────────┘    │
│                    │                             │
│         ┌──────────▼──────────┐                 │
│         │  ChromaDB (RAG)     │                 │
│         │  retriever.py       │                 │
│         └─────────────────────┘                 │
└─────────────────────────────────────────────────┘
```

---

## 4. APIs e Endpoints

Todos retornam JSON. O frontend serve em `http://localhost:8000`.

### `POST /api/start`
Inicia uma nova rodada.

| Campo request | Tipo | Descrição |
|---|---|---|
| `tema` | `string \| null` | Filtra por tema (animais, objetos, lógica, natureza, trocadilhos) |
| `dificuldade` | `string \| null` | Filtra por dificuldade (fácil, médio, difícil) |

| Campo response | Tipo | Descrição |
|---|---|---|
| `session_id` | `string` | UUID da sessão |
| `charada_falada` | `string` | Texto narrado pelo Mestre (já com personalidade) |
| `tema` | `string` | Tema da charada sorteada |
| `dificuldade` | `string` | Dificuldade da charada sorteada |

### `POST /api/answer`
Avalia a tentativa do jogador.

| Campo request | Tipo | Descrição |
|---|---|---|
| `session_id` | `string` | UUID da sessão ativa |
| `transcricao` | `string` | Texto capturado pelo STT ou digitado |

| Campo response | Tipo | Descrição |
|---|---|---|
| `correto` | `bool` | Se a tentativa foi aceita |
| `reacao` | `string` | Fala do Mestre com humor |
| `dica` | `string \| null` | Dica automática (aparece a partir do 2º erro) |
| `tentativas` | `int` | Total de tentativas feitas |
| `encerrado` | `bool` | `true` se acertou |

### `POST /api/hint`
Solicita a próxima dica progressiva (níveis 1–3).

| Campo request | Tipo |
|---|---|
| `session_id` | `string` |

| Campo response | Tipo | Descrição |
|---|---|---|
| `dica` | `string` | Texto da dica |
| `nivel` | `int` | Nível da dica gerada (1=sutil, 3=quase entrega) |

### `POST /api/giveup`
Encerra a sessão e revela a resposta.

| Campo request | Tipo |
|---|---|
| `session_id` | `string` |

| Campo response | Tipo | Descrição |
|---|---|---|
| `resposta` | `string` | Resposta correta da charada |
| `reacao` | `string` | Fala debochada do Mestre |

---

## 5. Agentes de IA

Todos os agentes usam `LLMFallbackChain` — se o provedor ativo cair por cota, o próximo assume automaticamente.

### Agente 1 — Criador (`agents/creator.py`)

**Função:** `criar_apresentacao(charada: dict) -> str`

**O que faz:** Recebe a charada bruta do RAG e transforma em uma apresentação carismática, debochada e teatral. Nunca altera a pergunta nem revela a resposta.

**Prompt:** Instrui o modelo a ser o "Mestre das Charadas", com no máximo 2 frases de introdução + a pergunta exata.

**Output:** String com o texto narrado pelo TTS.

---

### Agente 2 — Avaliador (`agents/evaluator.py`)

**Função:** `avaliar(pergunta, resposta, sinonimos, tentativa) -> ResultadoAvaliacao`

**O que faz:** Julga semanticamente se a tentativa do jogador corresponde à resposta correta. Aceita sinônimos, hiperônimos próximos e formulações equivalentes. Reage com humor.

**Output:** JSON estruturado com:
- `correto: bool`
- `confianca: float` (0.0–1.0)
- `reacao: string` (fala do Mestre)

**Parsing:** Remove cercas markdown (` ```json ``` `) antes de parsear o JSON. Em caso de falha de parse, retorna `correto=False` com reação padrão — o jogo nunca crasha.

---

### Agente 3 — Dica (`agents/hinter.py`)

**Funções:**
- `gerar_dica(pergunta, resposta, nivel: int) -> str` — dica progressiva
- `revelar_resposta(pergunta, resposta) -> str` — revelação com deboche

**O que faz:** Gera dicas calibradas pelo nível (1=sutil, 2=média, 3=quase entrega) sem nunca revelar a resposta literal. Na revelação, usa tom debochado e confirma a resposta claramente.

---

## 6. Sistema de Fallback Multi-Provedor

### Arquivo: `backend/llm_fallback.py`

```
LLMFallbackChain.invoke(input_dict)
    │
    ├── build_providers() → [(nome, llm), ...]  ← só provedores com key configurada
    │
    ├── tenta Provedor 1
    │     └── erro? → _is_quota_error(exc)?
    │                     ├── sim → log warning → continua para Provedor 2
    │                     └── não → re-raise (não é problema de cota, não faz fallback)
    │
    ├── tenta Provedor 2
    │     └── (mesma lógica...)
    │
    └── todos falharam → RuntimeError (capturado pelo main.py → HTTP 502 amigável)
```

### Detecção de erros de cota (`_is_quota_error`)

Detecta erros de qualquer provedor verificando o **nome da classe** e a **mensagem**:

| Sinal detectado | Provedor afetado |
|---|---|
| `"429"` na mensagem | Universal |
| `"resourceexhausted"` no nome da classe | Google Gemini |
| `"ratelimit"` no nome da classe | Groq, OpenAI |
| `"quota"` na mensagem | Google, outros |
| `"exhausted"` na mensagem | Google |
| `"rate limit"` na mensagem | Groq, OpenAI, xAI |
| `"too many requests"` na mensagem | Universal |

**Erros que NÃO ativam fallback** (re-raise imediato): `ValueError`, `KeyError`, `RuntimeError`, erros de rede, etc.

### Ordem e configuração dos provedores

| # | Provedor | Modelo | Lib | Key no `.env` |
|---|---|---|---|---|
| 1 | Google Gemini | `gemini-2.5-flash` | `langchain-google-genai` | `GEMINI_API_KEY` |
| 2 | Groq (Llama) | `llama-3.3-70b-versatile` | `langchain-groq` | `GROQ_API_KEY` |
| 3 | OpenAI | `gpt-4o-mini` | `langchain-openai` | `OPENAI_API_KEY` |
| 4 | xAI Grok | `grok-3-mini` | `langchain-openai` (base_url xAI) | `XAI_API_KEY` |

> **Embeddings** sempre usam Gemini (`models/gemini-embedding-001`) e não participam do fallback — geram cota desprezível.

---

## 7. RAG — Recuperação de Charadas

### Catálogo (`backend/data/charadas.json`)

- **27 charadas** com os campos: `id`, `tema`, `dificuldade`, `pergunta`, `resposta`, `sinonimos_aceitos`
- **5 temas:** animais, lógica, natureza, objetos, trocadilhos
- **3 dificuldades:** fácil, médio, difícil

### Ingestão (`backend/rag/ingest.py`)

**Comando:** `python -m backend.rag.ingest`

- Lê `charadas.json`, gera embeddings (Gemini) e indexa no ChromaDB
- Idempotente: charadas com o mesmo `id` não são duplicadas
- Metadados indexados: `id`, `resposta`, `tema`, `dificuldade`, `sinonimos_aceitos`
- O campo `page_content` indexado é a **pergunta** (para busca semântica)

### Recuperação (`backend/rag/retriever.py`)

**Função:** `buscar_charada(tema, dificuldade) -> dict`

- Filtra por tema e/ou dificuldade via query ChromaDB com `$and`/`$or`
- Se nenhum resultado, busca no catálogo completo (sem filtro) — nunca retorna vazio
- Seleção **pseudo-aleatória** entre os candidatos para não repetir a mesma charada sempre

---

## 8. Frontend

### Tecnologias

| Tecnologia | Uso |
|---|---|
| **Web Speech API — SpeechRecognition** | Captura a resposta do jogador por voz (STT) |
| **Web Speech API — SpeechSynthesis** | Narra o Mestre e as reações (TTS) |
| **Fetch API** | Comunicação com o backend (com AbortController + timeout 15 s) |
| **HTML/CSS puro** | Interface sem frameworks |

### Fluxo da interface

```
[Nova charada]
    → POST /api/start
    → exibe texto + TTS narra
    → habilita botões de interação

[Responder 🎤]
    → SpeechRecognition.start()
    → onresult → POST /api/answer
    → TTS narra reação do Mestre
    → se dica disponível, exibe

[Pedir dica 💡]
    → POST /api/hint
    → exibe + TTS narra dica

[Desistir 🏳️]
    → POST /api/giveup
    → exibe resposta + TTS narra revelação
```

### Fallback de texto

Navegadores sem suporte a STT (Firefox, alguns móveis) recebem automaticamente um campo de texto com botão "Enviar". O jogo funciona igual, só sem o microfone.

### Tratamento de erros no frontend

- Timeout de rede (15 s via `AbortController`): "O Mestre demorou demais. Tente de novo!"
- HTTP 502 do backend: exibe `detail` da resposta JSON (mensagem amigável pré-definida)
- Erro de microfone: exibe mensagem de permissão e reabilita os botões
- Falha no TTS: `utter.onerror` garante que os botões voltam ao estado correto

---

## 9. Variáveis de Ambiente

| Variável | Obrigatória | Descrição |
|---|---|---|
| `GEMINI_API_KEY` | Uma das 4 | Google Gemini (LLM + embeddings) |
| `GROQ_API_KEY` | Uma das 4 | Groq / Llama 3.3 — fallback gratuito |
| `OPENAI_API_KEY` | Uma das 4 | OpenAI GPT-4o-mini — fallback pago |
| `XAI_API_KEY` | Uma das 4 | xAI Grok — fallback com crédito grátis |
| `GEMINI_MODEL` | Não | Padrão: `gemini-2.5-flash` |
| `GROQ_MODEL` | Não | Padrão: `llama-3.3-70b-versatile` |
| `OPENAI_MODEL` | Não | Padrão: `gpt-4o-mini` |
| `XAI_MODEL` | Não | Padrão: `grok-3-mini` |
| `CHROMA_DIR` | Não | Padrão: `./chroma_db` |
| `LANGCHAIN_TRACING_V2` | Não | `"true"` para ativar LangSmith |
| `LANGCHAIN_API_KEY` | Não | Key do LangSmith (monitoramento) |

> A aplicação valida na inicialização que **ao menos uma** das 4 keys de LLM está preenchida. Se nenhuma estiver, lança `ValueError` antes de subir o servidor.

---

## 10. Como Executar

### Pré-requisitos

- Python 3.11+
- Virtualenv ativado (`.venv`)

### Instalação

```bash
pip install -r requirements.txt
```

### Popular o banco de charadas (apenas uma vez)

```bash
python -m backend.rag.ingest
```

### Iniciar o servidor

```bash
uvicorn backend.main:app --reload
```

Acesse: `http://localhost:8000`

### Dependências principais

| Pacote | Versão | Função |
|---|---|---|
| `fastapi` | 0.115.9 | Framework web |
| `uvicorn` | 0.34.3 | Servidor ASGI |
| `langchain` | 0.3.25 | Orquestração de LLMs |
| `langchain-google-genai` | 2.1.4 | Integração Gemini |
| `langchain-groq` | ≥1.1.0 | Integração Groq/Llama |
| `langchain-openai` | ≥1.3.0 | Integração OpenAI e xAI |
| `langchain-chroma` | 0.2.4 | Integração ChromaDB |
| `chromadb` | 1.0.12 | Banco vetorial local |
| `pydantic` | 2.11.5 | Validação de schemas |
| `python-dotenv` | 1.1.0 | Leitura do `.env` |

---

## 11. Status das API Keys

Verificado em 2026-06-18.

| Provedor | Status | Cota aproximada |
|---|---|---|
| Google Gemini | ✅ Configurado | ~20 req/dia (free tier) |
| Groq (Llama 3.3) | ✅ Configurado | ~14.400 req/dia (free tier) |
| OpenAI (GPT-4o-mini) | ✅ Configurado | Pago (~$0.15/1M tokens) |
| xAI Grok | ✅ Configurado | $25 de crédito grátis |

**Ordem de fallback ativa:** Gemini → Groq → OpenAI → xAI Grok

Quando a cota do Gemini esgotar, o sistema cai automaticamente para o Groq sem nenhuma intervenção — o jogador não percebe, o jogo não trava.
