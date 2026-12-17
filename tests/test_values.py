"""Tests for the reports' number and text helpers (reports/values.py, used by PythonTeX)."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reports"))
import values  # noqa: E402


def test_tex_escapes_specials_and_keeps_macrons():
    assert values.tex("55% of $ & #1 ngā_kupu") == r"55\% of \$ \& \#1 ngā\_kupu"


def test_word_shows_phrases_with_spaces():
    assert values.word("ngāti_porou") == "ngāti porou"
    assert values.words(["$_miriona", "kai"]) == r"\$ miriona, kai"


def test_inline_turns_backtick_spans_into_code():
    assert values.inline("`gaps-fine`: within `gaps`") == r"\code{gaps-fine}: within \code{gaps}"


def test_number_formatters():
    assert values.n(3560) == "3{,}560"
    assert values.f(0.05612) == "0.056"
    assert values.pct(1959 / 3560) == "55"


def test_numbers_reads_and_records_items(tmp_path):
    item = tmp_path / "themes" / "x"
    item.mkdir(parents=True)
    (item / "numbers.json").write_text(json.dumps({"stage": "s", "numbers": {"count": 3}}))
    N = values.Numbers(tmp_path)
    assert N["themes/x"]["count"] == 3
    assert list(N.used) == ["themes/x"]
    with pytest.raises(KeyError, match="themes/x"):
        N["themes/missing"]


def test_theme_numbers_exist_for_the_reports():
    """The DVC outputs the theme reports read (make repro writes them)."""
    T = values.N["themes/te-ara-tsne"]
    assert T["themes_count"] == len(T["themes"])
    assert T["themed_words"] == sum(len(t["words"]) for t in T["themes"])


def test_resolve_fills_params():
    assert values.resolve("--window ${stages.word2vec.window}") == f"--window {values.param('stages.word2vec.window')}"


def test_stages_match_dvc_yaml():
    stages = {s["name"]: s for s in values.stages()}
    assert stages["layouts"]["frozen"] and not stages["word2vec"]["frozen"]
    assert stages["word2vec"]["module"] == "pumotomoto.stages.word2vec"
    assert "${" not in " ".join(s["cmd"] + " ".join(s["deps"]) for s in stages.values())
    assert (values.param("stages.layouts.tsne_output"), True) in stages["layouts"]["outs"]


def test_pipeline_numbers_match_metrics():
    PN = values.N["pipeline"]
    assert PN["pipeline"]["clean"]["characters"] == PN["source"]["characters"]
    assert PN["notebook"]["te_count"] == PN["layouts"]["te-ara-tsne"]["top_count"]
