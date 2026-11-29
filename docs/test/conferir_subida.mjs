// Confere o docs/subida.js com o Python (28 Nov 2026): o simNao contra o tiny_voca.infer.yes_no_question, e a subida
// e o reforço contra o mesmo cálculo feito em Python sobre as saídas do ONNX (os vectores de onnx_fala.py).
//   node docs/test/conferir_subida.mjs [<model.json> <vectores_subida.json.gz> <simnao.json>]
// Sem argumentos, usa o docs/assets/config.json e os vectores de docs/test/ (os do modelo da 2.0). O simnao.json vem no
// repositório; os vectores da subida e do reforço (12 MB, com o áudio do ONNX) fazem-se com o onnx_fala.py e não vêm:
// sem eles, só se confere o simNao.
import { existsSync, readFileSync } from "node:fs";
import { gunzipSync } from "node:zlib";
import { fileURLToPath } from "node:url";
import path from "node:path";
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const S = require("../subida.js");
const aqui = path.dirname(fileURLToPath(import.meta.url));
const [cfgPath, vecPath, simPath] = process.argv.length > 2 ? process.argv.slice(2)
  : [path.join(aqui, "../assets/config.json"), path.join(aqui, "vectores_subida.json.gz"), path.join(aqui, "simnao.json")];
const ler = (p) => p.endsWith(".gz") ? gunzipSync(readFileSync(p)).toString("utf8") : readFileSync(p, "utf8");
const cfg = JSON.parse(ler(cfgPath));
const V = existsSync(vecPath) ? JSON.parse(ler(vecPath)) : (console.log(`(sem ${vecPath}: a subida e o reforço não se conferem)`), { subida: [], reforco: [] });
const f = (b) => { const x = Buffer.from(b, "base64"); return Float32Array.from(new Float32Array(x.buffer, x.byteOffset, x.length / 4)); };
let erros = 0;
const sim = JSON.parse(ler(simPath));
let simErr = 0;
for (const [t, py] of sim) if (S.simNao(t) !== py) { if (simErr++ < 10) console.log("simNao DIFERE:", py, t); }
console.log(`simNao: ${sim.length - simErr} de ${sim.length} iguais ao Python`);
erros += simErr;
let maxd = 0, trocos = 0, subErr = 0;
for (const v of V.subida) {
  const o = { pitch: f(v.pitch), voicing: f(v.voicing), energy: f(v.energy), voice_ratio: f(v.voice_ratio), durations: v.durations };
  if (!v.offset && !v.span) continue;        // frase que não é pergunta de sim ou não: o Python não calculou a subida
  const r = S.desvioSubida(o, v.ids, v.stress, cfg);
  const py = v.offset ? f(v.offset) : null;
  if (!r || !py) { if (!!r !== !!py) subErr++; continue; }
  trocos++;
  if (JSON.stringify(r.troco) !== JSON.stringify(v.span)) subErr++;
  for (let i = 0; i < py.length; i++) maxd = Math.max(maxd, Math.abs(r.desvio[i] - py[i]));
}
console.log(`subida: ${V.subida.length} frases, ${trocos} com subida, troços diferentes ${subErr}, maior diferença no desvio ${maxd.toExponential(2)} (log F0)`);
erros += subErr + (maxd > 1e-5 ? 1 : 0);
let refErr = 0, maxb = 0;
for (const v of V.reforco) {
  const voicing = f(v.voicing), ratio = f(v.voice_ratio), f0 = f(v.f0), w0 = f(v.w0), py = f(v.boost);
  const heard = S.ouveSe(w0, f0, v.span, voicing, cfg);
  const b = S.reforcoQuadros(ratio, voicing, v.span, cfg);
  for (let i = 0; i < py.length; i++) maxb = Math.max(maxb, Math.abs(b[i] - py[i]));
  const tried = Object.fromEntries(Object.entries(v.tried).map(([k, x]) => [Number(k), f(x)]));
  // vectores antigos sem a escala 1 nas perguntas em que o pico mandou deixar: o Python não reforçou, e o JS também não pode
  if (!(1 in tried)) { if (v.scale != null) { refErr++; console.log("reforço sem a escala 1 nos vectores:", v.span); } continue; }
  const r = await S.reforcar(w0, async (escala) => { if (!(escala in tried)) throw new Error("escala não tentada pelo Python: " + escala); return tried[escala]; }, cfg);
  if (heard || r.escala !== v.scale || (r.escala && (r.lo !== v.lo || r.hi !== v.hi))) { refErr++; console.log("reforço DIFERE:", heard, r.escala, v.scale); }
}
console.log(`reforço: ${V.reforco.length} perguntas da M02 com o fim perdido, decisões diferentes ${refErr}, maior diferença no reforço ${maxb.toExponential(2)} dB`);
erros += refErr + (maxb > 1e-4 ? 1 : 0);
let ouvErr = 0;
for (const v of V.ouvir || []) if (S.ouveSe(f(v.w0), f(v.f0), v.span, f(v.voicing), cfg) !== v.heard) ouvErr++;
console.log(`o fim ouve-se?: ${(V.ouvir || []).length} perguntas da M02, decisões diferentes ${ouvErr}`);
erros += ouvErr;
process.exit(erros ? 1 : 0);
