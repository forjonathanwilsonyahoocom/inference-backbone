"""Tests for ``analyzer.compute_most_frequent_terms_and_entities``.

Tokens are lower‑cased, lemmatized, and filtered to exclude spaCy stop‑words
and words in ``observed_keys``.  Entities are returned as ``[(text, label)]``
pairs.
"""

from analyzer import compute_most_frequent_terms_and_entities


def _rows():
    return [
        {"text": "the model supports coverage"},
        {"text": "the model supports coverage"},
        {"text": "the model supports coverage"},
    ]


def test_frequent_words_counts_repeats():
    rows = _rows()
    freq, entities = compute_most_frequent_terms_and_entities(
        rows, observed_keys={"model", "supports", "coverage"}, nlp=None, top_n=10
    )

    freq_map = dict(freq)
    assert freq_map["model"] == 3
    assert freq_map["supports"] == 3
    assert freq_map["coverage"] == 3


def test_stop_words_are_excluded():
    rows = _rows()
    freq, _ = compute_most_frequent_terms_and_entities(
        rows, observed_keys={"model", "supports", "coverage"}, nlp=None, top_n=10
    )

    # "the" is a stop word and should not appear.
    assert "the" not in {word for word, _ in freq}


def test_unobserved_keys_are_excluded():
    rows = _rows()
    freq, _ = compute_most_frequent_terms_and_entities(
        rows, observed_keys={"model", "supports", "coverage", "today"}, nlp=None, top_n=10
    )

    assert "coverage" not in {word for word, _ in freq}
