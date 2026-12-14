# 🥟 Pierogi 3k

**Pierogi 3k** is an Anki deck of the 3000 most frequent Polish words. It introduces **one new word per card**: each card's sentence uses only words from earlier cards, plus the one you're learning.

<!-- screenshots: front / back, light / dark -->

## Where do I get the deck?

Download `pierogi_3k.apkg` from the [releases page](https://github.com/abrost2000/polish_3k/releases/latest) and open it in Anki (*File → Import*). The audio works offline on desktop, AnkiDroid and AnkiMobile.

## How do I use it?

The front shows a word and a sentence with that word highlighted. Try to recall what the word means, then flip the card. The back has:

- the meaning
- the part of speech, with noun gender or verb aspect pair, and IPA
- a translation of the sentence and its audio

Cards come in frequency order, so the most useful words come first. Tags `tier::0001-1000`, `tier::1001-2000` and `tier::2001-3000` split the deck into thirds.

The small line at the bottom shows the word's frequency rank, how often it appears per million words, and its dispersion (DP: 0 = used everywhere, 1 = only in a few texts). The **Wiktionary** link opens full declension and conjugation tables.

## How strict is the "one new word" rule?

- 82% of cards use a native-speaker sentence from Tatoeba.
- 13% use a short hand-written sentence. Both of these types introduce only the target word.
- The remaining 5% (tag `main::i+2`) contain one extra word that comes up later.

Names (*Tom, Boston*) don't count as new words. Words count by dictionary form: once you've learned *być*, any form (*jest, byłem…*) counts as known.

Want the details? See [how it was made](docs/how-it-was-made.md).

## Credits

- Sentences: [Tatoeba](https://tatoeba.org) contributors (CC BY 2.0 FR).
- Frequency data: [KWJP](https://kwjp.pl) (CC BY 4.0) and [NKJP](https://nkjp.pl) (CC BY), IPI PAN.
- IPA and grammar: English Wiktionary via [kaikki.org](https://kaikki.org) (CC BY-SA 4.0).
- Audio: [Piper](https://github.com/OHF-Voice/piper1-gpl), voice `pl_PL-darkman-medium`.
- Typeface: [Literata](https://github.com/googlefonts/literata) by TypeTogether (SIL Open Font License).
- Design inspired by [Kaishi 1.5k](https://github.com/donkuri/Kaishi) and [Manabi](https://github.com/fafner8/Manabi). Earlier versions of this deck adapted the note type from [5mdld/anki-english-mwld-decks](https://github.com/5mdld/anki-english-mwld-decks).

The deck is shared under **CC BY-SA 4.0**.
