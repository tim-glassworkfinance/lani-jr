"""Grade clips that have no grade yet: two models check the words, a third checks the tones.

A pass is a good sign, not proof. In a test on 27 words with deliberately wrong tones,
the tone check caught about 6 in 10. Exits with an error if any
Mandarin clip fails. English clips that look off are only listed, since short words are often misheard.
"""
import difflib, json, os, pathlib, re, subprocess, sys, unicodedata
import librosa, numpy as np, sherpa_onnx as so, soundfile as sf
from pypinyin import Style, lazy_pinyin
from common import CLIPS, clip, english, lines

MODELS = pathlib.Path(os.environ.get("LANI_MODELS", pathlib.Path.home() / ".cache/lani-models"))
BASE = "https://github.com/k2-fsa/sherpa-onnx/releases/download/"
SETS = {"sense": "asr-models/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17",
        "para": "asr-models/sherpa-onnx-paraformer-zh-2024-03-09",
        "tone": "kws-models/sherpa-onnx-kws-zipformer-wenetspeech-3.3M-2024-01-01"}
MARKS = {"\u0304": "1", "\u0301": "2", "\u030c": "3", "\u0300": "4"}


def fetch(name):
    d = MODELS / name
    if not (d / "tokens.txt").exists():
        d.mkdir(parents=True, exist_ok=True)
        print("downloading", name, flush=True)
        subprocess.run(f'curl -sSfL "{BASE}{SETS[name]}.tar.bz2" | tar xj -C "{d}" --strip-components=1',
                       shell=True, check=True, executable="/bin/bash")
    return str(d)


def load():
    a, p, t = (fetch(n) for n in ("sense", "para", "tone"))
    part = lambda n: f"{t}/{n}-epoch-12-avg-2-chunk-16-left-64.onnx"
    return (so.OfflineRecognizer.from_sense_voice(model=f"{a}/model.int8.onnx", tokens=f"{a}/tokens.txt", language="zh"),
            so.OfflineRecognizer.from_sense_voice(model=f"{a}/model.int8.onnx", tokens=f"{a}/tokens.txt", language="en"),
            so.OfflineRecognizer.from_paraformer(paraformer=f"{p}/model.int8.onnx", tokens=f"{p}/tokens.txt"),
            so.OnlineRecognizer.from_transducer(tokens=f"{t}/tokens.txt", encoder=part("encoder"), decoder=part("decoder"),
                                                joiner=part("joiner"), decoding_method="modified_beam_search"))


def hanzi(t):
    return re.sub(r"[^\u4e00-\u9fff]", "", t)


def sounds(t):
    return lazy_pinyin(hanzi(t), style=Style.TONE3)


def digits(t):
    return "".join(MARKS[c] for c in unicodedata.normalize("NFD", t) if c in MARKS)


def hear(rec, y):
    st = rec.create_stream()
    st.accept_waveform(16000, np.concatenate([np.zeros(8000, "f"), y, np.zeros(8000, "f")]))
    rec.decode_stream(st)
    return st.result.text


def hear_tones(rec, y):
    st = rec.create_stream()
    st.accept_waveform(16000, np.concatenate([np.zeros(6400, "f"), y, np.zeros(16000, "f")]))
    st.input_finished()
    while rec.is_ready(st):
        rec.decode_stream(st)
    return digits("".join(rec.tokens(st)))


def main():
    book = CLIPS / "grades.json"
    old = json.loads(book.read_text("utf-8")) if book.exists() else {}
    files = {clip(z).name: z for z in lines() if clip(z).exists()}
    missing = [z for z in lines() if not clip(z).exists()]
    grades = {f: old[f] for f in files if f in old}
    todo = [f for f in files if f not in grades]
    if todo:
        one, one_en, two, tone = load()
    for f in todo:
        z = files[f]
        x, sr = sf.read(CLIPS / f, dtype="float32")
        x, _ = librosa.effects.trim(x, top_db=38)
        y = librosa.resample(x / max(np.abs(x).max(), 1e-6) * .85, orig_sr=sr, target_sr=16000).astype("f")
        if z in english():  # words only, and names are often misheard, so close is good enough
            heard, plain = hear(one_en, y), lambda t: re.sub(r"[^a-z ]", "", t.lower())
            grades[f] = {"line": z, "ok": difflib.SequenceMatcher(None, plain(heard), plain(z)).ratio() > .75, "heard_en": heard}
            continue
        a, b, got = hear(one, y), hear(two, y), hear_tones(tone, y)
        want = digits("".join(lazy_pinyin(hanzi(z), style=Style.TONE)))
        words = (sounds(a) == sounds(z)) + (sounds(b) == sounds(z))
        grades[f] = {"zh": z, "words": words, "tones": got == want, "ok": words == 2 and got == want}
        if not grades[f]["ok"]:
            grades[f] |= {"heard": [hanzi(a), hanzi(b)], "tones_wanted": want, "tones_heard": got}
    book.write_text(json.dumps(grades, ensure_ascii=False, indent=1) + "\n", "utf-8")
    bad = [g for g in grades.values() if not g["ok"] and not g.get("accepted")]
    out = [f"{len(grades) - len(bad)} of {len(grades)} clips passed. {len(missing)} still to be made."]
    out += [f'- {g["zh"]}: heard {" / ".join(g["heard"])}, tones {g["tones_heard"]} (wanted {g["tones_wanted"]})' for g in bad if "zh" in g]
    out += [f'- {g["line"]}: heard {g["heard_en"]}' for g in bad if "line" in g]
    print("\n".join(out))
    if s := os.environ.get("GITHUB_STEP_SUMMARY"):
        open(s, "a").write("\n".join(out) + "\n")
    sys.exit(any("zh" in g for g in bad))


if __name__ == "__main__":
    main()
