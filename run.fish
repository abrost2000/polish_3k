# Rebuild the whole pipeline (raw data must already be in data/raw/)
cd (dirname (status filename))
mkdir -p data/interim output
uv run python -I scripts/build_nkjp.py data/raw/nkjp1m data/interim/nkjp_lemmas.tsv
and uv run python -I scripts/build_list.py data/raw/kwjp data/interim/nkjp_lemmas.tsv data/interim/wordlist_full.tsv
and uv run python -I scripts/lemmatize_tatoeba.py data/raw/tatoeba data/interim/wordlist_full.tsv data/interim/tatoeba_lemmatized.tsv
and uv run python -I scripts/select_examples.py data/raw/tatoeba data/interim/wordlist_full.tsv data/interim/tatoeba_lemmatized.tsv output/polish_freq_3000.tsv 3000
