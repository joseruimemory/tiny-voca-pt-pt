# tiny-voca PT-PT 2.1

2.0 with corrected pronunciation, a clearer female voice and pronuncia-pt
0.4.5. Same architecture and training data; 2.0 and 1.1 stay available.

## Pronunciation

657 of the 38,490 training sentences and 7 of the 330 leaderboard and test
sentences read differently from 2.0.

- **«molho» (sauce) is «môlho».** The teacher read it open whatever the accent
  (closed in 1 of 36 readings written «molho», 5 of 36 written «môlho»);
  written «moulho» it read it closed in 32 of 36. 569 new clips of 133
  sentences, spoken that way by the same teacher and voices and measured one
  by one, trained only the phoneme, stress and voice embeddings, the encoder
  and the duration predictor for 1,000 steps, with the loss counted on the
  word «molho» only and the model held to 2.0 everywhere else. In sentences
  that were not trained on: closed in 30 of 32 readings (2.0: 0 of 32), the
  bundle and the verb still open in 14 of 14 (a phone recogniser); 9 of 9 in
  each voice in an independent check with its own sentences and a formant
  measure (2.0: 0 of 9).
- **«pôr de molho» (to soak) is closed,** as in the Priberam and Wiktionary
  dictionaries (pôr, deixar, ficar, estar or ter de molho): closed in 4 of 4
  test readings in each voice, with only the new phonemes (open in 4 of 4
  before). «molho» is the verb after a subject or an adverb («eu sempre molho o
  pão») and before an object; «molho de X» is the sauce when X goes into a sauce
  («molho de amendoim») and the bundle when it is tied in bundles («um molho de
  salsa», «de chaves»).
- **Plurals and feminines with the open vowel.** Adjectives in -oso open the
  vowel in the plural and in the feminine («famosos», «famosa», «gostosas»; the
  singular «famoso» stays closed), the grammar rule, except the nouns «esposa»
  and «raposa» and their plurals, which the Priberam dictionary gives closed.
  27 other plurals that Priberam gives only open, with a closed singular, are
  read open: «poços», «caroços», «ossos», «jogos», «povos», «fornos»,
  «impostos», «destroços», «reforços» and others. «almoços», with both readings
  in Priberam, is not changed. With only the new phonemes the model says these
  plurals open in 10 of 10 test readings in each voice («fornos» was the only
  one it said closed before), and the -oso adjectives open, with the singular «vaidoso» and the noun «esposa»
  closed, in 6 of 6, as it already did.
- **Verbs in -olher and olhar, and words in -ola and -ole.** The open stressed
  *o* of the present forms of *-olher* verbs («escolhe», «escolhes», «recolhe»,
  «acolhe», «encolhe», «colhem»; «escolho» and the subjunctive «escolha» stay
  closed), of *olhar* and *molhar* («olhas», «olham», «olhe», «eu olho para o
  mar», «a chuva molha», «não molhes»), and of words in *-ola*, *-ole* and
  *-olhe* («mola», «cola», «sola», «camisola», «mole», «gole», «engole»; not
  when a written accent puts the stress elsewhere, as in «sêmola» or
  «pérola»), except «cebola», «ampola», «rola» (the bird) and «controle» as a
  noun, which the Priberam dictionary gives closed; «controle» is the verb,
  open, after a subject, a pronoun or «que» («que ele controle»). With only the
  new phonemes, the model says these words as the rules ask in 23 of 24 test
  readings (female) and 24 of 24 (male): 19 corrected words and 5 that must
  stay closed, in new sentences, with the same formant measure; with the old
  phonemes, 17 and 19. The one miss is one of the five that did not change
  («escolha», on the boundary of the measure).

## A clearer female voice

- **A wave head for the female voice F07,** the network and recipe of the male
  voice's head in 2.0 (1,428,612 parameters, trained 4,000 steps with the rest
  of the model frozen; it corrects the vocoder's waveform in the STFT domain and
  keeps the oscillator's pitch). The native listener confirmed by ear on 30
  November 2026 that the female voice's metallic buzz is gone. The step was
  chosen by the question rise, not by the loss: at every saved step from 1,000
  to 5,000 the female voice rises in 32 of 32 yes/no test questions (median 5.0
  to 5.2 semitones; 2.0: 5.2).

## Size and speed

4,532,875 parameters plus a wave head of 1,428,612 per voice (7.4M in all); the
checkpoint grows from 23.9 to 29.6 MB and the ONNX file from 35.6 to 41.3 MB.
On four CPU threads (Apple M4 Pro), in PyTorch, on 249 sentences, the female
voice runs 82 times faster than real time (108 in 2.0) and the male voice 77
(77); in ONNX Runtime (Python, CPU, 157 sentences per voice) both run about 148
times faster than real time in 2.0 and in 2.1.

## Measurement

Word error rate (%), lower is better; Qwen3-ASR-1.7B with the code of the
Open TTS Leaderboard, run locally (nothing submitted), and Apple's speech
recognition (macOS 26.2, pt-PT) on 149 sentences from Portugal.

| Voice | Leaderboard average | European test, Qwen3-ASR | European test, Apple |
|---|---:|---:|---:|
| 2.0 F07 | 2.75 | 3.39 | 1.57 |
| 2.1 F07 | 2.65 | 3.39 | 1.62 |
| 2.0 M02 | 2.40 | 3.19 | 1.72 |
| 2.1 M02 | 2.20 | 2.93 | 1.67 |

The 2.1 leaderboard and Qwen3-ASR columns were measured end to end, both voices, with pronuncia-pt 0.4.5 as released, in an independent check. One word in the European test is about 0.05 (the female voice has one more in
2.1 with Apple's recogniser); two neighbouring steps of the same fine-tune
differed by about 0.1 in the leaderboard average. The male voice rises in 26 of
32 test questions (2.0: 25); on 12 other new questions of the independent
check, 9 (2.0: 10).

## In the browser

The demo runs the 2.1 ONNX model with ONNX Runtime Web, now 1.31.1 (it was
1.20.1); the export keeps the two wave heads as a bank from which the voice picks
its own. In headless Chrome on a Mac mini M4 Pro, the demo's worker gives the
same clips as the same worker run in node with the model in ONNX Runtime for
Python (112 of 112 the same length; the median clip within 0.13 % of the peak; the
worst, a male yes/no question whose ending is reinforced, within 16.6 %, the same
with 1.20.1), and generates about 16 times faster than real time with either
version (four alternated runs each: 15.6 to 16.0 with 1.31.1, 15.8 to 16.3 with
1.20.1). The demo's own
worker, run in node with the ONNX model behind a bridge and the noise of the
PyTorch run, gives the same audio as PyTorch in 112 of 112 test clips, to
within 5.9 % of the peak in the worst one (residual −37.5 dB), as the Python
ONNX check.

## Known limitations

- «controle» as a noun (Brazilian; in Portugal «controlo») and «rola» (the
  bird) come out open, although the phonemes ask for the closed vowel: the model
  learned them so from the teacher (measured for «controle»: open in 4 of 4 noun
  readings in each voice, as in 2.0).
- «acordos» comes out open although the phoneme is closed, and the subjunctive
  of *coser* («que ele descosa», «recosa») gets the open vowel of the -oso
  adjectives by mistake.
- Plurals that Priberam gives open but that are not in the list stay closed
  («socorros», «tremoços», «miolos», «despojos»); the model says «socorros»,
  «miolos» and «despojos» closed.
- «a seca» (drought) is said «sêca», the Lisbon norm.
- The speech it learned from is synthetic; pronunciation comes from rules.
