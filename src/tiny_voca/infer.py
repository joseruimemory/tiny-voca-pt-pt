import argparse
import os
from pathlib import Path
import re
import torch
from .config import CHECKPOINT_FORMAT, Config
from .model import TinyVoca, UtteranceTooLong
from .config import Config
from .text import FRONTEND_VARIABLE, FRONTENDS, NothingToPronounce, frontend, frontend_fingerprint, phonemize, set_frontend

# The loudest sample of the audio that ``speak_text`` and the command return.
PEAK = 0.99
# Said when no sentence of a text could be read. The browser demo says the same.
ENGLISH_ONLY = "tiny-voca only reads English for now"
_SPACE = re.compile("[\\s" + chr(0xFEFF) + "]+")    # JavaScript's \s, which the demo uses, takes U+FEFF too
_SENTENCE_END = re.compile(r"""(?:(?<=[.!?…])|(?<=[.!?…]["')\]]))\s+(?=["'(\[]?[A-Z0-9])""")
_NOT_AN_END = re.compile(r"(?:\b(?:mr|mrs|ms|dr|prof|sr|jr|st|vs|etc|no|inc|ltd|co|e\.g|i\.e|a\.m|p\.m)|\b[A-Z])\.$",
                         re.IGNORECASE | re.ASCII)
_CLAUSE_END = re.compile(r"(?<=[,;:—])\s+")
_TEXT_END = re.compile("[\\s" + chr(0xFEFF) + "]+$")
_CLOSING = "\"'”’)]»"                               # these may stand after the last mark: She said "go!"
# European Portuguese questions that do not rise at the end (25 Nov 2026; the
# same test as ``sim_nao`` in v3/gerar/ajustar.py, which chose the training
# clips that got the rise): a question word at the head, after a comma or at
# the end ("é o quê?"), and alternatives with "ou".
_QU = r"(quem|onde|aonde|donde|como|quando|porqu[eê]|por\s+qu[eê]|qual|quais|quant[oa]s?|o\s+qu[eê]|qu[eê])"
_MARCA = r"(e|mas|então|afinal|ora|bem|enfim|agora|pois|olha|olhe|diz-me|diga-me)"
_PREP = r"((a|de|para|por|em|com|até|desde|sobre|contra|entre|sem)\s+)?"
_WH_HEAD = re.compile(rf"^\W*({_MARCA}\b[\s,]*)*{_PREP}{_QU}\b", re.I)
_WH_AFTER_COMMA = re.compile(r"[,;:–—-]\s*(e\s+|mas\s+)?(quem|onde|aonde|como|quando|porqu[eê]|por\s+qu[eê]|qual|quais|"
                             r"quant[oa]s?|o\s+qu[eê])\b", re.I)
_WH_END = re.compile(r"\b(qu[eê]|porqu[eê]|quem|onde|quando|como|quant[oa]s?|qual|quais)\s*\?$", re.I)
_ALTERNATIVE = re.compile(r"\bou\b", re.I)


def load_model(path, device="cpu", check_frontend=True):
    """``check_frontend=False`` lets a checkpoint speak tokens of the other
    front end (same inventory, slightly different conventions): for listening
    tests of the new phonemizer before the model is retrained on it."""
    state = torch.load(path, map_location="cpu", weights_only=True)
    if state.get("format_version") != CHECKPOINT_FORMAT:
        raise ValueError("unsupported checkpoint format: byte-token checkpoints (format 2-3) cannot be used with this code")
    if check_frontend and state["frontend"]["fingerprint"] != frontend_fingerprint():
        raise ValueError("checkpoint was trained with a different phoneme inventory/front end")
    model = TinyVoca(Config.from_dict(state["config"]))
    model.load_state_dict(state["model"], strict=True)
    # 2.0 checkpoints carry one head ("wave_head"); 2.1 one per voice ("wave_heads")
    for entry in state.get("wave_heads") or ([state["wave_head"]] if state.get("wave_head") else []):
        model.attach_wave_head(entry)
    return model.to(device).eval()


def match_frontend(path):
    """Select the front end the checkpoint was trained with."""
    wanted = torch.load(path, map_location="cpu", weights_only=True)["frontend"]["fingerprint"]
    for name in FRONTENDS:
        try:
            set_frontend(name)   # o inventário português fica fixo no import: os outros recusam-se, e passa-se ao seguinte
        except ValueError:
            continue
        try:
            if frontend_fingerprint() == wanted:
                return name
        except ImportError:
            continue
    set_frontend(FRONTENDS[0])
    return None


def sentences(text):
    """The sentences of ``text``, without a break after a title or an initial
    or inside a number. The browser demo splits the same way
    (``web/public/worker.js``); keep the two alike."""
    parts, current = [], ""
    for piece in _SENTENCE_END.split(_SPACE.sub(" ", text).strip()):
        current = f"{current} {piece}" if current else piece
        if not _NOT_AN_END.search(current):
            parts.append(current)
            current = ""
    if current:
        parts.append(current)
    return [part for part in parts if any(char.isalnum() for char in part)]


def finished(text):
    """``text`` with a full stop added when it ends without a mark. Before a
    final mark the voice lengthens the last syllable and lets the sound fall;
    without one the audio breaks off. A face or another sign after the last
    word is no mark ("see you :)"), a comma or a colon is one. The browser
    demo does the same (``web/public/worker.js``); keep the two alike."""
    body = _TEXT_END.sub("", text)
    if not body:
        return text
    last = _SPACE.split(body)[-1]
    if any(char.isalnum() for char in last):
        marked = last.rstrip(_CLOSING)[-1:] in tuple(".!?…,;:")
    else:
        marked = any(char in ".!?…" for char in last) or last in (",", ";", ":")
    return text if marked else body + "."


def yes_no_question(text):
    """True when a Portuguese sentence ends in a yes/no question, the only kind
    that rises at the end in European Portuguese. Left out, as in the training
    data: wh-questions, alternatives, more than one "?" and "?!"."""
    t = text.strip().rstrip(_CLOSING)
    if not t.endswith("?") or t.count("?") != 1 or "!" in t:
        return False
    last = re.split(r"(?<=[.…:;])\s+", t)[-1]
    return not (_WH_HEAD.search(last) or _WH_AFTER_COMMA.search(last) or _WH_END.search(last) or _ALTERNATIVE.search(last))


def shorter(text):
    """``text`` in smaller pieces: cut after commas and the like if it has
    any, else in two between words. ``[]`` for a single word."""
    pieces = _CLAUSE_END.split(text)
    if len(pieces) > 1:
        return pieces
    words = text.split(" ")
    if len(words) < 2:
        return []
    half = (len(words) + 1) // 2
    return [" ".join(words[:half]), " ".join(words[half:])]


def limit_peak(wave, peak=PEAK):
    """``wave`` scaled down as a whole when its loudest sample is above
    ``peak``; quieter audio is returned as it is. The model sometimes peaks
    above 1.0, and that clips when the audio is saved as 16-bit samples."""
    loudest = float(wave.abs().max()) if wave.numel() else 0.0
    return wave * (peak / loudest) if loudest > peak else wave


def _voice(model, phones, voice, speed, pitch_shift, seed, pitch_range, question_rise=False):
    """Phonemes -> (float waveform tensor, details): one call of the model."""
    device = next(model.parameters()).device
    tokens = torch.tensor([phones.ids], device=device)
    stress = torch.tensor([phones.stress], device=device)
    speaker = torch.tensor([model.config.speakers.index(voice)], device=device)
    audio, lengths, details = model.synthesize(tokens, stress, torch.tensor([len(phones)], device=device), speaker, speed, pitch_shift, seed, pitch_range,
                                              question_rise=question_rise)
    if not torch.isfinite(audio).all():
        raise RuntimeError("model produced non-finite audio")
    return audio[0, :int(lengths[0])].cpu(), details


def speak(model, text, voice, speed=1.0, pitch_shift=0.0, seed=0, pitch_range=1.0, question_rise=True):
    """One utterance: text -> (float waveform tensor, phonemized text, details).
    ``question_rise``: as in ``speak_text``.
    Same front end as training. The audio is the model's output as it is and
    can peak above 1.0 (see ``limit_peak``). ``speak_text`` reads text of any
    length."""
    phones = phonemize(text)
    if len(phones) > model.config.max_tokens:
        raise ValueError("text is too long for one utterance; speak_text splits it into sentences")
    rise = question_rise and frontend() == "pt" and yes_no_question(text)
    wave, details = _voice(model, phones, voice, speed, pitch_shift, seed, pitch_range, rise)
    return wave, phones, details


def speak_text(model, text, voice, speed=1.0, pitch_shift=0.0, seed=0, pitch_range=1.0, peak=PEAK, question_rise=True):
    """Text of any length -> (float waveform tensor, phonemized utterances).

    The text is read sentence by sentence and the audio is joined. A text that
    ends without a mark gets a full stop (``finished``). A sentence
    too long for one call of the model (``max_tokens`` phonemes or
    ``max_frames`` frames) is cut after commas, then between words. A sentence
    with nothing to pronounce (another script, a face, signs only) is skipped;
    when no sentence could be read, ``NothingToPronounce`` says so. The audio
    is scaled down as a whole when it peaks above ``peak``, so that it can be
    saved as 16-bit samples without clipping; ``peak=None`` returns the
    model's output as it is. With the Portuguese front end, ``question_rise``
    gives a yes/no question (``yes_no_question``) the European Portuguese rise
    at its end, drawn on the predicted pitch (``TinyVoca.question_rise``); a
    sentence cut into pieces rises only in its last one. ``False`` speaks the
    contour as the model predicts it."""
    limit = model.config.max_tokens - 12
    waves, spoken = [], []

    def read(piece, rise):
        try:
            phones = phonemize(piece)
        except NothingToPronounce:
            return
        if len(phones) <= limit:
            try:
                wave, _ = _voice(model, phones, voice, speed, pitch_shift, seed + len(waves), pitch_range, rise)
            except UtteranceTooLong:
                pass
            else:
                waves.append(wave)
                spoken.append(phones)
                return
        pieces = shorter(piece)
        if not pieces:
            raise ValueError(f"one word is too long to speak: {piece[:40]!r}")
        for index, part in enumerate(pieces):
            read(part, rise and index == len(pieces) - 1)

    for sentence in sentences(finished(text)):
        read(sentence, question_rise and frontend() == "pt" and yes_no_question(sentence))
    if not waves:
        raise NothingToPronounce(f"nothing in the text could be read: {ENGLISH_ONLY}")
    wave = torch.cat(waves)
    return (wave if peak is None else limit_peak(wave, peak)), spoken


def main():
    parser = argparse.ArgumentParser(description="Generate speech from a trained tiny-voca inference checkpoint")
    parser.add_argument("--checkpoint", type=Path, required=True)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--text", help="Text of any length; it is read sentence by sentence")
    source.add_argument("--text-file", type=Path, help="Read the text from a file (UTF-8)")
    # The voices are the checkpoint's (F3 and M1 in 1.1, F07 and M02 in 2.0), checked once it is loaded.
    parser.add_argument("--voice", help="Voice name from the checkpoint (default: its first voice)")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--speed", type=float, default=1)
    parser.add_argument("--pitch-shift", type=float, default=0, help="Added to log F0 (0.058 is about one semitone)")
    parser.add_argument("--pitch-range", type=float, default=1, help="Scale pitch movement around the utterance mean (1 = as predicted)")
    parser.add_argument("--no-question-rise", action="store_true",
                        help="Portuguese: keep the predicted contour at the end of yes/no questions (no added rise)")
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--frontend", choices=FRONTENDS, help="Phonemizer (default: TINY_VOCA_FRONTEND, else the one the checkpoint was trained with)")
    parser.add_argument("--allow-frontend-mismatch", action="store_true",
                        help="Speak although the checkpoint was trained on the other front end's tokens")
    args = parser.parse_args()
    import soundfile as sf
    if args.frontend:
        set_frontend(args.frontend)
    elif FRONTEND_VARIABLE not in os.environ:
        match_frontend(args.checkpoint)
    model = load_model(args.checkpoint, args.device, check_frontend=not args.allow_frontend_mismatch)
    voices = model.config.speakers
    if args.voice is None:
        args.voice = voices[0]
    elif args.voice not in voices:
        parser.error(f"argument --voice: {args.voice!r} is not a voice of this checkpoint (choose from {', '.join(voices)})")
    text = args.text if args.text is not None else args.text_file.read_text(encoding="utf-8")
    try:
        raw, spoken = speak_text(model, text, args.voice, args.speed, args.pitch_shift, pitch_range=args.pitch_range, peak=None,
                                 question_rise=not args.no_question_rise)
    except NothingToPronounce:
        parser.exit(1, f"{ENGLISH_ONLY}. Nothing in the text could be read, so no file was written.\n")
    wave = limit_peak(raw)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    # Float samples, never above PEAK: a later conversion to 16-bit does not clip.
    sf.write(args.output, wave.numpy(), model.config.sample_rate, subtype="FLOAT")
    for phones in spoken:
        print(" ".join(phones.symbols))
    loudest = float(raw.abs().max())
    scaled = f", scaled down to {PEAK}" if wave is not raw else ""
    print(f"Saved {len(wave)/model.config.sample_rate:.2f}s in {len(spoken)} utterance{'s' if len(spoken) != 1 else ''}; peak={loudest:.4f}{scaled}")


if __name__ == "__main__":
    main()
