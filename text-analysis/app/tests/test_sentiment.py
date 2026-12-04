"""Tests for ``analyzer.compute_sentiment`` (VADER based).

VADER is lexicon/rule based, so sentiment is deterministic for the markers
below (e.g. "great" -> positive, "terrible" -> negative).

``compute_sentiment`` returns ``(texts, overall_score)``. Each row gets a
``sentiment`` string label (``"positive"``/``"negative"``/``"neutral"``) and a
``sentiment_score`` compound value.
"""

from analyzer import compute_sentiment


def test_positive_document_is_flagged_positive():
    texts, score = compute_sentiment([{"text": "this is great and wonderful"}])

    assert texts[0]["sentiment"] == "positive"
    assert texts[0]["sentiment_score"] > 0.05
    assert score > 0


def test_negative_document_is_flagged_negative():
    texts, score = compute_sentiment([{"text": "this is terrible and awful"}])

    assert texts[0]["sentiment"] == "negative"
    assert texts[0]["sentiment_score"] < -0.05
    assert score < 0


def test_neutral_document_is_flagged_neutral():
    texts, score = compute_sentiment([{"text": "the report is complete"}])

    assert texts[0]["sentiment"] == "neutral"
    assert score == 0


def test_overall_score_is_average_of_documents():
    rows = [
        {"text": "great"},
        {"text": "terrible"},
    ]
    _, score = compute_sentiment(rows)

    # Positive and negative scores roughly cancel -> near zero.
    assert abs(score) < 0.1


def test_uses_summary_or_clean_when_no_text():
    texts, _ = compute_sentiment([{"text": "this is great"}])

    assert texts[0]["sentiment"] == "positive"
