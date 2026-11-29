# tiny-voca PT-PT

Um modelo pequeno de texto para voz em português europeu, feito sobre o
[tiny-voca](https://github.com/n4ze3m/tiny-voca) de Muhammed Nazeem. Duas vozes
inventadas, F07 (feminina) e M02 (masculina), 4,5 milhões de parâmetros com o
gerador de onda incluído, mais uma cabeça de onda de 1,4 milhões na voz
masculina; 24 MB, 24 kHz. Em quatro núcleos de CPU (Apple M4 Pro), a voz
feminina fala 107 vezes mais depressa do que o tempo real, e a masculina 76.

[Experimentar no navegador](https://joseruimemory.github.io/tiny-voca-pt-pt/) · [Pesos e amostras no Hugging Face](https://huggingface.co/joserui/tiny-voca-pt-pt) · [README in English](README.md)

## As versões

| Versão | O que é | Vozes | Pronúncia |
|---|---|---|---|
| 1.0 | treino de raiz, 104 000 passos | F3, M1 | pronuncia-pt 0.1 |
| 1.1 | a 1.0 afinada 16 000 passos com as vogais abertas e fechadas medidas | F3, M1 | pronuncia-pt 0.2.0 (`pronuncia-pt/`) |
| **2.0** | um modelo novo, de raiz, com um corpus novo, 120 000 passos, afinado mais 5 000; uma cabeça de onda na voz masculina | **F07, M02** | **pronuncia-pt 0.4.3** (`pronuncia-pt-0.4/`) |

Uma afinação sobe o número de baixo; um modelo novo sobe o de cima. Cada modelo
confere que é usado com a pronúncia com que foi feito.

## O que traz a 2.0

- **Um corpus novo:** 38 490 frases escritas em Portugal (notícias, Common
  Voice, os blogues do autor, o Ciberdúvidas, livros e romances, livretos de
  horticultura de domínio público e 600 frases escritas para os casos difíceis),
  cerca de três vezes o texto da 1.1.
- **Um professor novo, escolhido de ouvido por um falante nativo:** o
  Qwen3-TTS 1.7B Base, em modo de contexto, contra o Sopro (o da 1.1), o
  Chatterbox, o Kokoro e o Piper.
- **Vozes novas,** a F07 e o M02, escolhidas de ouvido entre 22 desenhadas.
- **A grafia do Acordo lida como em Portugal:** «fatura», «arquiteto» e
  «direção» com a vogal aberta que a muda dava; o *c* e o *p* que ainda se
  dizem em Portugal («secção», «opção», «adepto») ditos; as grafias do Brasil,
  como «seção», lidas à portuguesa.
- **Homógrafos pelo contexto:** «sede», «leste», «seca», «molho», «colher»,
  «gosto», «almoço», «acordo»; os números com a vogal da base («novecentos»);
  «amanhã» com o primeiro *a* aberto.
- **As perguntas de sim ou não sobem no fim,** como em português europeu,
  desenhadas sobre o tom previsto no momento de falar (`--no-question-rise`
  desliga-o); as perguntas com palavra interrogativa continuam a descer. Na voz
  masculina, quando a última sílaba de uma pergunta sairia sussurrada, a voz
  dela é reforçada, nunca mais forte do que o resto da frase. O tom previsto da voz masculina
  é também suavizado de quadro a quadro antes do oscilador, dentro de cada
  troço vozeado.
- **Uma voz masculina sem o metálico:** o modelo afinado mais 5 000 passos com
  mais peso nos críticos, e uma cabeça de onda neuronal pequena só da voz
  masculina (1,4 milhões de parâmetros, treinada com o resto congelado), que
  corrige a onda do sintetizador no domínio da STFT e mantém o tom do
  oscilador. O ouvinte nativo que escolheu as vozes: «o metálico desapareceu
  praticamente, vamos dizer 90%».
- **A demonstração no navegador fala como o pacote,** com a subida, o reforço e
  a cabeça de onda.

## Instalar e usar

```bash
git clone https://github.com/joseruimemory/tiny-voca-pt-pt.git
cd tiny-voca-pt-pt
pip install -e . -e ./pronuncia-pt-0.4
hf download joserui/tiny-voca-pt-pt tiny-voca-pt-pt-2.0.pt --local-dir weights
export TINY_VOCA_FRONTEND=pt          # antes de o Python arrancar: o inventário fica fixo no import
python -m tiny_voca.infer --checkpoint weights/tiny-voca-pt-pt-2.0.pt \
  --voice F07 --text "Bom dia. Já regaste as couves?" --output bom-dia.wav
```

Vozes: `F07`, `M02`. Opções como no tiny-voca: `--speed`, `--pitch-shift`,
`--pitch-range`, `--text-file`, e `--no-question-rise`.

Para a 1.1, instala-se o `./pronuncia-pt` e usa-se o modelo dela
(`tiny-voca-pt-pt.pt`, tal como saiu na revisão
`9d547821151d1f009eada6f49b5be73af77ae245` do Hugging Face), com as vozes `F3` e
`M1`.

## Os dados e o treino (2.0)

| | |
|---|---|
| Frases | 38 490 de Portugal, 406 091 palavras |
| Fala | 76 980 clipes, 74,39 h, gerados em três Macs com o Qwen3-TTS Base; ficaram 65 986 (65,04 h) depois do alinhamento e dos filtros |
| Correcções nos dados | grafias de ajuda para o professor, a subida das perguntas posta por PSOLA, as pausas nas vírgulas, filtros para o «vezinhos» e para o [ʃ] antes de vogal |
| Treino | 120 000 passos de raiz, adversarial a partir do 8 000, 60,5 h num Mac mini M4 Pro (64 GB), PyTorch MPS; depois 5 000 passos de afinação (adversarial 1,2, STFT 3), e a cabeça de onda da voz masculina, 5 000 passos com o resto congelado |

O conjunto de dados publicado tem a parte cujo texto se pode redistribuir (o
Common Voice, os livretos de domínio público, as frases escritas para o
projecto e, com autorização dele, as frases dos blogues do autor): ver o
[cartão](https://huggingface.co/datasets/joserui/tiny-voca-pt-pt-data). A
arquitectura, as perdas e o código de treino são os do tiny-voca, sem
alterações além do inventário de fonemas, mais a cabeça de onda
(`src/tiny_voca/wave_head.py`).

## A avaliação

Taxa de erro de palavras, medida aqui com o código do
[Open TTS Leaderboard](https://huggingface.co/spaces/hf-audio/open_tts_leaderboard)
(menos é melhor):

| Modelo, voz | Média do leaderboard (MiniMax, ZTTS2) | 149 frases de Portugal, Qwen3-ASR | As mesmas, reconhecimento da Apple |
|---|---:|---:|---:|
| 1.1, F3 | 2,30 | 2,82 | 1,67 |
| 1.1, M1 | 2,63 | 2,66 | 1,88 |
| 2.0, F07 | 2,75 | 3,39 | 1,57 |
| 2.0, M02 | 2,40 | 3,19 | 1,72 |

Na medida do próprio leaderboard, a voz feminina da 2.0 fica atrás da F3 da
1.1: os conjuntos portugueses dele são quase todos de texto do Brasil, e o
reconhecedor ouve sobretudo português do Brasil. Em frases de Portugal, com o
reconhecedor da Apple (um só modelo de português), a 2.0 fica ligeiramente à
frente da 1.1, por duas ou três palavras em cerca de 1915.

## Limites

- O «molho» de tomate sai «mólho»: o professor diz os dois abertos, e as duas
  tentativas de o fechar pioravam outras coisas.
- «A seca» diz-se «sêca», a norma de Lisboa.
- Pela medida (2 meios-tons ou mais), a voz masculina não sobe em 7 de 32
  perguntas de sim ou não da prova; o ouvinte nativo achou as sete bem.
- A fala com que aprendeu é sintética: tem o sotaque do professor e alguns dos
  erros dele. A pronúncia vem de regras: palavras raras, nomes estrangeiros e
  abreviaturas podem sair mal.

Por favor, não usem as vozes para se fazerem passar por uma pessoa real.

## No navegador

[`docs/`](docs/) é a página da demonstração, servida pelo GitHub Pages: o modelo
em ONNX (exportado com `--external-noise --rise-inputs`, com a cabeça de onda
da voz masculina lá dentro, 35,6 MB, corrido pelo ONNX Runtime Web), o pronuncia-pt em JavaScript (`docs/pronuncia.js`) e a subida e
o reforço em JavaScript (`docs/subida.js`). O JavaScript dá exactamente os
fonemas do pacote Python (`node docs/test/conferir.mjs`: 13 657 textos) e
exactamente a subida e o reforço do modelo em PyTorch
(`docs/test/conferir_subida.mjs`).

## Créditos e licença

- O tiny-voca, de Muhammed Nazeem: o modelo, o código de treino e a receita
  (Apache-2.0). O README original fica em `README.tiny-voca.md`.
- O Qwen3-TTS Base e VoiceDesign, da equipa Qwen (Apache-2.0): a fala dos
  dados da 2.0 e as duas vozes. O Chatterbox, da Resemble AI (MIT): a ponte
  que deu às vozes desenhadas o sotaque de Lisboa. O Sopro, de Samuel Vitorino
  (Apache-2.0): a fala dos dados da 1.1.
- O Common Voice, da Mozilla (CC0): parte das frases.
- Os dicionários Natura (José João de Almeida, Universidade do Minho): as
  tabelas de grafia do pronuncia-pt 0.4, publicadas com a MPL 1.1
  (`pronuncia-pt-0.4/LICENCA-TABELAS.md`).
- `facebook/wav2vec2-lv-60-espeak-cv-ft`: o reconhecimento de fonemas para o
  alinhamento (só no treino).

Apache-2.0, como o tiny-voca. Ver `LICENSE` e `NOTICE`.

## A 1.1

A 1.1 treinou com 13 582 frases do Common Voice filtradas para o uso europeu,
ditas pelo Sopro em duas vozes (27 163 clipes, 22,8 h): 104 000 passos de raiz
(52,6 h) e uma afinação de 16 000 passos depois de medir o *e* e o *o* tónicos
de 514 palavras como abertos ou fechados no áudio (8,1 h). Os scripts estão em
`pt-pt/` (`scripts/gerar.py`, `treinar-v1.sh`, `afinar-v2.sh`,
`continuar-v2.sh`, `config-v1.json`).
