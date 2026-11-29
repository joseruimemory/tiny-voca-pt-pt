---
license: apache-2.0
language:
- pt
pipeline_tag: text-to-speech
datasets:
- joserui/tiny-voca-pt-pt-data
tags:
- text-to-speech
- portuguese
- european-portuguese
- pt-pt
thumbnail: https://huggingface.co/joserui/tiny-voca-pt-pt/resolve/main/cartao.png
---
# tiny-voca PT-PT 2.0

A small European Portuguese text-to-speech model with two invented voices,
F07 (female, husky) and M02 (male, deep and slow). The model, waveform
generator included, has 4.5M parameters (4,532,875), the same architecture as
version 1.1 and as [tiny-voca](https://huggingface.co/n4ze3m/tiny-voca) by
Muhammed Nazeem; the male voice adds a small neural wave head of 1.4M
parameters (1,428,612) after the waveform generator, which removes most of its
metallic sound. Version 2.0 was trained from scratch on a new corpus: 38,490
sentences written in Portugal, about three times the text of 1.1, spoken by a
teacher chosen by ear by a native speaker. On four CPU threads (Apple M4 Pro,
249 sentences) the female voice runs 107 times faster than real time, about as
1.1 does, and the male voice, with its wave head, 76 times.

Um modelo pequeno de texto para voz em português europeu, com duas vozes
inventadas. Leia-me em português no [GitHub](https://github.com/joseruimemory/tiny-voca-pt-pt/blob/main/LEIA-ME.md).

| Voice | Sample |
|---|---|
| F07 | <audio controls src="https://huggingface.co/joserui/tiny-voca-pt-pt/resolve/main/samples/F07-1-jardim.wav"></audio> |
| M02 | <audio controls src="https://huggingface.co/joserui/tiny-voca-pt-pt/resolve/main/samples/M02-1-jardim.wav"></audio> |

More samples in `samples/` (numbers, a question, a long sentence; the texts are in
`samples/textos.txt`, the same as for 1.1).

| | |
|---|---|
| Parameters | 4,532,875; plus 1,428,612 in the male voice's wave head |
| Voices | F07, M02 (European Portuguese, Lisbon norm) |
| Output | 24 kHz mono |
| Input | Text, converted to phonemes with pronuncia-pt 0.4.3 (in the code repository) |
| Pretrained weights in the model | None |
| Licence | Apache-2.0 (the pronunciation tables derived from the Natura dictionaries: MPL 1.1) |

## What is new in 2.0

- **Reads the 1990 spelling as it is said in Portugal.** «fatura», «arquiteto»
  and «direção» get the open vowel the silent consonant used to give; the
  *c* and *p* that are still pronounced in Portugal («secção», «opção»,
  «adepto») are spoken; Brazilian spellings such as «seção» are read the
  Portuguese way.
- **Homographs read from context:** «sede» (thirst / headquarters), «leste»
  (you read / east), «seca», «molho», and since pronuncia-pt 0.4.3 «colher»
  (spoon, open / to pick, closed), «gosto», «almoço» and «acordo» (closed
  nouns, open verbs in the first person: «o gosto», «eu gosto»). See
  Limitations for «molho».
- **Numbers** keep the vowel of their base: «novecentos» is «nóvecentos».
- **Yes/no questions rise at the end**, as in European Portuguese, drawn on
  the predicted pitch at synthesis time (`question_rise=True`, the default;
  `--no-question-rise` turns it off). Questions with a question word stay
  falling. For the male voice, when the last syllable of a question would
  come out whispered and the rise would be lost, the voicing of that ending is
  reinforced; the rest of the audio is left exactly as it was. The male voice's predicted pitch is also smoothed
  from frame to frame before the oscillator, within each voiced run, which a
  native listener heard as less fluttery.
- **A male voice without the metallic sound.** The pulse-train vocoder gave the
  male voice a metallic edge that no acoustic measure separated from the
  teacher. Two changes remove it: the whole model was tuned 5,000 more steps
  with more weight on the critics that tell real speech from synthetic (and on
  the spectral loss), and the male voice gained a small neural wave head that
  corrects the vocoder's waveform in the STFT domain (per bin and frame, a gain,
  a phase rotation and an added spectrum, from four ConvNeXt blocks over the
  log magnitude and the decoder's acoustic frames), trained 5,000 steps with the
  rest of the model frozen. Its output layer starts at zero, so the untrained
  head is the identity, and the pitch stays the oscillator's: the question rise
  and the smoothed pitch pass through it. The native listener who chose the
  voices: «o metálico desapareceu praticamente, vamos dizer 90%» (the metallic
  sound is practically gone, say 90 %). Trained longer, the head learns from the
  teacher, who never rises in questions, to lower the harmonics at the end of
  sentences, and the questions stop rising; hence the early step. The female
  voice has no wave head and is unchanged by it.
- **New voices**, chosen by ear by a native speaker from 22 designed ones.
- **The browser demo speaks like the Python package,** question rise,
  reinforcement and wave head included: the ONNX export takes the rise and the
  reinforcement as inputs and contains the wave head, and the demo computes the
  rest as the package does. Its output matches the PyTorch output to within
  0.05 % (female) and 0.10 % (male) of the peak on the median clip, 3 % on the
  worst one, the difference coming from the oscillator phase, kept in 32-bit
  floats for the browser. The ONNX file is 35.6 MB.

## Use

```bash
git clone https://github.com/joseruimemory/tiny-voca-pt-pt.git && cd tiny-voca-pt-pt
pip install -e . -e ./pronuncia-pt-0.4
hf download joserui/tiny-voca-pt-pt tiny-voca-pt-pt-2.0.pt --local-dir weights
TINY_VOCA_FRONTEND=pt python -m tiny_voca.infer --checkpoint weights/tiny-voca-pt-pt-2.0.pt \
  --voice M02 --text "Olá! Isto é o tiny-voca 2.0 em português europeu." --output ola.wav
```

The ONNX export for the browser is `onnx/tiny-voca-pt-pt-2.0.onnx`, with its
settings in `onnx/tiny-voca-pt-pt-2.0.json`.

Version 1.1 stays available: its files (`tiny-voca-pt-pt.pt`, `config.json`,
`onnx/model.onnx`, and the `F3` and `M1` samples) are still in this repository,
and exactly as published at revision `9d547821151d1f009eada6f49b5be73af77ae245`
(`hf download joserui/tiny-voca-pt-pt --revision 9d547821151d1f009eada6f49b5be73af77ae245 --local-dir weights-1.1`).
It needs its own pronunciation package (`pronuncia-pt/`, voices `F3` and
`M1`) and, as 2.0, `TINY_VOCA_FRONTEND=pt` set before Python starts (without
it, the command looks for another front end and stops): each checkpoint checks
the pronunciation it was made for.

## Training data

- **Text:** 38,490 sentences from Portugal, 406,091 words: news (one sentence
  per article), Common Voice with a stricter filter against Brazilian forms,
  the author's own blogs (with permission), Ciberdúvidas da Língua Portuguesa,
  non-fiction books, theses, Portuguese novels (for character names), public
  domain gardening booklets, and 600 sentences written by hand (questions,
  numbers, the hard words, Portuguese names and places). No real person's
  name, no quotes, no addresses. The dataset publishes only the text that may
  be redistributed (Common Voice, the public domain booklets, the sentences
  written for the project and, with his permission, the author's blog sentences
  after an automatic sweep and a semantic privacy review: 15,714 sentences,
  23.97 hours); the other sources are
  described there without their text.
- **Teacher:** Qwen3-TTS 12Hz 1.7B Base (`mlx-community/Qwen3-TTS-12Hz-1.7B-Base-bf16`),
  in in-context mode with a reference clip per voice, chosen by ear by a native
  speaker over Sopro, Chatterbox, Kokoro and Piper.
- **Voices:** designed from text descriptions with Qwen3-TTS VoiceDesign, then
  given a Lisbon accent through a bridge clip; not the voice of any real person.
- **Speech:** 76,980 clips, 74.39 hours, generated on three Macs, bit-identical
  across machines. After alignment and the quality filters, 65,986 clips
  (65.04 hours) were used for training.
- **Corrections measured on the audio before training:** help spellings for the
  teacher where it misread (silent consonants, «lêste», «sêca»), the European
  yes/no question rise added to the teacher's questions, a pause at commas,
  and filters for «vezinhos» and for [ʃ] before a vowel.

## Training

One Mac mini M4 Pro, 64 GB, PyTorch MPS. 120,000 steps from scratch, adversarial
training from step 8,000 (the 1.0 recipe), 60.46 hours, paused once by hand.
Validation at step 120,000: mel 0.395, pitch error 1.04 semitones, voicing
accuracy 96.7 %, pause accuracy 97.9 %. Then 5,000 steps of tuning on the
same data (step 125,000), with the adversarial term at 1.2 instead of 0.7 of the
reconstruction gradient and the multi-resolution STFT loss at 3 instead of 2,
2.7 hours. The male voice's wave head: 5,000 steps on the male clips only, the
rest of the model frozen, the same spectral losses and the already-trained
critics, 2.4 hours on a second Mac mini.

## Evaluation

Measured locally with the code of the
[Open TTS Leaderboard](https://huggingface.co/spaces/hf-audio/open_tts_leaderboard)
(word error rate with Qwen3-ASR-1.7B, lower is better). Nothing was submitted.

| Model, voice | MiniMax pt | ZTTS2 pt | Average | European test (149 sentences), Qwen3-ASR | European test, Apple speech recognition |
|---|---:|---:|---:|---:|---:|
| 1.1, F3 | 1.76 | 2.84 | **2.30** | 2.82 | 1.67 |
| 1.1, M1 | 1.71 | 3.56 | 2.63 | 2.66 | 1.88 |
| 2.0, F07 | 2.00 | 3.51 | 2.75 | 3.39 | **1.57** |
| 2.0, M02 (with its wave head) | 1.71 | 3.09 | **2.40** | 3.19 | 1.72 |
| Teacher (Qwen3-TTS), F07 | | | | 4.02 | 2.04 |
| Teacher (Qwen3-TTS), M02 | | | | 3.24 | 1.67 |

- **On the leaderboard's own numbers, the 2.0 female voice trails 1.1 F3**
  (2.75 against 2.30); the male voice is better than 1.1 M1 (2.40 against
  2.63). The leaderboard's Portuguese sets are mostly Brazilian text,
  and its recogniser hears mostly Brazilian Portuguese: the more Lisbon-like a
  voice, the more it errs (the teacher's own recordings of the European test
  score 4.02 with it).
- **On 149 sentences from Portugal, with Apple's on-device speech recognition**
  (macOS 26.2, requested as pt-PT; Apple has a single Portuguese model, which
  gave identical transcripts when requested as pt-BR), 2.0 is slightly ahead of
  1.1: 1.57 and 1.72 % against 1.67 and 1.88, two or three words out of about
  1,915. This holds only for this second recogniser, not for the leaderboard's.

## Limitations

- **«molho» (sauce) comes out as «mólho» (bundle).** The phonemes ask for the
  closed vowel, but the teacher says it open in both meanings, even with a help
  spelling, and the model learned what it heard. Two attempts to close it, a
  fine-tune on another teacher's recordings and the training labels corrected
  to what the teacher said, did not do it without making something else worse.
- **«a seca» (drought) is said «sêca»,** the Lisbon norm; in the north of
  Portugal it is «séca».
- **By the measure (a rise of 2 semitones or more), the male voice does not
  rise in 7 of 32 yes/no test questions;** the native listener heard all seven
  and found them fine («Estão as 7 bem!»). It pulls «novecentos» slightly
  towards «nuvecentos».
- The speech it learned from is synthetic, so it has the teacher's accent and
  some of its mistakes. Pronunciation comes from rules: unusual words, foreign
  names and abbreviations can come out wrong. Two voices only; no voice cloning.

Please do not use it to pass as a real person.

## Credits

tiny-voca by Muhammed Nazeem; Qwen3-TTS by the Qwen team; Chatterbox (as a
bridge for the voices); Common Voice by Mozilla; the Natura dictionaries
(José João de Almeida, Universidade do Minho) for the spelling tables;
`facebook/wav2vec2-lv-60-espeak-cv-ft` for alignment during training.

```bibtex
@software{nazeem2026tinyvoca,
  author = {Nazeem, Muhammed},
  title  = {tiny-voca: a 4.5M-parameter two-voice English text-to-speech model},
  year   = {2026},
  url    = {https://huggingface.co/n4ze3m/tiny-voca}
}
```
