"""Tests for ``analyzer.load_texts``.

Focus: the `file` field construction, which is the key coupling point for the
extractor dispatch after the ID refactor.
"""

import pytest
from pathlib import Path

from analyzer import load_texts


def test_load_texts_reads_each_file(tmp_path: Path):
    (tmp_path / "a.txt").write_text("alpha", encoding="utf-8")
    (tmp_path / "b.txt").write_text("beta", encoding="utf-8")

    texts = load_texts(tmp_path, [tmp_path / "a.txt", tmp_path / "b.txt"])

    assert len(texts) == 2
    assert texts[0]["file"] == "a.txt"          # relative to workdir
    assert texts[0]["text"] == "alpha"
    assert texts[1]["file"] == "b.txt"


def test_load_texts_relative_paths_are_recomputed(workdir: Path):
    # Workdir is nested; relative_to should still yield a bare filename.
    deep = workdir / "sub" / "deep" / "note.md"
    deep.write_text("content", encoding="utf-8")

    texts = load_texts(workdir, [deep])

    assert texts[0]["file"] == "note.md"


def test_load_texts_empty_paths():
    assert load_texts(Path("."), []) == []


def test_load_texts_unreadable_file_is_warned(workdir: Path):
    # A path that cannot be read should not raise; it should be skipped.
    bad = workdir / "missing.txt"

    texts = load_texts(workdir, [bad])

    assert texts == []
