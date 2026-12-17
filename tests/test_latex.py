"""Tests for LaTeX escaping in the generated reports (pumotomoto/latex.py)."""

from pumotomoto.latex import inline, tex, word


def test_tex_escapes_specials_and_keeps_macrons():
    assert tex("55% of $ & #1 ngā_kupu") == r"55\% of \$ \& \#1 ngā\_kupu"


def test_word_shows_phrases_with_spaces():
    assert word("ngāti_porou") == "ngāti porou"
    assert word("$_miriona") == r"\$ miriona"


def test_inline_turns_backtick_spans_into_code():
    assert inline("`gaps-fine`: within `gaps`") == r"\code{gaps-fine}: within \code{gaps}"
