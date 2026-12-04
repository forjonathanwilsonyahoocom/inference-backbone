#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

python3 -m venv .venv
.venv/bin/python -m pip install -q -r requirements.txt

# Download the spaCy model only if it can't be loaded.
if ! .venv/bin/python -c 'import spacy; spacy.load("en_core_web_sm")' >/dev/null 2>&1; then
    .venv/bin/python -m spacy download en_core_web_sm
fi

# Keep NLTK data in a predictable location inside the virtual environment.
export NLTK_DATA="$HOME/.local/share/nltk_data"
mkdir -p "$NLTK_DATA"
chmod 700 "$NLTK_DATA"

# Download punkt_tab only if NLTK can't find it in that location.
if ! NLTK_DATA="$NLTK_DATA" .venv/bin/python -c \
    'import nltk; nltk.data.find("tokenizers/punkt_tab")' >/dev/null 2>&1; then
    .venv/bin/python -m nltk.downloader -d "$NLTK_DATA" punkt_tab
fi

.venv/bin/python -m pip install -q -e ".[test]"
.venv/bin/python -m pip install -q -e ../contracts -e ../observability
.venv/bin/python -m pytest -s
