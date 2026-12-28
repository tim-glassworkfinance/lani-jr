# Lani Jr.

A talking capybara that lives in a bathtub on a round screen and teaches Mandarin.

He runs on a Waveshare ESP32-S3-Touch-AMOLED-1.75C. Everything he needs for a lesson is stored on the device.

## What's here

| Folder | What it holds |
|---|---|
| `content/` | The lessons (`lessons.json`), his first hello (`hello.json`), his daily routine (`daily-life.json`) and which voice to use (`voice.json`) |
| `clips/` | One recording per word or sentence, plus `grades.json` |
| `tools/` | Make clips, grade them, build the listening page |
| `page/` | The listening page |

Device software comes next.

## Adding lessons

1. Edit `content/lessons.json` and push to `main`.
2. GitHub makes the missing clips with Azure Speech, grades them and saves them here.
3. If a clip fails, the run turns red and lists it.

This needs one repository secret, `AZURE_SPEECH_KEY`, under Settings > Secrets and variables > Actions. The region is in `content/voice.json`.

## About the grades

Two speech models check the words and a third checks the tones. A pass is a good sign, not proof: in a test with 27 deliberately wrong tones, the tone check caught about 6 in 10.

If you listen to a failed clip and it's fine, add `"accepted": true` to its entry in `clips/grades.json`.
