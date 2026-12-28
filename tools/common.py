"""Shared by the other tools: where things live and which lines need a clip."""
import hashlib, json, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
CLIPS = ROOT / "clips"
VOICE = json.loads((ROOT / "content/voice.json").read_text("utf-8"))


def lessons():
    return json.loads((ROOT / "content/lessons.json").read_text("utf-8"))["packs"]


def lines():
    """Every different line he says, in order: the lessons, then his first hello."""
    seen = {}
    for p in lessons():
        rows = list(p["items"])
        if s := p.get("story"):
            rows += s["lines"] + [r for q in s["questions"] for r in (q["ask"], q["answer"])]
        for r in rows:
            seen.setdefault(r["zh"], r)
    for scene in json.loads((ROOT / "content/hello.json").read_text("utf-8"))["scenes"]:
        for z in scene.get("zh", []):
            seen.setdefault(z, None)
    return list(seen) + english()


def english():
    """What he says in English: his first hello, and the meaning of each word and sentence as help."""
    hello = json.loads((ROOT / "content/hello.json").read_text("utf-8"))["scenes"]
    said = [t for scene in hello for t in scene.get("say", [])]
    return list(dict.fromkeys(said + [r["en"] for p in lessons() for r in p["items"]]))


def clip(zh):
    """The file name comes from the text, voice and speed, so changing any of them makes a new clip."""
    tag = f'{zh}|{VOICE["voice"]}|{VOICE["speed"]}'
    return CLIPS / (hashlib.sha256(tag.encode()).hexdigest()[:12] + ".wav")
