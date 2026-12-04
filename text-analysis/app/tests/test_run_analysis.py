"""End-to-end tests for ``analyzer.analyze`` (the main pipeline).

``analyze`` reads files from ``workdir``, runs each extractor, strips the
raw ``text`` field, and returns a ``TextAnalysis`` report.
"""

import pytest

from analyzer import analyze


def test_analyze_strips_raw_text(workdir, write_text):
    write_text("a.txt", "the model supports coverage today\n")
    write_text("b.txt", "the model supports coverage again\n")

    report = analyze(workdir, [workdir / "a.txt", workdir / "b.txt"])

    for row in report.summary:
        assert "text" not in row
        assert "summary" in row


def test_analyze_populates_report_fields(workdir, write_text):
    write_text("a.txt", "the model supports coverage today\n")

    report = analyze(workdir, [workdir / "a.txt"])

    assert report.idf_top  # not empty
    assert report.frequent_words
    assert report.overall_gist


def test_analyze_single_file(workdir, write_text):
    write_text("solo.txt", "just one file here\n")

    report = analyze(workdir, [workdir / "solo.txt"])

    assert len(report.summary) == 1
    assert report.summary[0]["file"] == "solo.txt"
