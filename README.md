# polish_3k

The 3000 most frequent Polish words (lemmatised: one entry per dictionary form) with frequency statistics,
short English definitions, and example sentences with English translations — plus the scripts that build it
and turn it into an Anki deck.

## Download

Ready-to-import Anki deck: **[pl3k.apkg](https://github.com/abrost2000/polish_3k/releases/latest)** (3000 notes, 8,306 audio files, ~130 MB).
In Anki: *File → Import*. New cards are introduced in frequency order; tags `tier::0001-1000` etc. let you filter by tier.

## What's in here

| Path | Contents |
|---|---|
| `output/polish_freq_3000.tsv` | The ranked word list: frequency data from two corpora + up to 3 Tatoeba example sentences per word, with links and authors |
| `output/anki_notes.tsv` | The same 3000 words formatted for the Anki note type (definition, IPA, gender/aspect, label, examples) |
| `anki/notetype/` | The adapted Anki note type (front/back templates, styling, icons, field list) |
| `data/manual/` | Hand-written English glosses, word-class corrections, and examples for words Tatoeba doesn't cover |
| `scripts/` | The pipeline (see below) |

## How the list was made

1. **Frequency.** Lemma frequency lists from **KWJP100** (100M words, 2011–2020: news, fiction, non-fiction) and
   counts computed from the hand-annotated **NKJP 1M** subcorpus (incl. spoken conversation and internet texts).
2. **Harmonising.** Each lemma's grammatical classes are merged into one row. Names, abbreviations, numbers and foreign words are dropped.
   The ranking score rewards words that are both frequent and evenly spread across texts:
   `(KWJP ipm × (1−DP))^0.75 × (NKJP ipm × (1−DP))^0.25` (ipm = per million words, DP = Gries' dispersion).
3. **Examples.** Polish Tatoeba sentences written by native speakers with a direct English translation (~65k) were
   lemmatised with **Morfeusz2** + **spaCy** `pl_core_news_md`. Up to 3 per word are picked, preferring short sentences
   built from other high-frequency words. The 175 words with no Tatoeba sentence got hand-written examples
   (tagged `examples::claude` in Anki; not verified by Tatoeba).
4. **Definitions.** Short learner glosses, hand-written and cross-checked against English Wiktionary
   (via kaikki.org), which also supplies IPA, noun gender and verb aspect pairs.
5. **Audio.** All example sentences voiced offline with **Piper** (`pl_PL-darkman-medium`).

### Main columns of `polish_freq_3000.tsv`

| Column | Meaning |
|---|---|
| rank, tier | Position in the list; tier 1-1000 / 1001-2000 / 2001-3000 |
| lemma, pos | Dictionary form and word class(es) |
| kwjp_ipm, kwjp_dp, kwjp_arf_ipm | KWJP frequency per million, dispersion (0 = even … 1 = concentrated), average reduced frequency (DP/ARF approximate) |
| kwjp_ipm_news / _fiction / _nonfiction | Frequency per million by genre |
| nkjp_ipm, nkjp_dp, nkjp_range_docs, nkjp_spoken_ipm | Same for NKJP 1M (exact DP over 3,889 documents), number of documents, frequency in spoken texts |
| exN_pl, exN_en, exN_form, exN_url, exN_author_* | Example sentence, translation, inflected form used, Tatoeba link and authors |

## Rebuilding

Requires [uv](https://docs.astral.sh/uv/) and macOS (audio conversion uses `afconvert`). Raw corpora are not included; download them into `data/raw/`:

- `data/raw/kwjp/` — `kwjp100-slowa-lemma-{all,fakt,fikcja,publicystyka}.csv.gz` from [ipipan/kwjp100-varia](https://github.com/ipipan/kwjp100-varia/tree/main/freqlists)
- `data/raw/nkjp1m/` — unpacked `NKJP-PodkorpusMilionowy-1.2.tar.gz` from [clip.ipipan.waw.pl](http://clip.ipipan.waw.pl/NationalCorpusOfPolish)
- `data/raw/tatoeba/` — `pol_sentences_detailed.tsv.bz2`, `eng_sentences_detailed.tsv.bz2`, `pol-eng_links.tsv.bz2`, `user_languages.csv`, `sentences_with_audio.csv` from [tatoeba.org/downloads](https://tatoeba.org/en/downloads)
- `data/raw/wiktionary/kaikki_polish_top3000.jsonl` — the Polish [kaikki.org](https://kaikki.org/dictionary/Polish/) extract, filtered to the 3000 lemmas

```fish
fish run.fish                                   # word list + examples -> output/polish_freq_3000.tsv
uv run python -I scripts/build_anki_notes.py    # -> output/anki_notes.tsv

# audio (separate environment)
cd tts_piper
uv run python -m piper.download_voices --download-dir voices pl_PL-darkman-medium
uv run python -I ../scripts/generate_audio.py ../output/anki_notes.tsv ../data/audio voices/pl_PL-darkman-medium.onnx
cd ..

# Anki (Anki open with AnkiConnect)
python3 scripts/anki_update_notetype.py anki/notetype
python3 scripts/anki_import.py output/anki_notes.tsv "pl3k"
python3 scripts/anki_add_audio.py data/audio "pl3k"

# or build a standalone .apkg (with audio) straight from the repo files
uv run --with genanki python -I scripts/build_apkg.py output/anki_notes.tsv data/audio dist/pl3k.apkg
```

## Credits

- **Anki note type:** adapted from the *eggrolls* note type of
  [5mdld/anki-english-mwld-decks](https://github.com/5mdld/anki-english-mwld-decks) (card design and templates
  dedicated to the public domain, CC0 1.0). Changes: Polish Wiktionary lookup button, generic book icon instead of the
  Merriam-Webster logo, English translations, and offline sentence audio instead of online TTS. Thank you!
- **KWJP100**, Korpus Współczesnego Języka Polskiego, IPI PAN — frequency lists, CC BY 4.0. [kwjp.pl](https://kwjp.pl)
- **NKJP**, Narodowy Korpus Języka Polskiego — 1M manually annotated subcorpus, CC BY. [nkjp.pl](https://nkjp.pl)
- **Tatoeba** contributors — example sentences and translations, CC BY 2.0 FR; authors are listed per sentence. [tatoeba.org](https://tatoeba.org)
- **English Wiktionary** contributors, via [kaikki.org](https://kaikki.org) — IPA, gender and aspect data, CC BY-SA 4.0
- **Morfeusz2** (SGJP, IPI PAN) and **spaCy** `pl_core_news_md` — lemmatisation
- **Piper** and the `pl_PL-darkman-medium` voice (trained on CC0 data) — speech synthesis; [genanki](https://github.com/kerrickstaley/genanki) — package building

## Licensing of the data

The data files combine sources with different licences. `output/polish_freq_3000.tsv` contains Tatoeba sentences (CC BY 2.0 FR)
and KWJP/NKJP-derived statistics (CC BY). `output/anki_notes.tsv` additionally contains Wiktionary-derived IPA and grammar
information and is therefore shared under **CC BY-SA 4.0**. Keep the author/source attributions when reusing them.
