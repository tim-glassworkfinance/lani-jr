"""Make any missing clips with Azure Speech. Reads the key from AZURE_SPEECH_KEY and never prints it."""
import os, sys, time, urllib.error, urllib.request
from xml.sax.saxutils import escape
from common import CLIPS, VOICE, clip, lines


def speak(url, key, zh):
    text = zh if zh[-1] in "。？！.?!" else zh + ("？" if zh[-1] == "吗" else "。")
    ssml = (f'<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="zh-CN">'
            f'<voice name="{VOICE["voice"]}"><prosody rate="{VOICE["speed"]}">{escape(text)}</prosody></voice></speak>')
    req = urllib.request.Request(url, ssml.encode(), {
        "Ocp-Apim-Subscription-Key": key, "User-Agent": "lani-jr",
        "Content-Type": "application/ssml+xml", "X-Microsoft-OutputFormat": "riff-24khz-16bit-mono-pcm"})
    for wait in (5, 15, 30, 60, None):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                audio = r.read()
            if audio[:4] != b"RIFF":
                sys.exit(f"Azure didn't send audio for {zh}")
            return audio
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and wait:
                time.sleep(wait)
                continue
            sys.exit("Azure refused the key." if e.code in (401, 403) else f"Azure error {e.code} for {zh}")


def main():
    todo = [z for z in lines() if not clip(z).exists()]
    print(f"{len(todo)} clips to make")
    if not todo:
        return
    key = os.environ.get("AZURE_SPEECH_KEY", "").strip()
    if not key:
        sys.exit("AZURE_SPEECH_KEY isn't set. Add it under Settings > Secrets and variables > Actions.")
    url = os.environ.get("LANI_TEST_URL") or f'https://{VOICE["region"]}.tts.speech.microsoft.com/cognitiveservices/v1'
    CLIPS.mkdir(exist_ok=True)
    for z in todo:
        print(z, flush=True)
        audio = speak(url, key, z)
        tmp = clip(z).with_suffix(".part")
        tmp.write_bytes(audio)
        tmp.replace(clip(z))
        time.sleep(float(os.environ.get("LANI_TEST_GAP", 3.2)))  # free plan speed limit


if __name__ == "__main__":
    main()
