"""Build the listening page into site/ from the lessons and clips. Needs ffmpeg."""
import base64, json, shutil, subprocess
from common import ROOT, clip, lessons

SITE = ROOT / "site"
sound, index = [], {}


def row(r):
    z = r["zh"]
    if z not in index:
        mp3 = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(clip(z)), "-ac", "1", "-b:a", "40k", "-f", "mp3", "-"],
                             check=True, capture_output=True).stdout
        index[z] = len(sound)
        sound.append(base64.b64encode(mp3).decode())
    return [z, r["pinyin"], r["en"], 2 if r.get("kind") == "sentence" else 0, index[z]]


packs, stories = [], {}
for n, p in enumerate(lessons(), 1):
    packs.append([p["name"], p["moment"], [row(r) for r in p["items"]]])
    if s := p.get("story"):
        stories[n] = [s["name"], [row(r) for r in s["lines"]], [[row(q["ask"]), row(q["answer"])] for q in s["questions"]]]
SITE.mkdir(exist_ok=True)
dump = lambda x: json.dumps(x, ensure_ascii=False)
(SITE / "words.js").write_text("const PACKS=[\n" + ",\n".join(map(dump, packs)) + "];\nconst STORIES=" + dump(stories) + ";\n", "utf-8")
(SITE / "audio.js").write_text("const AUDIO=" + json.dumps(sound) + ";\n")
shutil.copy(ROOT / "page/index.html", SITE / "index.html")
print(len(sound), "clips on the page")
