# 🎭 Mestre das Charadas

Jogo de charadas por voz, narrado por uma IA com personalidade debochada. O
"Mestre" puxa charadas clássicas de um acervo (RAG), fala em voz alta, escuta
sua resposta pelo microfone, julga com bom humor (aceitando sinônimos) e dá
dicas progressivas quando você trava.

Projeto de demonstração construído para uma aula/apresentação, cobrindo na
prática: uso de LLM (Google Gemini), prompt engineering, arquitetura
multiagente, RAG (Retrieval-Augmented Generation) e multimodalidade (voz:
fala e escuta via Web Speech API).

## Como funciona (arquitetura)

```
                         ┌─────────────────────────┐
   Voz do jogador  ───▶  │   FRONTEND (navegador)   │
   (microfone)           │  HTML + CSS + JS puro     │
                         │  Web Speech API:          │
                         │   - SpeechRecognition (STT)│
                         │   - SpeechSynthesis (TTS)  │
                         └────────────┬─────────────┘
                                      │ fetch() JSON
                                      ▼
                         ┌─────────────────────────┐
                         │   BACKEND (FastAPI)       │
                         │   /api/start              │
                         │   /api/answer             │
                         │   /api/hint               │
                         │   /api/giveup             │
                         └──────┬──────┬──────┬──────┘
                                │      │      │
                  ┌─────────────┘      │      └─────────────┐
                  ▼                    ▼                     ▼
        ┌──────────────────┐ ┌──────────────────┐ ┌──────────────────┐
        │ Agente 1: Criador │ │ Agente 2: Avaliador│ │ Agente 3: Dicas  │
        │ apresenta a       │ │ julga a resposta   │ │ dá dicas         │
        │ charada (RAG)     │ │ (aceita sinônimos)  │ │ progressivas e   │
        │                   │ │ retorna JSON +      │ │ revela a resposta│
        │                   │ │ reação com humor    │ │ com deboche      │
        └─────────┬─────────┘ └──────────┬──────────┘ └──────────┬───────┘
                  │                      │                       │
                  ▼                      ▼                       ▼
            ┌──────────────────────────────────────────────────────┐
            │       LangChain (LCEL: prompt | LLM | parser)          │
            │       Google Gemini (gemini-2.5-flash, temp=1.0)       │
            └───────────────────────┬──────────────────────────────┘
                                     │ embeddings na ingestão/busca
                                     ▼
                         ┌─────────────────────────┐
                         │  ChromaDB (local, persist)│
                         │  Acervo de charadas (RAG) │
                         └─────────────────────────┘
```

Cada agente é um chain LangChain independente (prompt próprio, sem
compartilhar contexto entre si), o que mantém a separação de responsabilidades
exigida pelo projeto.

## Pré-requisitos

- Python 3.11+
- Google Chrome ou Microsoft Edge (necessário para a Web Speech API)
- Uma chave de API gratuita do Google Gemini (https://aistudio.google.com/apikey)
  — recomenda-se usar um projeto Google Cloud separado para preservar a cota
  gratuita

## Configuração (primeira vez)

```powershell
# 1. Criar e ativar o ambiente virtual
python -m venv .venv
.venv\Scripts\Activate.ps1

# 2. Instalar as dependências
pip install -r requirements.txt

# 3. Configurar as variáveis de ambiente
copy .env.example .env
# Edite o .env e preencha GEMINI_API_KEY com sua chave

# 4. Popular o banco vetorial (RAG) com o acervo de charadas
python -m backend.rag.ingest

# 5. Subir o servidor
uvicorn backend.main:app --reload
```

Abra **http://localhost:8000** no Chrome ou Edge e permita o uso do
microfone quando solicitado.

> Se o navegador não suportar reconhecimento de voz, a interface libera
> automaticamente um campo de texto como alternativa — o jogo nunca trava.

## Como jogar

1. Clique em **🎲 Nova charada** — o Mestre busca uma charada no acervo e a
   narra em voz alta.
2. Clique em **🎤 Responder** e fale sua resposta.
3. O Mestre julga sua resposta (aceitando sinônimos) e reage com humor.
4. Errando algumas vezes, uma dica aparece automaticamente; você também pode
   clicar em **💡 Pedir dica** (até o nível 3, o mais revelador).
5. Se quiser desistir, clique em **🏳️ Desistir** — o Mestre revela a
   resposta com deboche leve.

## Estrutura do projeto

```
backend/
  agents/        # Os 3 agentes (criador, avaliador, dicas/revelação)
  prompts/       # Templates de prompt de cada agente
  rag/           # Ingestão e busca no ChromaDB
  data/          # Acervo de charadas (charadas.json)
  config.py      # Carrega .env e expõe as configurações
  llm.py         # Fábrica do LLM e dos embeddings (Gemini)
  game.py        # Estado de sessão em memória (sem banco de dados)
  models.py      # Schemas Pydantic da API
  main.py        # Aplicação FastAPI (rotas + serve o frontend)
frontend/
  index.html     # Estrutura da página
  styles.css     # Tema visual (palco/teatro)
  app.js         # Web Speech API + chamadas à API
```

## Roteiro de demonstração (2 minutos)

1. **(15s)** Suba o servidor com o comando único (`uvicorn backend.main:app
   --reload`) e abra `http://localhost:8000` — mostre que é um único
   comando, sem build step.
2. **(20s)** Clique em "Nova charada": o Mestre fala a charada em voz alta
   (TTS) — destaque que ela veio do acervo via RAG (ChromaDB), não foi
   inventada pelo modelo.
3. **(30s)** Responda errado de propósito por voz (STT): mostre a reação
   debochada e a dica progressiva aparecendo após a segunda tentativa.
4. **(20s)** Peça uma dica extra com o botão "Pedir dica" (nível sobe) e
   depois responda certo, usando um sinônimo da resposta (não a palavra
   exata) — mostre que o Agente Avaliador entende sinônimos.
5. **(15s)** Em uma nova charada, clique em "Desistir" para mostrar a
   revelação debochada da resposta.
6. **(20s)** Encerre explicando rapidamente a arquitetura: 3 agentes
   LangChain separados, RAG com ChromaDB, voz 100% nativa do navegador (Web
   Speech API), backend FastAPI.

## Notas técnicas

- Nenhuma chave de API é hardcoded: tudo vem do `.env` (gitignored), apenas
  `.env.example` é versionado.
- O estado da sessão de jogo é mantido em memória no backend (sem banco de
  dados) — reiniciar o servidor zera as sessões em andamento, o que é
  esperado para uma demonstração.
- Erros de rede ou do provedor de IA (ex.: cota do Gemini excedida) nunca
  aparecem como erro técnico na tela: o usuário vê sempre uma mensagem
  amigável e teatral, enquanto o detalhe técnico vai para o log do servidor.
- A cota gratuita do Gemini é limitada (atualmente 20 requisições por
  modelo); se aparecer uma mensagem como "O Mestre ficou sem voz", aguarde
  alguns segundos e tente de novo.
