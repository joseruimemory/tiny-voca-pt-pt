// A pronúncia (pronuncia.js, o pronuncia-pt em JavaScript) e o modelo (ONNX Runtime Web) fora da linha principal
// (23 Nov 2026), como o web/public/worker.js do tiny-voca original, mas sem Python no navegador.
// Mensagens que chegam: {type: "load"} e {type: "speak", id, text, voice, speed}. Mensagens que saem: status,
// ready, sentence (com o áudio, logo que é feito), done (o clipe inteiro), error.

const ORT = "https://cdn.jsdelivr.net/npm/onnxruntime-web@1.31.1/dist/";   // 2.1: a actual (26 Out 2026); provada no Chrome sem janela a 30 Nov 2026
importScripts("pronuncia.js?v=4", "subida.js", ORT + "ort.wasm.min.js");

let session, config;
const status = (text, progress) => postMessage({ type: "status", text, progress });

// Muda quando os ficheiros de assets/ mudarem, para o navegador os ir buscar de novo.
const VERSION = "4";
// a 2.1 (30 Nov 2026), exportada com --external-noise --rise-inputs, com as duas cabeças de onda num banco. POR PUBLICAR: depois
// do envio ao Hugging Face, trocar «main» pelo commit do envio, como na 2.0 (2c23b593…), para a demonstração não mudar sozinha
const MODELO = "https://huggingface.co/joserui/tiny-voca-pt-pt/resolve/a527d03ae2d31272b1518ce0c832929afc3708a7/onnx/tiny-voca-pt-pt-2.1.onnx";

// O que se descarrega fica na cache do navegador: a segunda visita começa sem rede.
async function download(url, label) {
  const key = `${url}?v=${VERSION}`;
  let store = null;
  try {
    store = await caches.open("tiny-voca-pt-pt-" + VERSION);
    const hit = await store.match(key);
    if (hit) return new Uint8Array(await hit.arrayBuffer());
  } catch (error) { store = null; }
  const response = await fetch(key);
  if (!response.ok) throw new Error(`${url}: ${response.status}`);
  const total = Number(response.headers.get("content-length")) || 0;
  let bytes;
  if (!response.body || !total) bytes = new Uint8Array(await response.arrayBuffer());
  else {
    const reader = response.body.getReader(), chunks = [];
    let received = 0;
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      chunks.push(value); received += value.length;
      status(label, received / total);
    }
    bytes = new Uint8Array(received);
    let offset = 0;
    for (const chunk of chunks) { bytes.set(chunk, offset); offset += chunk.length; }
  }
  if (store) store.put(key, new Response(bytes)).catch(() => {});
  return bytes;
}

async function load() {
  config = await (await fetch("assets/config.json?v=" + VERSION)).json();
  // os símbolos do modelo têm de ser, pela mesma ordem, os da pronúncia: senão as fichas não querem dizer nada
  if (JSON.stringify(config.symbols) !== JSON.stringify(PronunciaPT.SIMBOLOS)) throw new Error("the phonemizer and the model disagree on the symbols");
  PronunciaPT.definirAbertas(await (await fetch("assets/abertas.txt?v=" + VERSION)).text());
  // as tabelas da pronúncia 0.4 (o mapa do Acordo, as consoantes ditas, o trema, as grafias do Brasil, os acentos)
  const tabela = async (nome) => (await fetch("assets/" + nome + "?v=" + VERSION)).text();
  PronunciaPT.definirTabelas({ pronunciadas: await tabela("pronunciadas.txt"), brpt: await tabela("br-pt.tsv"),
    trema: await tabela("trema.tsv"), ao90: await tabela("ao90.tsv"), acentos: await tabela("ao90-acentos.tsv") });
  // o modelo vem do Hugging Face (36 MB, com a cabeça de onda da M02): o .gitignore do original deixa os .onnx fora do git, e assim o repositório
  // não carrega com ele
  const bytes = await download(MODELO, "Loading the model");
  status("Starting the model");
  ort.env.wasm.wasmPaths = ORT;
  ort.env.wasm.numThreads = 1;
  session = await ort.InferenceSession.create(bytes, { executionProviders: ["wasm"] });
}

// As frases, sem cortar depois de um título, de uma inicial ou dentro de um número.
const ABREVIATURAS = /(?:(?<![\p{L}])(?:sr|sra|srs|dr|dra|drs|prof|profa|eng|arq|exmo|exma|etc|pág|págs|vol|av|n\.º|cf|ex)|(?<![\p{L}])\p{Lu})\.$/iu;
function sentences(text) {
  const parts = [];
  let current = "";
  for (const piece of text.replace(/\s+/g, " ").trim().split(/(?<=[.!?…]["')\]»]?)\s+(?=["'(\[«]?[\p{Lu}\p{N}])/u)) {
    current = current ? current + " " + piece : piece;
    if (!ABREVIATURAS.test(current)) { parts.push(current); current = ""; }
  }
  if (current) parts.push(current);
  return parts.filter((part) => /[\p{L}\p{N}]/u.test(part));
}

// Um ponto final quando o texto acaba sem sinal: antes do sinal a voz alonga a última sílaba e deixa cair o som;
// sem ele, o áudio corta-se. Como tiny_voca.infer.finished.
function finished(text) {
  const body = text.replace(/\s+$/, "");
  if (!body) return text;
  const last = body.split(/\s+/).pop();
  const marked = /[\p{L}\p{N}]/u.test(last) ? /[.!?…,;:]["'”’)\]»]*$/.test(last) : /[.!?…]/.test(last) || /^[,;:]$/.test(last);
  return marked ? text : body + ".";
}

// Uma elocução leva no máximo max_tokens fichas; uma frase mais comprida corta-se nas vírgulas, depois nas palavras.
function fit(sentence) {
  const result = PronunciaPT.fichas(sentence);
  if (!result) return [];
  if (result.ids.length <= config.max_tokens - 12) return [result];
  const pieces = sentence.split(/(?<=[,;:—])\s+/);
  if (pieces.length > 1) return pieces.flatMap(fit);
  const words = sentence.split(" ");
  if (words.length < 2) return [];
  const half = Math.ceil(words.length / 2);
  return [...fit(words.slice(0, half).join(" ")), ...fit(words.slice(half).join(" "))];
}

// O ruído do oscilador, gaussiano, com a semente de cada elocução (o Python usa a do torch; aqui, um gerador próprio:
// o som é do mesmo género, as amostras não são as mesmas).
function ruido(n, semente) {
  let a = (semente + 0x9e3779b9) >>> 0;
  const aleatorio = () => {                               // mulberry32
    a = (a + 0x6d2b79f5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  const x = new Float32Array(n);
  for (let i = 0; i < n; i += 2) {                        // Box-Muller
    const r = Math.sqrt(-2 * Math.log(1 - aleatorio())), th = 2 * Math.PI * aleatorio();
    x[i] = r * Math.cos(th);
    if (i + 1 < n) x[i + 1] = r * Math.sin(th);
  }
  return x;
}

// Uma elocução, como o TinyVoca.synthesize. Uma afirmação faz uma passagem só: o ruído vai com folga (o gerador dá as
// mesmas primeiras amostras qualquer que seja o comprimento, e o grafo só usa as que precisa). Uma pergunta de sim ou não
// aproveita essa passagem para os quadros e a prosódia previstos, e faz mais uma com a subida; na voz que o pede, e só
// se o fim se perdeu, mais as do reforço (até seis, uma por escala).
const FOLGA_QUADROS = 16;     // quadros por ficha no ruído da primeira passagem (as frases da prova dão 5 a 8)
async function synthesize(phones, voice, speed, sobe, semente) {
  const count = phones.ids.length;
  const integers = (values) => new ort.Tensor("int64", BigInt64Array.from(values.map(BigInt)), [1, count]);
  const scalar = (value) => new ort.Tensor("float32", Float32Array.from([value]), [1]);
  const frames = (values) => new ort.Tensor("float32", values, [1, values.length]);
  const run = async (noise, offset, boost) => session.run({
    tokens: integers(phones.ids), stress: integers(phones.acento),
    voice: new ort.Tensor("int64", BigInt64Array.from([BigInt(voice)]), [1]),
    speed: scalar(speed), pitch_shift: scalar(0), pitch_range: scalar(1),
    noise: new ort.Tensor("float32", noise, [1, noise.length]), pitch_offset: frames(offset), voice_boost: frames(boost),
  });
  const nada = new Float32Array(1);
  let noise = ruido(config.hop * Math.min(config.max_frames, Math.ceil(FOLGA_QUADROS * count / speed) + 64), semente);
  let primeira;
  try {
    primeira = await run(noise, nada, nada);
  } catch (error) {             // mais quadros do que a folga: o ruído inteiro
    noise = ruido(config.hop * config.max_frames, semente);
    primeira = await run(noise, nada, nada);
  }
  const durations = Array.from(primeira.durations.data, Number);
  const n = durations.reduce((s, d) => s + d, 0) * config.hop;
  const o = { pitch: primeira.pitch.data, voicing: primeira.voicing.data, energy: primeira.energy.data,
              voice_ratio: primeira.voice_ratio.data, durations };
  const subida = sobe ? SubidaPT.desvioSubida(o, phones.ids, phones.acento, config) : null;
  if (!subida) return primeira.audio.data.slice(0, n);
  const ouvida = await run(noise, subida.desvio, nada);
  const w0 = ouvida.audio.data.slice(0, n);
  if (!subida || !config.voice_boost.speakers.includes(config.voices[voice])) return w0;
  if (SubidaPT.ouveSe(w0, ouvida.f0.data, subida.troco, o.voicing, config)) return w0;
  const reforco = SubidaPT.reforcoQuadros(o.voice_ratio, o.voicing, subida.troco, config);
  const falar = async (escala) => {
    const b = escala === 1.0 ? reforco : reforco.map((x) => Math.fround(x * Math.fround(escala)));
    return (await run(noise, subida.desvio, b)).audio.data.slice(0, n);
  };
  return (await SubidaPT.reforcar(w0, falar, config)).onda;
}

// O modelo passa às vezes de 1,0, o que cortaria no ficheiro de 16 bits: o clipe inteiro baixa então.
const PEAK = 0.99;
function limitPeak(samples) {
  let loudest = 0;
  for (let i = 0; i < samples.length; i++) loudest = Math.max(loudest, Math.abs(samples[i]));
  if (loudest > PEAK) for (let i = 0; i < samples.length; i++) samples[i] *= PEAK / loudest;
}

async function speak({ id, text, voice, speed }) {
  const started = performance.now();
  const list = sentences(finished(text));
  const chunks = [];
  let phonemeTime = 0, modelTime = 0;
  for (let index = 0; index < list.length; index++) {
    let mark = performance.now();
    const utterances = fit(list[index]);
    const spoken = PronunciaPT.fonemas(list[index]);
    phonemeTime += performance.now() - mark;
    const pergunta = SubidaPT.simNao(list[index]);
    for (let u = 0; u < utterances.length; u++) {
      const phones = utterances[u];
      mark = performance.now();
      const audio = await synthesize(phones, voice, speed, pergunta && u === utterances.length - 1, chunks.length);
      modelTime += performance.now() - mark;
      chunks.push(audio);
      const heard = audio.slice();
      limitPeak(heard);
      postMessage({ type: "sentence", id, index, total: list.length, phonemes: spoken, audio: heard,
                    sampleRate: config.sample_rate }, [heard.buffer]);
    }
  }
  if (!chunks.length) {
    postMessage({ type: "error", id, message: "Nothing to read: type some Portuguese text.", plain: true });
    return;
  }
  const length = chunks.reduce((sum, chunk) => sum + chunk.length, 0);
  const audio = new Float32Array(length);
  let offset = 0;
  for (const chunk of chunks) { audio.set(chunk, offset); offset += chunk.length; }
  limitPeak(audio);
  postMessage({ type: "done", id, audio, sampleRate: config.sample_rate, phonemeTime, modelTime,
                totalTime: performance.now() - started }, [audio.buffer]);
}

onmessage = async ({ data }) => {
  try {
    if (data.type === "load") {
      await load();
      postMessage({ type: "ready", voices: config.voices, sampleRate: config.sample_rate });
    } else if (data.type === "speak") {
      await speak(data);
    }
  } catch (error) {
    postMessage({ type: "error", id: data.id, message: String(error && error.message || error) });
  }
};
