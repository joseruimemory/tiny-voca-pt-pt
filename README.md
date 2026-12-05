# tiny-voca PT-PT

A small European Portuguese text-to-speech model, built on
[tiny-voca](https://github.com/n4ze3m/tiny-voca) by Muhammed Nazeem. Two
invented voices, F07 (female) and M02 (male), 4.5M parameters including the
waveform generator, plus a 1.4M-parameter wave head for each voice (7.4M in
all); 29.6 MB, 24 kHz. On four CPU threads (Apple M4 Pro) the female voice
runs 82 times faster than real time and the male voice 77 times.

[Try it in your browser](https://joseruimemory.github.io/tiny-voca-pt-pt/) · [Weights and samples on Hugging Face](https://huggingface.co/joserui/tiny-voca-pt-pt) · [Leia-me em português](LEIA-ME.md)

## Versions

| Version | What it is | Voices | Pronunciation |
|---|---|---|---|
| 1.0 | trained from scratch, 104,000 steps | F3, M1 | pronuncia-pt 0.1 |
| 1.1 | 1.0 fine-tuned 16,000 steps with measured open and closed vowels | F3, M1 | pronuncia-pt 0.2.0 (`pronuncia-pt/`) |
| 2.0 | a new model, trained from scratch on a new corpus, 120,000 steps, tuned 5,000 more; a wave head for the male voice | F07, M02 | pronuncia-pt 0.4.3 (the v2.0 release) |
| 2.1 | 2.0 fine-tuned 1,000 steps for «molho»; a wave head for the female voice too | F07, M02 | pronuncia-pt 0.4.5 (the v2.1 release) |
| **2.1.1** | 2.1 with pronuncia-pt 0.4.6; also as **2.1.1 mini**, the same weights stored in 16 bits (14.9 MB instead of 29.6) | **F07, M02** | **pronuncia-pt 0.4.6** (`pronuncia-pt-0.4/`) |

A fine-tune raises the minor number; a new model raises the major one. Each
checkpoint checks that it is used with the pronunciation it was made for.

## What is new in 2.1.1

- **Pronunciation, pronuncia-pt 0.4.6.** «de molho» is always «môlho», also
  when another «de» follows («pôr o bacalhau de molho de véspera»); «padeiro»
  and «padaria» keep the open «a» of their crasis («pàdeiro», «pàdaria»).
  17 of the 38,490 training sentences read differently, all with «padeiro» or
  «padaria».
- **A mini version.** `tiny-voca-pt-pt-2.1.1-mini.pt` stores the same weights
  as 16-bit floats: 14.9 MB instead of 29.6, read back into 32 bits, on the same
  code. It is an alternative for tight space, not a successor: on 5 sentences
  the pitch is the same and the mel spectrum differs by 0.2 to 0.7 dB on
  average, but in blind pairs listeners picked the mini 7 times in 9 (chance
  gives that about 9 % of the time), so a small difference can sometimes be
  heard.

## What is new in 2.1

- **Corrected pronunciation.** «molho» (sauce) is said «môlho»: the teacher
  read it open, and a 1,000-step fine-tune on 569 clips spoken with the help
  spelling «moulho» closes it in 30 of 32 readings of sentences that were not
  trained on (2.0: 0 of 32). pronuncia-pt 0.4.5 also closes «pôr de molho»,
  opens the plural and the feminine of adjectives in -oso («famosos»,
  «famosa») and 27 other plurals that the Priberam dictionary gives open
  («poços», «ossos», «jogos»…), and the open *o* of the present of *-olher*
  verbs and *olhar*, and of words in *-ola* and *-ole* («escolhe», «olhas»,
  «mola», «mole»). 657 of the 38,490 training sentences read differently from
  2.0.
- **A clearer female voice:** a wave head for it too, the same network and
  recipe as the male voice's; the native listener confirmed by ear that its
  metallic buzz is gone. It still rises in all 32 yes/no test questions.
- **Both voices in the browser demo,** each through its own head, with ONNX
  Runtime Web 1.31.1.

The measurements are in the [release notes](docs/2.1/release-notes.md) and
the [model card](https://huggingface.co/joserui/tiny-voca-pt-pt).

## What 2.0 brought

- **A new corpus:** 38,490 sentences written in Portugal (news, Common Voice,
  the author's blogs, Ciberdúvidas, books and novels, public domain gardening
  booklets, and 600 sentences written for the hard cases), about three times
  the text of 1.1.
- **A new teacher, chosen by ear by a native speaker:** Qwen3-TTS 1.7B Base,
  in in-context mode, over Sopro (the 1.1 teacher), Chatterbox, Kokoro and Piper.
- **New voices,** F07 and M02, chosen by ear from 22 designed ones.
- **The 1990 spelling read as in Portugal:** «fatura», «arquiteto» and
  «direção» get the open vowel the silent consonant used to give; the *c* and
  *p* still pronounced in Portugal («secção», «opção», «adepto») are spoken;
  Brazilian spellings such as «seção» are read the Portuguese way.
- **Homographs from context:** «sede», «leste», «seca», «molho», «colher»,
  «gosto», «almoço», «acordo»; numbers that keep the vowel of their base
  («novecentos»); «amanhã» with the open first *a*.
- **Yes/no questions rise at the end,** as in European Portuguese, drawn on
  the predicted pitch at synthesis time (`--no-question-rise` turns it off);
  questions with a question word stay falling. For the male voice, when the
  last syllable of a question would come out whispered, its voicing is
  reinforced, never louder than the rest of the sentence. The male voice's predicted pitch is also smoothed
  from frame to frame before the oscillator, within each voiced run.
- **A male voice without the metallic sound:** the model tuned 5,000 more steps
  with more weight on the critics, and a small neural wave head for the male
  voice (1.4M parameters, trained with the rest frozen) that corrects the
  vocoder's waveform in the STFT domain and keeps the oscillator's pitch. The
  native listener who chose the voices: «o metálico desapareceu praticamente,
  vamos dizer 90%» (practically gone, say 90 %).
- **The browser demo speaks like the package,** rise, reinforcement and wave
  head included.

## Install and run

```bash
git clone https://github.com/joseruimemory/tiny-voca-pt-pt.git
cd tiny-voca-pt-pt
pip install torch --index-url https://download.pytorch.org/whl/cpu   # Linux without an NVIDIA card: skips ~3 GB of CUDA libraries
pip install -e . -e ./pronuncia-pt-0.4
pip install huggingface-hub          # provides the `hf` command
hf download joserui/tiny-voca-pt-pt tiny-voca-pt-pt-2.1.1.pt --local-dir weights
export TINY_VOCA_FRONTEND=pt          # before Python starts: the inventory is fixed at import
python -m tiny_voca.infer --checkpoint weights/tiny-voca-pt-pt-2.1.1.pt \
  --voice F07 --text "Bom dia. Já regaste as couves?" --output bom-dia.wav
```

Voices: `F07`, `M02`. Options as in tiny-voca: `--speed`, `--pitch-shift`,
`--pitch-range`, `--text-file`, and `--no-question-rise`.

For 2.1, check out the `v2.1` tag and use `tiny-voca-pt-pt-2.1.pt`; for 2.0,
the `v2.0` tag and `tiny-voca-pt-pt-2.0.pt`: each checkpoint checks the
pronunciation it was made for, and refuses another. For 1.1, install `./pronuncia-pt` instead and use its checkpoint
(`tiny-voca-pt-pt.pt`, as published at Hugging Face revision
`9d547821151d1f009eada6f49b5be73af77ae245`) with the voices `F3` and `M1`.

## Data and training

| | |
|---|---|
| Sentences | 38,490 from Portugal, 406,091 words |
| Speech | 76,980 clips, 74.39 h, generated on three Macs with Qwen3-TTS Base; 65,986 clips (65.04 h) kept after alignment and filters |
| Corrections on the data | help spellings for the teacher, the European question rise added by PSOLA, pauses at commas, filters for «vezinhos» and for [ʃ] before vowels |
| Training (2.0) | 120,000 steps from scratch, adversarial from step 8,000, 60.5 h on one Mac mini M4 Pro (64 GB), PyTorch MPS; then 5,000 steps of tuning (adversarial 1.2, STFT 3), and the male voice's wave head, 5,000 steps with the rest frozen |
| 2.1 | 569 clips of 133 sentences for «molho», spoken by the same teacher with the help spelling «moulho» (not in the published dataset); 1,000 steps of fine-tuning with only the phoneme, stress and voice embeddings, the encoder and the duration predictor learning; the female voice's wave head, 4,000 steps with the rest frozen |

The published dataset holds the part whose text may be redistributed (Common
Voice, the public domain booklets, the sentences written for the project and,
with his permission, the author's blog sentences): see its
[card](https://huggingface.co/datasets/joserui/tiny-voca-pt-pt-data). The
model architecture, losses and training code are tiny-voca's, unchanged
except for the phoneme inventory, plus the wave head (`src/tiny_voca/wave_head.py`).

## Evaluation

Word error rate, measured locally with the
[Open TTS Leaderboard](https://huggingface.co/spaces/hf-audio/open_tts_leaderboard)
code (lower is better):

| Model, voice | Leaderboard average (MiniMax, ZTTS2) | 149 European sentences, Qwen3-ASR | Same, Apple speech recognition |
|---|---:|---:|---:|
| 1.1, F3 | 2.30 | 2.82 | 1.67 |
| 1.1, M1 | 2.63 | 2.66 | 1.88 |
| 2.0, F07 | 2.75 | 3.39 | 1.57 |
| 2.0, M02 | 2.40 | 3.19 | 1.72 |
| **2.1, F07** | **2.65** | 3.39 | 1.62 |
| **2.1, M02** | **2.20** | 2.93 | 1.67 |

The 2.1 rows were measured end to end in an independent check. On the
leaderboard's own measure, the female voice of 2.0 and 2.1 trails 1.1 F3; its
Portuguese sets are mostly Brazilian text and its recogniser hears mostly
Brazilian Portuguese. On sentences from Portugal, with Apple's recogniser
(a single Portuguese model), 2.0 is slightly ahead of 1.1, by two or three
words out of about 1,915.

## Limitations

- «controle» as a noun (Brazilian; in Portugal «controlo») and «rola» (the
  bird) come out open although the phonemes ask for the closed vowel: the
  model learned them so from the teacher. «acordos» also comes out open
  although its phoneme is closed. The subjunctive of *coser*
  («que ele descosa», «recosa») gets the open vowel of the -oso adjectives by
  mistake.
- Plurals that Priberam gives open but that are not in the list stay closed
  («socorros», «tremoços», «miolos», «despojos»).
- «a seca» (drought) is said «sêca», the Lisbon norm.
- By the measure (2 semitones or more), the male voice does not rise in 6 of
  32 yes/no test questions; the native listener heard the seven of 2.0 and
  found them fine.
- The speech it learned from is synthetic, so it has the teacher's accent and
  some of its mistakes. Pronunciation comes from rules: unusual words, foreign
  names and abbreviations can come out wrong.

Please do not use the voices to pass as a real person.

## In the browser

[`docs/`](docs/) is the demo page, served by GitHub Pages: the model as ONNX
(exported with `--external-noise --rise-inputs`, the two wave heads inside it
as a bank from which the voice picks its own, 41.3 MB, run by ONNX Runtime Web
1.31.1),
pronuncia-pt in JavaScript (`docs/pronuncia.js`) and the question rise and
reinforcement in JavaScript (`docs/subida.js`). The JavaScript gives exactly
the phonemes of the Python package (`node docs/test/conferir.mjs`: 13,679
texts) and exactly the rise and reinforcement of the PyTorch model
(`docs/test/conferir_subida.mjs`).

## Credits and licence

- tiny-voca, by Muhammed Nazeem: the model, training code and recipe
  (Apache-2.0). Its original README is kept as `README.tiny-voca.md`.
- Qwen3-TTS Base and VoiceDesign, by the Qwen team (Apache-2.0): the speech of
  the 2.0 data and its two voices. Chatterbox, by Resemble AI (MIT): the bridge
  that gave the designed voices their Lisbon accent. Sopro, by Samuel Vitorino
  (Apache-2.0): the speech of the 1.1 data.
- Common Voice, Mozilla (CC0): part of the sentences.
- The Natura dictionaries (José João de Almeida, Universidade do Minho): the
  spelling tables of pronuncia-pt 0.4, published under MPL 1.1
  (`pronuncia-pt-0.4/LICENCA-TABELAS.md`).
- `facebook/wav2vec2-lv-60-espeak-cv-ft`: phoneme recognition for alignment
  (training only).

Apache-2.0, as tiny-voca. See `LICENSE` and `NOTICE`.

```bibtex
@software{nazeem2026tinyvoca,
  author = {Nazeem, Muhammed},
  title  = {tiny-voca: a 4.5M-parameter two-voice English text-to-speech model},
  year   = {2026},
  url    = {https://huggingface.co/n4ze3m/tiny-voca}
}
```

## 1.1

1.1 was trained on 13,582 Common Voice sentences filtered to European usage,
spoken by Sopro in two voices (27,163 clips, 22.8 h): 104,000 steps from
scratch (52.6 h) and a 16,000-step fine-tune after the stressed *e* and *o* of
514 words were measured as open or closed in the audio (8.1 h). Its scripts
are in `pt-pt/` (`scripts/gerar.py`, `treinar-v1.sh`, `afinar-v2.sh`,
`continuar-v2.sh`, `config-v1.json`).
