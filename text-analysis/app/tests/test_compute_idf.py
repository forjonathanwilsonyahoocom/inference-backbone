"""Tests for ``analyzer.compute_idf``.

IDF rewards words that appear in few documents relative to the corpus.
Note: ``compute_idf`` filters out words present in ``observed_keys`` and drops
numeric tokens, so tests must account for that behaviour.
"""

from analyzer import compute_idf


def _rows():
    return [
        {"text": "the sky is blue today"},
        {"text": "the sun is warm today"},
        {"text": "blue water flows today"},
    ]


def test_idf_returns_sorted_words_by_score():
    rows = _rows()
    idf = compute_idf(rows, observed_keys={"the", "sky", "blue", "today", "sun", "warm", "water", "flows"})

    assert idf == sorted(idf, key=lambda kv: kv[1], reverse=True)


def test_rare_word_has_higher_idf_than_common_word():
    rows = _rows()
    keys = {"the", "sky", "blue", "today", "sun", "warm", "water", "flows"}

    idf = compute_idf(rows, observed_keys=keys)
    idf_map = dict(idf)

    # "flows" appears once across the corpus -> high IDF.
    # "the" appears in every document -> low IDF.
    assert idf_map["flows"][0] > idf_map["the"][0]


def test_idf_ignores_unobserved_keys():
    rows = _rows()
    # "the" appears in every document -> low IDF.
    # "flows" appears once across the corpus -> high IDF.
    # observed_keys are words to exclude entirely from the IDF output.
    idf = compute_idf(rows, observed_keys={"the", "sky", "blue", "today"})

    word_scores = {word for word, _ in idf}
    assert word_scores == {"sun", "warm", "water", "flows"}


def test_idf_drops_numeric_tokens():
    rows = [{"text": "123 apples"}]
    idf = compute_idf(rows, observed_keys=set())

    word_scores = {word for word, _ in idf}
    assert "123" not in word_scores
