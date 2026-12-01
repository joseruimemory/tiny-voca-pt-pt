# tiny-voca PT-PT 2.1.1

1 de Dezembro de 2026. A 2.1 com três correcções de pronúncia, e uma versão mini com metade do tamanho.

## Pronúncia: pronuncia-pt 0.4.6

- O «de molho» (pôr de molho) é sempre fechado, «môlho», também quando se lhe segue outro «de»: «pôr o bacalhau de molho de véspera» caía na regra do «molho de X» (o feixe, «mólho»). O molho de ervas continua aberto («um molho de coentros»).
- O «padeiro» e a «padaria» guardam o «a» aberto da crase, «pàdeiro» e «pàdaria»; as regras reduziam-no.
- Mudam 17 das 38 490 frases do treino, todas com «padeiro» ou «padaria».
- O pronuncia.js dá os mesmos fonemas que o Python em 13 683 de 13 683 textos de teste; passam os 30 testes do pronuncia-pt, com casos novos para o «molho» e o «padeiro».

## A versão mini

O `tiny-voca-pt-pt-2.1.1-mini.pt` guarda cada peso em 16 bits em vez de 32: 14,9 MB em vez de 29,6. Os pesos são lidos de volta a 32 bits, por isso corre com o mesmo código. É uma alternativa para quando falta espaço, e não uma sucessora. Medido em 5 frases (3 da F07, 2 da M02, com a mesma semente) contra a versão inteira:

- tom: diferença mediana de 0 meios-tons, percentil 95 de 0,1 a 0,3;
- vozeamento: igual em 97 a 99,5 % das tramas;
- espectro: 0,2 a 0,7 dB de diferença em média;
- de ouvido: em pares às cegas, dois ouvintes apontaram a mini 7 vezes em 9, o que o acaso dá em cerca de 9 % das vezes; às vezes ouve-se uma diferença pequena.
