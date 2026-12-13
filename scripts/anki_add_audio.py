"""Attach locally generated sentence audio to the Polish notes and remove the online TTS from the card template.

1. adds fields ExampleAudio1-3 to the 'eggrolls' note type (if missing)
2. back template: speaker buttons play the stored file (data-audio) instead of the online TTS service
3. copies data/audio/polfreq_XXXX_exN.mp3 into Anki's media as _polfreq_XXXX_exN.mp3
   (leading underscore: Anki's "Check Media" never reports these as unused)
4. fills ExampleAudioN with the file name

Usage: python scripts/anki_add_audio.py data/audio "Polish::Frequency 3000"
"""
import json
import sys
import urllib.request
from pathlib import Path

MODEL = "eggrolls-FREQ60K-MWLD-v1"

NEW_TTS_FUNC = """  function setExampleTTS() {
    // plays the locally stored sentence audio (field ExampleAudioN); no online service
    document.querySelectorAll('.example-sentence').forEach(sentence => {
      const audioContainer = sentence.querySelector('.example-audio');
      const ttsButton = audioContainer && audioContainer.querySelector('.tts-button');
      if (!ttsButton || ttsButton.dataset.initialized) return;
      const src = (sentence.dataset.audio || '').trim();
      if (!src) { audioContainer.style.display = 'none'; return; }

      const audio = document.createElement('audio');
      audio.preload = 'none';
      audio.src = src;
      audioContainer.appendChild(audio);

      ttsButton.addEventListener('click', e => {
        e.preventDefault();
        document.querySelectorAll('article.card audio').forEach(a => a !== audio && !a.paused && a.pause());
        audio.currentTime = 0;
        audio.play();
      });
      ttsButton.dataset.initialized = 'true';
    });
  }

"""


def anki(action, **params):
    req = urllib.request.Request("http://127.0.0.1:8765", json.dumps({"action": action, "version": 6, "params": params}).encode())
    res = json.load(urllib.request.urlopen(req))
    if res.get("error"):
        raise RuntimeError(f"{action}: {res['error']}")
    return res["result"]


def update_template():
    fields = anki("modelFieldNames", modelName=MODEL)
    for n in (1, 2, 3):
        name = f"ExampleAudio{n}"
        if name not in fields:
            anki("modelFieldAdd", modelName=MODEL, fieldName=name, index=len(fields))
            fields.append(name)

    back = anki("modelTemplates", modelName=MODEL)["Card 1"]["Back"]
    for n in (1, 2, 3):
        old = f'<li class="example-sentence" data-translation="{{{{ExampleTR{n}}}}}">'
        new = f'<li class="example-sentence" data-translation="{{{{ExampleTR{n}}}}}" data-audio="{{{{text:ExampleAudio{n}}}}}">'
        if new not in back:
            if back.count(old) != 1:
                raise RuntimeError(f"template: expected one '{old}'")
            back = back.replace(old, new)
    start = back.index("  function setExampleTTS() {")
    end = back.index("  function setTranslateButtonState(")
    back = back[:start] + NEW_TTS_FUNC + back[end:]
    if "vercel" in back or "Neural" in back:
        raise RuntimeError("online TTS still referenced in template")
    anki("updateModelTemplates", model={"name": MODEL, "templates": {"Card 1": {"Back": back}}})
    print("template updated: online TTS removed, local audio wired in")


def attach_audio(audio_dir, deck):
    audio_dir = Path(audio_dir).resolve()
    ids = anki("findNotes", query=f'"deck:{deck}" note:{MODEL}')
    infos = anki("notesInfo", notes=ids)
    stored = updated = missing = 0
    for info in infos:
        nid = int(info["fields"]["NoteID"]["value"])
        new_fields = {}
        for n in (1, 2, 3):
            if not info["fields"][f"Example{n}"]["value"].strip():
                continue
            src = audio_dir / f"polfreq_{nid:04d}_ex{n}.mp3"
            if not src.exists():
                missing += 1
                continue
            name = "_" + src.name
            anki("storeMediaFile", filename=name, path=str(src), deleteExisting=True)
            stored += 1
            new_fields[f"ExampleAudio{n}"] = name
        if new_fields and any(info["fields"][k]["value"] != v for k, v in new_fields.items()):
            anki("updateNoteFields", note={"id": info["noteId"], "fields": new_fields})
            updated += 1
    print(f"stored {stored} audio files, updated {updated} notes, {missing} sentences without audio file")


if __name__ == "__main__":
    update_template()
    attach_audio(sys.argv[1], sys.argv[2])
