# How Pierogi 3k was made

## Word list

Lemma frequencies come from two corpora:

- **KWJP100**: 100M words, 2011–2020, covering news, fiction and non-fiction.
- **NKJP 1M**: the hand-annotated subcorpus of the National Corpus of Polish, which includes spoken and internet language.

Each word is scored as `(KWJP ipm × (1−DP))^0.75 × (NKJP ipm × (1−DP))^0.25`. This favours words that are both frequent and spread across many texts.

- *ipm* is frequency per million words.
- *DP* is Gries' dispersion: 0 means used everywhere, 1 means concentrated in a few texts.

Proper names, abbreviations, numbers and foreign words are excluded. Grammatical forms count under their dictionary form (*jest, byłem → być*).

`output/polish_freq_3000.tsv` has the full statistics: frequency per genre, NKJP spoken frequency, ARF and DP.

## Sentences and order

About 65k Polish Tatoeba sentences are written by native speakers and have an English translation. They were reduced to dictionary forms with Morfeusz2 + spaCy `pl_core_news_md`. Fused forms count each part: *lubiłbyś* = *lubić* + *by*.

`scripts/build_1t.py` adds cards in frequency order. It picks one main sentence for each word, in this order of preference:

1. A Tatoeba sentence whose only new word is the target (2,455 cards, tag `main::i+1`).
2. A hand-written sentence that uses only words introduced earlier (400 cards, `main::i+1_handwritten`). Each is verified with `scripts/check_sentences.py`.
3. A Tatoeba sentence with one extra new word (145 cards, `main::i+2`).

A word may move up to 25 places earlier to get an i+1 sentence. It is never more than 25 places late.

Names and other capitalised words (*Tom, Boston, Francuz*) count as known.

## Meanings and audio

The English meanings are short learner glosses, hand-written and cross-checked against English Wiktionary (via kaikki.org). Wiktionary also supplies the IPA, noun gender and verb aspect pairs.

The audio is generated offline with Piper (`pl_PL-mc_speech-medium`) as MP3.

## Rebuilding

Requires [uv](https://docs.astral.sh/uv/). Raw data isn't in the repo; download it into `data/raw/`:

- `kwjp/`: lemma lists from [ipipan/kwjp100-varia](https://github.com/ipipan/kwjp100-varia/tree/main/freqlists)
- `nkjp1m/`: the unpacked [NKJP 1M subcorpus](http://clip.ipipan.waw.pl/NationalCorpusOfPolish)
- `tatoeba/`: [Tatoeba exports](https://tatoeba.org/en/downloads), namely Polish and English sentences, pol-eng links, user languages, and sentences with audio
- `wiktionary/kaikki_polish_top3000.jsonl`: the [kaikki.org Polish extract](https://kaikki.org/dictionary/Polish/), filtered to the 3000 lemmas

```fish
fish run.fish                                    # frequency list
uv run python -I scripts/build_1t.py             # i+1 order + main sentences
uv run python -I scripts/build_anki_notes.py     # -> output/anki_notes.tsv
cd tts_piper                                     # audio (separate environment)
uv run python -m piper.download_voices --download-dir voices pl_PL-mc_speech-medium
uv run python -I ../scripts/generate_audio.py ../output/anki_notes.tsv ../data/audio voices/pl_PL-mc_speech-medium.onnx
cd ..
uv run --with genanki python -I scripts/build_apkg.py output/anki_notes.tsv data/audio dist/pierogi_3k.apkg
```

| Path | Contents |
|---|---|
| `output/anki_notes.tsv` | The deck as a table, in card order |
| `output/polish_freq_3000.tsv` | Frequency list with statistics and Tatoeba example candidates |
| `anki/notetype/` | Card templates and styling |
| `data/manual/` | Hand-written glosses, i+1 sentences and word-class fixes |
