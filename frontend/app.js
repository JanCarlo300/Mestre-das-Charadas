// Lógica do frontend: fala/escuta via Web Speech API e fala com o backend via fetch.

let sessionId = null;

const statusEl = document.getElementById("status");
const charadaTextoEl = document.getElementById("charada-texto");
const respostaAreaEl = document.getElementById("resposta-area");
const transcricaoTextoEl = document.getElementById("transcricao-texto");
const dicaAreaEl = document.getElementById("dica-area");
const dicaTextoEl = document.getElementById("dica-texto");
const contadorEl = document.getElementById("contador-tentativas");

const btnNovaCharada = document.getElementById("btn-nova-charada");
const btnResponder = document.getElementById("btn-responder");
const btnDica = document.getElementById("btn-dica");
const btnDesistir = document.getElementById("btn-desistir");

const TIMEOUT_REDE_MS = 15000;

const fallbackAreaEl = document.getElementById("fallback-area");
const inputRespostaEl = document.getElementById("input-resposta");
const btnEnviarTexto = document.getElementById("btn-enviar-texto");

const SpeechRecognitionAPI = window.SpeechRecognition || window.webkitSpeechRecognition;
const suportaReconhecimento = !!SpeechRecognitionAPI;

let reconhecimento = null;
if (suportaReconhecimento) {
  reconhecimento = new SpeechRecognitionAPI();
  reconhecimento.lang = "pt-BR";
  reconhecimento.continuous = false;
  reconhecimento.interimResults = false;
} else {
  // Navegador sem suporte a STT: libera o campo de texto como alternativa.
  fallbackAreaEl.hidden = false;
}

function definirStatus(texto) {
  statusEl.textContent = texto;
}

function falar(texto, aoTerminar) {
  speechSynthesis.cancel(); // limpa fila pendente (bug do Chrome)
  definirStatus("🗣️ Falando...");
  const utter = new SpeechSynthesisUtterance(texto);
  utter.lang = "pt-BR";
  utter.rate = 1.0;
  utter.pitch = 1.1;

  const vozes = speechSynthesis.getVoices();
  const vozPtBr =
    vozes.find((v) => v.lang === "pt-BR") || vozes.find((v) => v.lang && v.lang.startsWith("pt"));
  if (vozPtBr) utter.voice = vozPtBr;

  const finalizar = () => {
    definirStatus("Pronto");
    if (aoTerminar) aoTerminar();
  };
  utter.onend = finalizar;
  utter.onerror = finalizar;

  speechSynthesis.speak(utter);
}

async function chamarApi(rota, corpo) {
  const controlador = new AbortController();
  const idTimeout = setTimeout(() => controlador.abort(), TIMEOUT_REDE_MS);

  let resposta;
  try {
    resposta = await fetch(`/api${rota}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(corpo || {}),
      signal: controlador.signal,
    });
  } catch (erro) {
    if (erro.name === "AbortError") {
      throw new Error("O Mestre demorou demais para responder. Tente de novo!");
    }
    throw new Error("Não consegui falar com o Mestre. Verifique sua conexão e tente de novo.");
  } finally {
    clearTimeout(idTimeout);
  }

  if (!resposta.ok) {
    const erro = await resposta.json().catch(() => ({ detail: "Erro desconhecido." }));
    throw new Error(erro.detail || "Erro ao falar com o Mestre.");
  }
  return resposta.json();
}

function habilitarRespostaUsuario(habilitado) {
  btnResponder.disabled = !habilitado || !suportaReconhecimento;
  btnDica.disabled = !habilitado;
  btnDesistir.disabled = !habilitado;
  inputRespostaEl.disabled = !habilitado;
  btnEnviarTexto.disabled = !habilitado;
}

async function novaCharada() {
  try {
    definirStatus("🤔 Pensando numa charada...");
    btnNovaCharada.disabled = true;
    habilitarRespostaUsuario(false);
    dicaAreaEl.hidden = true;
    respostaAreaEl.hidden = true;
    contadorEl.textContent = "0";

    const dados = await chamarApi("/start", {});
    sessionId = dados.session_id;
    charadaTextoEl.textContent = dados.charada_falada;

    falar(dados.charada_falada, () => {
      habilitarRespostaUsuario(true);
      btnNovaCharada.disabled = false;
    });
  } catch (erro) {
    definirStatus("⚠️ Algo deu errado");
    charadaTextoEl.textContent = `O Mestre tropeçou: ${erro.message}`;
    btnNovaCharada.disabled = false;
  }
}

async function enviarResposta(transcricao) {
  if (!sessionId || !transcricao) return;

  transcricaoTextoEl.textContent = transcricao;
  respostaAreaEl.hidden = false;

  try {
    definirStatus("🤔 O Mestre está julgando...");
    habilitarRespostaUsuario(false);

    const dados = await chamarApi("/answer", { session_id: sessionId, transcricao });
    contadorEl.textContent = String(dados.tentativas);

    if (dados.dica) {
      dicaTextoEl.textContent = dados.dica;
      dicaAreaEl.hidden = false;
    }

    falar(dados.reacao, () => {
      if (dados.encerrado) {
        definirStatus("🎉 Charada concluída! Peça uma nova.");
      } else {
        habilitarRespostaUsuario(true);
      }
    });
  } catch (erro) {
    definirStatus(`⚠️ ${erro.message}`);
    falar("Eita, parece que minha voz sumiu por um instante. Tenta de novo!", () => {
      habilitarRespostaUsuario(true);
    });
  }
}

async function pedirDica() {
  if (!sessionId) return;
  try {
    definirStatus("💡 Pensando numa dica...");
    btnDica.disabled = true;

    const dados = await chamarApi("/hint", { session_id: sessionId });
    dicaTextoEl.textContent = dados.dica;
    dicaAreaEl.hidden = false;

    falar(dados.dica, () => {
      btnDica.disabled = false;
    });
  } catch (erro) {
    definirStatus("⚠️ O Mestre não conseguiu pensar numa dica agora");
    btnDica.disabled = false;
  }
}

async function desistir() {
  if (!sessionId) return;
  try {
    definirStatus("🏳️ Revelando a resposta...");
    habilitarRespostaUsuario(false);

    const dados = await chamarApi("/giveup", { session_id: sessionId });
    dicaTextoEl.textContent = `A resposta era: ${dados.resposta}`;
    dicaAreaEl.hidden = false;

    falar(dados.reacao, () => {
      definirStatus("🎉 Charada concluída! Peça uma nova.");
    });
  } catch (erro) {
    definirStatus("⚠️ Algo deu errado");
    falar("Eita, nem para desistir deu certo agora! Tenta de novo.", () => {
      habilitarRespostaUsuario(true);
    });
  }
}

btnNovaCharada.addEventListener("click", novaCharada);
btnDica.addEventListener("click", pedirDica);
btnDesistir.addEventListener("click", desistir);

btnResponder.addEventListener("click", () => {
  if (!suportaReconhecimento) return;
  try {
    definirStatus("🎤 Ouvindo...");
    reconhecimento.start();
  } catch (erro) {
    definirStatus("⚠️ Não consegui acessar o microfone. Verifique a permissão.");
  }
});

if (suportaReconhecimento) {
  reconhecimento.onresult = (evento) => {
    const transcricao = evento.results[0][0].transcript;
    enviarResposta(transcricao);
  };
  reconhecimento.onerror = (evento) => {
    definirStatus(`⚠️ Erro no microfone: ${evento.error}`);
    habilitarRespostaUsuario(true);
  };
  reconhecimento.onend = () => {
    if (statusEl.textContent === "🎤 Ouvindo...") {
      definirStatus("Pronto");
    }
  };
}

btnEnviarTexto.addEventListener("click", () => {
  const texto = inputRespostaEl.value.trim();
  if (texto) {
    enviarResposta(texto);
    inputRespostaEl.value = "";
  }
});

inputRespostaEl.addEventListener("keydown", (evento) => {
  if (evento.key === "Enter") {
    btnEnviarTexto.click();
  }
});

// Em alguns navegadores a lista de vozes só fica disponível após este evento.
speechSynthesis.onvoiceschanged = () => {
  speechSynthesis.getVoices();
};
