"""Shared helpers: mapping NKJP flexemic classes (ctags) to learner-friendly word classes."""

# NKJP ctag -> coarse word class. Classes mapped to None are ignored
# (punctuation, foreign words, abbreviations, digits, agglutinate "-em/-śmy", etc.).
CTAG_TO_POS = {
    # nouns
    "subst": "noun", "depr": "noun",
    # verbs (all finite/non-finite forms, gerunds and participles belong to the verb lexeme in NKJP)
    "fin": "verb", "praet": "verb", "inf": "verb", "impt": "verb", "imps": "verb",
    "pcon": "verb", "pant": "verb", "bedzie": "verb", "ger": "verb", "pact": "verb",
    "ppas": "verb", "winien": "verb",
    # adjectives
    "adj": "adj", "adja": "adj", "adjp": "adj", "adjc": "adj",
    # pronouns
    "ppron12": "pron", "ppron3": "pron", "siebie": "pron",
    # others
    "adv": "adv", "num": "num", "numcomp": "num", "prep": "prep", "conj": "conj",
    "comp": "conj", "qub": "part", "part": "part", "interj": "interj", "pred": "pred",
    # ignored
    "aglt": None, "interp": None, "xxs": None, "xxx": None, "brev": None, "dig": None,
    "romandig": None, "frag": None, "sym": None, "ign": None, "burk": None,
}

# NKJP uses "qub" for particles; KWJP's CSV uses "part". Both map to "part".


def parse_interp(s: str):
    """Split an NKJP interpretation 'lemma:ctag:msd' -> (lemma, ctag). Handles ':' as lemma."""
    if s.startswith("::"):
        return ":", "interp"
    parts = s.split(":")
    return parts[0], (parts[1] if len(parts) > 1 else "")


def clean_morf_lemma(lemma: str) -> str:
    """Morfeusz lemmas may carry homonym suffixes like 'zamek:S1' -> 'zamek'."""
    if lemma == ":" or lemma.startswith("::"):
        return lemma
    return lemma.split(":")[0]
