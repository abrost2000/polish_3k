# 🥟 Pierogi 3k

**The 3000 most frequent Polish words as an Anki deck, introduced one new word at a time.**

Every card teaches one word with a short example sentence. The cards are ordered so that the sentence on each
card is built from words you've already seen, plus the one you're learning (*i+1*, the "1T" / snowball principle).
Cards follow frequency order: no word is more than 25 places from its frequency rank.

**[⬇ Download the deck (.apkg)](https://github.com/abrost2000/polish_3k/releases/latest)** — 3000 notes, 8,147 audio files, ~130 MB.
In Anki: *File → Import*. Works offline on desktop, AnkiDroid and AnkiMobile.

## What's on a card

**Front:** the Polish word and its main sentence, with the new word highlighted.

**Back:**
- the English meaning, part of speech with noun gender or verb aspect pair (*impf, pf: zrobić*), and IPA
- a frequency label: `#70 · 1136 per million | DP 0.18` (rank, frequency per million words, and dispersion: 0 = used everywhere, 1 = only in a few texts)
- the main sentence plus up to two extra examples, each with an English translation and audio (tap 🔊)
- a 📖 button that opens the word on Wiktionary, with full declension and conjugation tables

## How strict is the i+1?

| Main sentence | Cards | Tag |
|---|---|---|
| Native-speaker Tatoeba sentence, only one new word | 2,455 (82%) | `main::i+1` |
| Hand-written sentence, only one new word (machine-checked) | 400 (13%) | `main::i+1_handwritten` |
| Tatoeba sentence with one extra unknown word | 145 (5%) | `main::i+2` |

Names and other capitalised words (*Tom, Boston, Francuz*) are treated as free, like loanwords in Japanese i+1 decks.
"Known" means dictionary forms: once you've met *być*, any form (*jest, byłem, będzie*) counts as known.
The extra examples on the back aren't restricted and may contain words that come later.

Tags `tier::0001-1000`, `tier::1001-2000` and `tier::2001-3000` split the deck into thirds.

## How it was made

1. **Frequency.** Lemma frequencies from **KWJP100** (100M words, 2011–2020: news, fiction, non-fiction) and the hand-annotated
   **NKJP 1M** subcorpus (includes spoken and internet language). The score `(KWJP ipm × (1−DP))^0.75 × (NKJP ipm × (1−DP))^0.25` favours words that are both frequent and evenly spread.
   Proper names, abbreviations, numbers and foreign words are excluded.
2. **Sentences.** About 65k Polish sentences on Tatoeba were written by native speakers and have an English translation.
   They were reduced to dictionary forms with **Morfeusz2** + **spaCy**, counting each part of fused forms (*lubiłbyś* = *lubić* + *by*).
3. **Order.** Cards are added greedily in frequency order. A word can move up to 25 places earlier when that gives it an i+1 sentence,
   and is never more than 25 places late (`scripts/build_1t.py`).
4. **Gaps.** Where Tatoeba had nothing better than i+2, a short sentence was hand-written using only words already introduced and verified automatically (`scripts/check_sentences.py`).
5. **Meanings.** Short learner glosses, hand-written and cross-checked against English Wiktionary (via kaikki.org), which also supplies IPA, gender and aspect.
6. **Audio.** Every sentence was voiced offline with **Piper** (`pl_PL-darkman-medium`).

Tatoeba sentences are written by native speakers but aren't professionally edited, so the odd one may be slightly unnatural.

## Files

| Path | Contents |
|---|---|
| `output/anki_notes.tsv` | The deck as a table: all fields and tags, in card order |
| `output/polish_freq_3000.tsv` | The frequency list with all statistics (per-genre frequencies, NKJP spoken frequency, ARF, DP…) |
| `anki/notetype/` | Card templates, styling and icons |
| `data/manual/` | Hand-written glosses, i+1 sentences and word-class fixes |
| `scripts/` | The pipeline |

## Rebuilding

Requires [uv](https://docs.astral.sh/uv/). Raw data isn't included; download it into `data/raw/`:
`kwjp/` ([ipipan/kwjp100-varia](https://github.com/ipipan/kwjp100-varia/tree/main/freqlists) lemma lists),
`nkjp1m/` (unpacked [NKJP 1M subcorpus](http://clip.ipipan.waw.pl/NationalCorpusOfPolish)),
`tatoeba/` ([Tatoeba exports](https://tatoeba.org/en/downloads): Polish and English sentences, pol-eng links, user languages, sentences with audio),
`wiktionary/kaikki_polish_top3000.jsonl` (the [kaikki.org Polish extract](https://kaikki.org/dictionary/Polish/), filtered to the 3000 lemmas).

```fish
fish run.fish                                    # frequency list + extra examples
uv run python -I scripts/build_1t.py             # i+1 order + main sentences
uv run python -I scripts/build_anki_notes.py     # -> output/anki_notes.tsv
cd tts_piper                                     # audio (separate environment)
uv run python -m piper.download_voices --download-dir voices pl_PL-darkman-medium
uv run python -I ../scripts/generate_audio.py ../output/anki_notes.tsv ../data/audio voices/pl_PL-darkman-medium.onnx
cd ..
uv run --with genanki python -I scripts/build_apkg.py output/anki_notes.tsv data/audio dist/pierogi_3k.apkg
```

## Credits

- **Card design:** adapted from the *eggrolls* note type of [5mdld/anki-english-mwld-decks](https://github.com/5mdld/anki-english-mwld-decks)
  (CC0). Changes: Polish Wiktionary button, book icon instead of the Merriam-Webster logo, English translations,
  offline sentence audio, fixed i+1 front sentence, pierogi colours. Thank you!
- **Inspiration:** [Manabi](https://github.com/fafner8/Manabi) and [Kaishi 1.5k](https://github.com/donkuri/Kaishi) for Japanese
- **KWJP100** (Korpus Współczesnego Języka Polskiego, IPI PAN), CC BY 4.0 · **NKJP** (Narodowy Korpus Języka Polskiego), CC BY
- **Tatoeba** contributors, CC BY 2.0 FR; authors are listed per sentence in `output/polish_freq_3000.tsv`
- **English Wiktionary** contributors via [kaikki.org](https://kaikki.org), CC BY-SA 4.0
- **Morfeusz2** (SGJP, IPI PAN), **spaCy** `pl_core_news_md`, **Piper** with the `pl_PL-darkman-medium` voice (CC0 training data), [genanki](https://github.com/kerrickstaley/genanki)

## Licence

The deck and data files combine sources with different licences. Because they include Wiktionary-derived data, the deck
(`.apkg`) and `output/anki_notes.tsv` are shared under **CC BY-SA 4.0**. Keep the attributions above when reusing them.
