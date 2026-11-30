# tiny-voca PT-PT 2.1

A 2.0 com a pronúncia corrigida, uma voz feminina mais limpa e o pronuncia-pt 0.4.5. A mesma arquitectura e os mesmos dados de treino; a 2.0 e a 1.1 continuam disponíveis.

## A pronúncia

Mudam 657 das 38 490 frases do treino e 7 das 330 do leaderboard e do teste, contra a 2.0.

- **O «molho» de comer é «môlho».** O professor lia-o aberto fosse qual fosse o acento (fechado em 1 de 36 leituras escrito «molho», em 5 de 36 escrito «môlho»); escrito «moulho», leu-o fechado em 32 de 36. 569 clipes novos de 133 frases, ditos assim pelo mesmo professor com as mesmas vozes e medidos um a um, treinaram só as incrustações (dos fonemas, do acento e da voz), o codificador e o preditor das durações, durante 1 000 passos, com a perda contada só na palavra «molho» e o modelo preso à 2.0 em tudo o resto. Em frases que não serviram para treinar: fechado em 30 de 32 leituras (na 2.0, 0 de 32), e o feixe e o verbo abertos em 14 de 14 (medido com um reconhecedor de fonemas); 9 de 9 em cada voz numa verificação independente, com frases suas e uma medida pelos formantes (na 2.0, 0 de 9).
- **O «pôr de molho» também é fechado,** como no Priberam e no Wiktionary (pôr, deixar, ficar, estar ou ter de molho): fechado em 4 de 4 leituras de prova em cada voz, só com os fonemas novos (antes, aberto em 4 de 4). «molho» é o verbo depois de um sujeito ou de um advérbio («eu sempre molho o pão») e antes de um complemento; «molho de X» é o de comer quando X entra num molho («molho de amendoim») e o feixe quando é coisa que se ata em molho («um molho de salsa», «de chaves»).
- **Os plurais e os femininos de vogal aberta.** Os adjectivos em -oso abrem a vogal no plural e no feminino («famosos», «famosa», «gostosas»; o singular «famoso» fica fechado), a regra da gramática, fora os nomes «esposa» e «raposa» e os plurais deles, que o Priberam dá fechados. Mais 27 plurais que o Priberam dá só abertos, de singular fechado, lêem-se abertos: «poços», «caroços», «ossos», «jogos», «povos», «fornos», «impostos», «destroços», «reforços» e outros. «almoços», com as duas leituras no Priberam, não muda. Só com os fonemas novos, o modelo diz estes plurais abertos em 10 de 10 leituras de prova em cada voz («fornos» era o único que dizia fechado), e os adjectivos em -oso abertos, com o singular «vaidoso» e o nome «esposa» fechados, em 6 de 6, como já dizia.
- **Os verbos em -olher e olhar, e as palavras em -ola e -ole.** O «o» tónico aberto das formas do presente dos verbos em -olher («escolhe», «escolhes», «recolhe», «acolhe», «encolhe», «colhem»; «escolho» e o conjuntivo «escolha» ficam fechados), de olhar e de molhar («olhas», «olham», «olhe», «eu olho para o mar», «a chuva molha», «não molhes»), e das palavras em -ola, -ole e -olhe («mola», «cola», «sola», «camisola», «mole», «gole», «engole»; não quando um acento gráfico põe a tónica noutro sítio, como em «sêmola» ou «pérola»), fora «cebola», «ampola», «rola» (a ave) e o nome «controle», que o Priberam dá fechados; «controle» é o verbo, aberto, depois de um sujeito, de um pronome ou de «que» («que ele controle»). Só com os fonemas novos, o modelo diz estas palavras como as regras pedem em 23 de 24 leituras de prova (voz feminina) e em 24 de 24 (masculina), 19 palavras corrigidas e 5 que têm de ficar fechadas, em frases novas e com a mesma medida pelos formantes; com os fonemas antigos, 17 e 19. A única falha é uma das cinco que não mudaram («escolha», no limite da medida).

## Uma voz feminina mais limpa

- **Uma cabeça de onda na voz feminina F07,** a rede e a receita da cabeça da voz masculina da 2.0 (1 428 612 parâmetros, 4 000 passos de treino com o resto do modelo congelado; corrige a onda do sintetizador no domínio da STFT e mantém o tom do oscilador). O falante nativo confirmou de ouvido, a 30 de Novembro de 2026, que o zumbido metálico da voz feminina desapareceu. O passo escolheu-se pela subida das perguntas, e não pela perda: em todas as cópias guardadas, de 1 000 a 5 000 passos, a voz feminina sobe em 32 de 32 perguntas de sim ou não (mediana de 5,0 a 5,2 meios-tons; na 2.0, 5,2).

## Tamanho e velocidade

4 532 875 parâmetros, mais uma cabeça de onda de 1 428 612 por voz (7,4 M ao todo); o checkpoint passa de 23,9 para 29,6 MB e o ONNX de 35,6 para 41,3 MB. Em quatro fios de CPU (Apple M4 Pro), em PyTorch e em 249 frases, a voz feminina fala 82 vezes mais depressa do que o tempo real (108 na 2.0) e a masculina 77 (77); no ONNX Runtime (Python, CPU, 157 frases por voz), as duas falam cerca de 148 vezes mais depressa do que o tempo real, na 2.0 e na 2.1.

## A medição

Taxa de erro de palavras (%), menos é melhor: o Qwen3-ASR-1.7B com o código do Open TTS Leaderboard, corrido aqui (nada foi submetido), e o reconhecimento de fala da Apple (macOS 26.2, pt-PT) nas 149 frases de Portugal.

| Voz | Média do leaderboard | Teste europeu, Qwen3-ASR | Teste europeu, Apple |
|---|---:|---:|---:|
| 2.0 F07 | 2,75 | 3,39 | 1,57 |
| 2.1 F07 | 2,65 | 3,39 | 1,62 |
| 2.0 M02 | 2,40 | 3,19 | 1,72 |
| 2.1 M02 | 2,20 | 2,93 | 1,67 |

As colunas do leaderboard e do Qwen3-ASR da 2.1 foram medidas de ponta a ponta, nas duas vozes, com o pronuncia-pt 0.4.5 como sai, numa verificação independente. No teste europeu, uma palavra vale cerca de 0,05 (a voz feminina tem mais uma na 2.1 com o juiz da Apple); dois passos vizinhos do mesmo afinamento diferiram cerca de 0,1 na média do leaderboard. A voz masculina sobe em 26 de 32 perguntas de prova (na 2.0, 25); em 12 outras perguntas novas da verificação independente, em 9 (na 2.0, 10).

## No navegador

A demonstração corre o ONNX da 2.1 com o ONNX Runtime Web, agora o 1.31.1 (era o 1.20.1); o export guarda as duas cabeças de onda num banco, de onde a voz tira a sua. No Chrome sem janela, num Mac mini M4 Pro, o worker da demonstração dá os mesmos clipes que o mesmo worker corrido no node com o modelo no ONNX Runtime do Python (112 de 112 do mesmo tamanho; o clipe mediano a 0,13 % do pico; o pior, uma pergunta da voz masculina com o fim reforçado, a 16,6 %, igual com o 1.20.1), e gera cerca de 16 vezes mais depressa do que o tempo real com qualquer das versões (quatro corridas alternadas de cada: 15,6 a 16,0 com o 1.31.1, 15,8 a 16,3 com o 1.20.1). O próprio worker da demonstração, corrido no node com o ONNX por uma ponte e o ruído da corrida em PyTorch, dá o mesmo som que o PyTorch em 112 de 112 clipes de prova, a 5,9 % do pico no pior (resíduo de −37,5 dB), como a prova do ONNX em Python.

## Limitações conhecidas

- O nome «controle» (do Brasil; em Portugal é «controlo») e a «rola» (a ave) saem abertos, apesar do fonema fechado: o modelo aprendeu-os assim com o professor (medido no «controle»: aberto nas 4 leituras do nome em cada voz, como na 2.0).
- «acordos» sai aberto, apesar do fonema fechado, e o conjuntivo de coser («que ele descosa», «recosa») apanha por engano a vogal aberta dos adjectivos em -oso.
- Os plurais que o Priberam dá abertos mas que não estão na lista ficam fechados («socorros», «tremoços», «miolos», «despojos»); o modelo diz «socorros», «miolos» e «despojos» fechados.
- «a seca» diz-se «sêca», a norma de Lisboa.
- A fala de onde aprendeu é sintética; a pronúncia vem de regras.
