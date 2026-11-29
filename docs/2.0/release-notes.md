# tiny-voca PT-PT 2.0

A new European Portuguese model, trained from scratch on a new corpus, with two
new voices. Version 1.1 stays available.

## The model

- **Two new voices,** F07 (female) and M02 (male), chosen by ear by a native
  speaker from 22 designed ones, in place of 1.1's F3 and M1. Trained 120,000
  steps from scratch on 38,490 sentences written in Portugal, then tuned 5,000
  more steps with more weight on the critics that tell real speech from
  synthetic.
- **A male voice without the metallic sound.** The male voice has a small
  neural wave head (1.4M parameters, trained with the rest of the model
  frozen) that corrects the vocoder's waveform in the STFT domain and keeps
  the oscillator's pitch. The native listener who chose the voices: «o metálico
  desapareceu praticamente, vamos dizer 90%» (the metallic sound is
  practically gone, say 90 %). The female voice has no wave head.
- **Yes/no questions rise at the end,** as in European Portuguese, drawn at
  synthesis time; questions with a question word stay falling. For the male
  voice, a question ending that would come out whispered gets its voicing
  reinforced, never louder than the rest of the sentence, and its pitch is
  smoothed from frame to frame. Of 32 test questions, the measure finds seven
  that do not rise by 2 semitones; the listener heard those seven and found
  them fine.
- **Size and speed:** 4.5M parameters, plus 1.4M in the male voice's wave head;
  24 MB. On four CPU threads (Apple M4 Pro), 107 times faster than real time
  for the female voice and 76 for the male voice.

## Pronunciation (pronuncia-pt 0.4.3)

- The 1990 spelling read as in Portugal: «fatura», «arquiteto» and «direção»
  with the open vowel the silent consonant used to give; the *c* and *p* still
  pronounced in Portugal («secção», «opção», «adepto») are spoken.
- Homographs from context: «sede», «leste», «seca», «molho», and new in
  0.4.3 «colher» (spoon, open / to pick, closed), «gosto», «almoço» and
  «acordo» (closed nouns, open verbs in the first person).
- Numbers keep the vowel of their base («nóvecentos»); «amanhã» with the open
  first *a*, the Lisbon norm.

## Data

- The published dataset: 15,714 sentences with their clips in both voices
  (28,650 clips, 23.97 hours), in the format tiny-voca itself reads; only text
  that may be redistributed: Common Voice, public domain gardening booklets,
  the 600 sentences written for the project and, with his permission, 4,724
  of the 7,297 sentences from the author's blogs (CC BY 4.0). The others were
  left out by an automatic sweep (715) and by a conservative semantic privacy
  review, two independent readers per block (1,858 more: other people, the
  author's home and work, politics and religion, health, feelings). 4,440 of
  the published blog sentences have clips. There is no test split: the 149 test sentences come from texts
  that cannot be redistributed.

## Measurement

Word error rate, lower is better; measured locally with the Open TTS
Leaderboard code (Qwen3-ASR) and, on 149 sentences from Portugal, also with
Apple's on-device speech recognition.

| Voice | Leaderboard average | European test, Qwen3-ASR | European test, Apple |
|---|---:|---:|---:|
| 1.1 F3 | 2.30 | 2.82 | 1.67 |
| 1.1 M1 | 2.63 | 2.66 | 1.88 |
| 2.0 F07 | 2.75 | 3.39 | 1.57 |
| 2.0 M02 | 2.40 | 3.19 | 1.72 |

On the leaderboard's own numbers, the female voice trails 1.1 F3; its
Portuguese sets are mostly Brazilian text. On sentences from Portugal, with
Apple's recogniser, 2.0 is slightly ahead of 1.1.

## In the browser

The demo runs the ONNX model (35.6 MB, wave head inside) with ONNX Runtime
Web, and pronuncia-pt, the question rise and the reinforcement in JavaScript.
It gives the same phonemes as the Python package (13,657 of 13,657 texts) and
the same audio to within 0.05 to 0.10 % of the peak on the median clip.

## Known limitations

- «molho» (sauce) comes out open, «mòlho», as the teacher says it; two attempts
  to fix it (a fine-tune on another teacher's recordings, and the training
  labels corrected to what the teacher said) did not close it without making
  something else worse.
- «a seca» (drought) is «sêca», the Lisbon norm; the north says «séca».
- The speech it learned from is synthetic: it has the teacher's accent and some
  of its mistakes. Pronunciation comes from rules, so foreign names and
  abbreviations can come out wrong.
