"""Korean voice lab. Only the optional model commands import third-party packages."""
import argparse
import json
from pathlib import Path
import re
import sys
import unicodedata
import wave

AUDIO = Path(__file__).resolve().parent / "audio"
REQUEST = "배송비 테스트 결과를 알려 주세요."


def normalize(text):
    return re.sub(r"[\s.?!,]", "", unicodedata.normalize("NFC", text))


def edits(reference, observed):
    """Levenshtein distance over the NFC characters of these short samples."""
    row = list(range(len(observed) + 1))
    for i, a in enumerate(reference, start=1):
        previous, row = row, [i]
        for j, b in enumerate(observed, start=1):
            row.append(min(row[-1] + 1, previous[j] + 1, previous[j - 1] + (a != b)))
    return row[-1]


def compare(text, reference=REQUEST):
    ref, hyp = normalize(reference), normalize(text)
    if not ref:
        raise ValueError("The reference must contain at least one character.")
    n = edits(ref, hyp)
    print(f"reference={reference}")
    print(f"transcript={text}")
    print(f"exact={text == reference} normalized={ref == hyp}")
    print(f"edits={n} chars={len(ref)} CER={n / len(ref):.1%}")


def duration(path):
    with wave.open(str(path), "rb") as wav:
        return wav.getnframes() / wav.getframerate()


def answer(text):
    """Run only the fixed temporary workshop. Never execute transcribed text."""
    if normalize(text) != normalize(REQUEST):
        return "다시 말씀해 주세요."
    from agent import run
    from challenge import make_policy
    from workshop import ISSUES, Workshop

    with Workshop(ISSUES["shipping"], approved=True) as repo:
        events, status = run(repo, make_policy(repo.issue.symbol), limit=5)
        if status == "verified":
            suite = events[-1].result["review"]
            if suite["passed"] == suite["total"] == 3:
                return "배송비 테스트 세 건을 모두 통과했습니다."
    return "배송비 테스트 결과를 다시 확인해 주세요."


def transcribe(path, model_dir=None):
    from faster_whisper import WhisperModel

    model = WhisperModel(str(model_dir or "base"), device="cpu", compute_type="int8",
                         cpu_threads=4, local_files_only=bool(model_dir))
    segments, _ = model.transcribe(str(path), language="ko", beam_size=5,
                                   condition_on_previous_text=False)
    return "".join(s.text for s in segments).strip()


def synthesize(text, path, voice, speed, model_dir=None):
    if path.suffix.lower() != ".wav" or path.exists():
        raise ValueError("Choose a new .wav output path.")
    import numpy as np
    from supertonic import TTS

    tts = TTS(model="supertonic-3", model_dir=model_dir, auto_download=not model_dir,
              intra_op_num_threads=4, inter_op_num_threads=1)
    style = tts.get_voice_style(voice_name=voice)
    np.random.seed(42)
    samples, _ = tts.synthesize(text, voice_style=style, lang="ko", total_steps=8, speed=speed)
    pcm = (np.clip(samples.reshape(-1), -1, 1) * 32767).round().astype("<i2")
    with path.open("xb") as out, wave.open(out, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(tts.sample_rate)
        wav.writeframes(pcm.tobytes())
    print(f"{path.name} speed={speed:.2f} seconds={duration(path):.3f}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    actions = p.add_subparsers(dest="action", required=True)
    actions.add_parser("check-stt")
    actions.add_parser("check-tts")
    actions.add_parser("check-echo")
    actions.add_parser("report")
    stt = actions.add_parser("stt")
    stt.add_argument("--input", type=Path, default=AUDIO / "request.wav")
    stt.add_argument("--reference", help="Optional reference transcript for your own recording")
    stt.add_argument("--model-dir", type=Path)
    tts = actions.add_parser("tts")
    tts.add_argument("--text")
    tts.add_argument("--voice", choices=["F1", "M1"], default="M1")
    tts.add_argument("--speed", type=float, default=1.0)
    tts.add_argument("--output", type=Path, required=True)
    tts.add_argument("--model-dir", type=Path)
    talk = actions.add_parser("talk")
    talk.add_argument("--input", type=Path, default=AUDIO / "request.wav")
    talk.add_argument("--output", type=Path, required=True)
    talk.add_argument("--stt-dir", type=Path)
    talk.add_argument("--tts-dir", type=Path)
    args = p.parse_args()
    if args.action == "stt":
        text = transcribe(args.input, args.model_dir)
        if args.reference is not None:
            compare(text, args.reference)
        elif args.input == AUDIO / "request.wav":
            compare(text)
        else:
            print("transcript=" + text)
    elif args.action == "tts":
        synthesize(args.text or answer(REQUEST), args.output, args.voice, args.speed, args.model_dir)
    elif args.action == "talk":
        heard = transcribe(args.input, args.stt_dir)
        reply = answer(heard)
        print(f"heard={heard}\nreply={reply}")
        synthesize(reply, args.output, "M1", 1.0, args.tts_dir)
    else:
        data = json.loads((AUDIO / "record.json").read_text(encoding="utf-8"))
        if args.action == "check-stt":
            print(f"request.wav seconds={duration(AUDIO / 'request.wav'):.3f}")
            compare(data["transcript"])
        elif args.action == "check-tts":
            a, b = duration(AUDIO / "answer.wav"), duration(AUDIO / "fast.wav")
            print(f"answer.wav speed=1.00 seconds={a:.3f}")
            print(f"fast.wav speed=1.20 seconds={b:.3f}")
            print(f"shorter={a - b:.3f}s ({1 - b / a:.1%})")
        elif args.action == "check-echo":
            for name, text in data["read_back"].items():
                print(name)
                compare(text, data["reply"])
        else:
            print("reply=" + answer(data["transcript"]))
            print("other=" + answer("주문을 취소해 주세요."))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()
