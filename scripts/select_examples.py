"""Pick up to 3 Tatoeba example sentences for each of the top-N lemmas and write the final TSV.

Sentence preference (lower penalty = better):
  * other words in the sentence are in the top-N list (unknown words cost 2 each)
  * other words are not much rarer than the target word (+0.5 each if ranked > target rank + 1000)
  * 4-10 words long (hard limits 3-15)
  * few proper names (Tom, Mary... +0.5 each)
  * has native-speaker audio (-1)
  * not already used for another word (+3 per earlier use, max 2 uses)
  * not a near-duplicate of a sentence already chosen for the same word
English translation: a directly linked one, preferring sentences owned by native English speakers.

Usage: python scripts/select_examples.py data/raw/tatoeba data/interim/wordlist_full.tsv \
          data/interim/tatoeba_lemmatized.tsv output/polish_freq_3000.tsv [N=3000]
"""
import bz2
import csv
import sys
from collections import defaultdict
from pathlib import Path

csv.field_size_limit(10**7)
N_EX = 3
TIER = 1000


def main(src, wordlist, lemmatized, out, n_top="3000"):
    src, n_top = Path(src), int(n_top)

    words = []
    with open(wordlist, encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            if len(words) >= n_top:
                break
            words.append(row)
    rank = {w["lemma"]: int(w["rank"]) for w in words}

    # --- Tatoeba metadata
    eng_native = set()
    with open(src / "user_languages.csv", encoding="utf-8") as f:
        for line in f:
            p = line.rstrip("\n").split("\t")
            if len(p) >= 3 and p[0] == "eng" and p[1] == "5":
                eng_native.add(p[2])
    links = defaultdict(list)
    with bz2.open(src / "pol-eng_links.tsv.bz2", "rt", encoding="utf-8") as f:
        for line in f:
            a, b = line.split("\t")
            links[int(a)].append(int(b))
    needed_eng = {e for es in links.values() for e in es}
    eng = {}
    with bz2.open(src / "eng_sentences_detailed.tsv.bz2", "rt", encoding="utf-8") as f:
        for line in f:
            p = line.rstrip("\n").split("\t")
            if int(p[0]) in needed_eng:
                eng[int(p[0])] = (p[2], p[3])
    audio = {}
    with open(src / "sentences_with_audio.csv", encoding="utf-8") as f:
        for line in f:
            p = line.rstrip("\n").split("\t")
            audio.setdefault(int(p[0]), p[1])

    def best_eng(pid):
        cands = [(e, *eng[e]) for e in links.get(pid, []) if e in eng]
        if not cands:
            return None
        cands.sort(key=lambda c: (c[2] not in eng_native, len(c[1])))
        return cands[0]

    # --- sentences, indexed by lemma
    sents = {}
    by_lemma = defaultdict(set)
    with open(lemmatized, encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE, escapechar="\\"):
            n = int(row["n_words"])
            if not 3 <= n <= 15:
                continue
            pairs = [p.rsplit("|", 1) for p in row["tokens"].split()]
            sid = int(row["pol_id"])
            sents[sid] = {"text": row["text"], "owner": row["owner"], "n": n, "pairs": pairs}
            for _, l in pairs:
                by_lemma[l].add(sid)

    used = defaultdict(int)
    out_rows = []
    for w in words:
        lemma, r = w["lemma"], int(w["rank"])
        scored = []
        for sid in by_lemma.get(lemma, ()):
            s = sents[sid]
            if used[sid] >= 2 or best_eng(sid) is None:
                continue
            pen = 0.0
            for i, (form, l) in enumerate(s["pairs"]):
                if l == lemma:
                    continue
                if l[:1].isupper():
                    pen += 0.5
                elif l not in rank:
                    pen += 2
                elif rank[l] > r + 1000:
                    pen += 0.5
            n = s["n"]
            pen += 0 if 4 <= n <= 10 else 0.4 * (4 - n if n < 4 else n - 10)
            pen += 3 * used[sid]
            pen -= 1 if sid in audio else 0
            scored.append((pen, n, sid))
        scored.sort()
        chosen = []
        for _, _, sid in scored:
            toks = {f.lower() for f, _ in sents[sid]["pairs"]}
            if any(len(toks & c[1]) / max(len(toks | c[1]), 1) > 0.5 for c in chosen):
                continue
            chosen.append((sid, toks))
            if len(chosen) == N_EX:
                break
        row = {
            "rank": r, "tier": f"{(r - 1) // TIER * TIER + 1}-{((r - 1) // TIER + 1) * TIER}",
            **{k: v for k, v in w.items() if k != "rank"},
            "tatoeba_hits": len(by_lemma.get(lemma, ())),
        }
        for i in range(N_EX):
            k = f"ex{i + 1}_"
            if i < len(chosen):
                sid = chosen[i][0]
                used[sid] += 1
                s = sents[sid]
                eid, etext, eowner = best_eng(sid)
                row.update({
                    k + "pl": s["text"], k + "en": etext,
                    k + "form": ", ".join(dict.fromkeys(f for f, l in s["pairs"] if l == lemma)),
                    k + "tatoeba_id": sid, k + "url": f"https://tatoeba.org/en/sentences/show/{sid}",
                    k + "author_pl": s["owner"], k + "author_en": eowner,
                    k + "audio_url": f"https://tatoeba.org/audio/download/{audio[sid]}" if audio.get(sid) else "",
                })
            else:
                row.update({k + c: "" for c in ["pl", "en", "form", "tatoeba_id", "url", "author_pl", "author_en", "audio_url"]})
        out_rows.append(row)

    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out_rows[0]), delimiter="\t", quoting=csv.QUOTE_MINIMAL)
        w.writeheader()
        w.writerows(out_rows)
    n_ex = [sum(1 for i in range(N_EX) if r[f"ex{i + 1}_pl"]) for r in out_rows]
    print(f"{len(out_rows)} words; 3 examples: {n_ex.count(3)}, 2: {n_ex.count(2)}, 1: {n_ex.count(1)}, none: {n_ex.count(0)}")
    for t in range(0, n_top, TIER):
        seg = n_ex[t:t + TIER]
        print(f"  tier {t + 1}-{t + TIER}: none={seg.count(0)}, <3={sum(1 for x in seg if x < 3)}")


if __name__ == "__main__":
    main(*sys.argv[1:])
