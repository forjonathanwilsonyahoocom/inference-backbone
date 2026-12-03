"""Tests for ``analyzer.compute_most_frequent_terms_and_entities``.

Tokens are lower‑cased, lemmatized, and filtered to exclude spaCy stop‑words
and words in ``observed_keys``.  Entities are returned as ``[(text, label)]``
pairs.
"""

from analyzer import compute_most_frequent_terms_and_entities

import spacy

# Load spaCy model once
try:
    nlp = spacy.load("en_core_web_sm")
except Exception as e:
    print(f"Could not load en_core_web_sm: {e}")
        
def _rows():
    return [
        {"text": "the model supports coverage"},
        {"text": "the model supports coverage"},
        {"text": "the model supports coverage"},
    ]


def test_frequent_words_counts_repeats():
    rows = _rows()
    freq, entities = compute_most_frequent_terms_and_entities(
        rows, observed_keys={}, nlp=nlp, top_n=10
    )

    freq_map = dict(freq)
    assert freq_map["model"] == 3
    assert freq_map["coverage"] == 3


def test_stop_words_are_excluded():
    rows = _rows()
    freq, _ = compute_most_frequent_terms_and_entities(
        rows, observed_keys={"model", "supports", "coverage"}, nlp=nlp, top_n=10
    )

    # "the" is a stop word and should not appear.
    assert "the" not in {word for word, _ in freq}


def test_observed_keys_are_excluded():
    rows = _rows()
    freq, _ = compute_most_frequent_terms_and_entities(
        rows, observed_keys={"coverage"}, nlp=nlp, top_n=10
    )

    assert "coverage" not in {word for word, _ in freq}
