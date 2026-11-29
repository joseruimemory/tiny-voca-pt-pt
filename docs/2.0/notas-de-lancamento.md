# tiny-voca PT-PT 2.0

Um modelo novo de português europeu, treinado de raiz com um corpus novo, com
duas vozes novas. A 1.1 continua disponível.

## O modelo

- **Duas vozes novas,** a F07 (feminina) e o M02 (masculina), escolhidas de
  ouvido por um falante nativo entre 22 desenhadas, no lugar da F3 e do M1 da
  1.1. Treinadas 120 000 passos de raiz com 38 490 frases escritas em
  Portugal, e afinadas mais 5 000 com mais peso nos críticos que distinguem a
  voz verdadeira da sintética.
- **Uma voz masculina sem o metálico.** A voz masculina tem uma cabeça de onda
  neuronal pequena (1,4 milhões de parâmetros, treinada com o resto do modelo
  congelado) que corrige a onda do sintetizador no domínio da STFT e mantém o
  tom do oscilador. O ouvinte nativo que escolheu as vozes: «o metálico
  desapareceu praticamente, vamos dizer 90%». A voz feminina não tem cabeça.
- **As perguntas de sim ou não sobem no fim,** como em português europeu,
  desenhadas no momento de falar; as perguntas com palavra interrogativa
  continuam a descer. Na voz masculina, o fim de uma pergunta que sairia
  sussurrado leva a voz reforçada, nunca mais forte do que o resto da frase, e
  o tom é suavizado de quadro a quadro. Das 32 perguntas da prova, a medida dá
  sete que não sobem 2 meios-tons; o ouvinte ouviu essas sete: «Estão as 7
  bem!».
- **Tamanho e velocidade:** 4,5 milhões de parâmetros, mais 1,4 milhões na
  cabeça de onda da voz masculina; 24 MB. Em quatro núcleos de CPU (Apple M4
  Pro), 107 vezes mais depressa do que o tempo real na voz feminina e 76 na
  masculina.

## A pronúncia (pronuncia-pt 0.4.3)

- A grafia do Acordo lida como em Portugal: «fatura», «arquiteto» e «direção»
  com a vogal aberta que a muda dava; o *c* e o *p* que ainda se dizem em
  Portugal («secção», «opção», «adepto») ditos.
- Homógrafos pelo contexto: «sede», «leste», «seca», «molho» e, novos na
  0.4.3, «colher» (aberta no nome, fechada no verbo), «gosto», «almoço» e
  «acordo» (fechados nos nomes, abertos no verbo na 1.ª pessoa).
- Os números com a vogal da base («nóvecentos»); «amanhã» com o primeiro *a*
  aberto, a norma de Lisboa.

## Os dados

- O conjunto publicado: 15 714 frases com os clipes nas duas vozes (28 650
  clipes, 23,97 horas), no formato que o próprio tiny-voca lê; só o texto que
  se pode redistribuir: o Common Voice, os livretos de horticultura de domínio
  público, as 600 frases escritas para o projecto e, com a autorização dele,
  4 724 das 7 297 frases dos blogues do autor (CC BY 4.0). As outras saíram
  numa varredura automática (715) e numa revisão semântica de privacidade
  conservadora, com dois leitores independentes por bloco (mais 1 858: outras
  pessoas, a casa e o trabalho do autor, política e religião, saúde,
  sentimentos). 4 440 das frases dos blogues publicadas têm clipes. Não há parte de teste: as 149 frases de teste vêm
  de textos que não se podem redistribuir.

## A medição

Taxa de erro de palavras, menos é melhor; medida localmente com o código do
Open TTS Leaderboard (Qwen3-ASR) e, em 149 frases de Portugal, também com o
reconhecimento de fala da Apple, no próprio Mac.

| Voz | Média do leaderboard | Teste europeu, Qwen3-ASR | Teste europeu, Apple |
|---|---:|---:|---:|
| 1.1 F3 | 2,30 | 2,82 | 1,67 |
| 1.1 M1 | 2,63 | 2,66 | 1,88 |
| 2.0 F07 | 2,75 | 3,39 | 1,57 |
| 2.0 M02 | 2,40 | 3,19 | 1,72 |

Nos números do próprio leaderboard, a voz feminina fica atrás da F3 da 1.1;
os conjuntos portugueses dele são sobretudo texto do Brasil. Em frases de
Portugal, com o reconhecedor da Apple, a 2.0 fica ligeiramente à frente da 1.1.

## No navegador

A demonstração corre o modelo em ONNX (35,6 MB, com a cabeça de onda lá
dentro) no ONNX Runtime Web, e o pronuncia-pt, a subida e o reforço em
JavaScript. Dá os mesmos fonemas que o pacote Python (13 657 de 13 657 textos)
e o mesmo som, a 0,05 a 0,10 % do pico no clipe mediano.

## Limitações conhecidas

- O «molho» de tomate sai aberto, «mòlho», como o professor o diz; duas
  tentativas de o corrigir (um afinamento com as gravações de outro professor,
  e as etiquetas do treino corrigidas para o que o professor disse) não o
  fecharam sem piorar outra coisa.
- «a seca» diz-se «sêca», a norma de Lisboa; no Norte diz-se «séca».
- A fala com que aprendeu é sintética: tem o sotaque do professor e alguns dos
  erros dele. A pronúncia vem de regras, por isso nomes estrangeiros e
  abreviaturas podem sair mal.
