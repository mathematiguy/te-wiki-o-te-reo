"""Tests for the Te Ara cleaning steps (pumotomoto/corpus.py)."""

from pumotomoto.corpus import clean_corpus, clean_sentence, drop_urls, normalize

SAMPLE = """### New article
https://teara.govt.nz/mi/te-mahi-kai
Ko te kāinga te pokapū o ngā mahi kai a te Māori. Ka tae mai rātou i te tau 1300.
### New article
https://teara.govt.nz/mi/te-mahi-kai/page-1
        Nō te takiwā o ngā tau 1250 – 1300 AD ka tae ngā tīpuna. He kōrero nā James Belich.
"""


def test_normalize_lowercases_and_strips_punctuation():
    assert normalize("Ko  te Māori, “rā”.") == "ko te māori rā"


def test_drop_urls_removes_url_lines_and_sentences_mentioning_them():
    sents = ["https://a.nz/x", "kei https://a.nz/x tēnei", "kāore he hononga"]
    assert drop_urls(sents) == ["kāore he hononga"]


def test_clean_sentence_removes_english_words_and_digits():
    assert clean_sentence("Nō te tau 1250 AD ka tae mai.", {"ad"}) == "nō te tau ka tae mai"


def test_clean_corpus_end_to_end():
    sentences, stats = clean_corpus(SAMPLE)
    assert sentences == [
        "ko te kāinga te pokapū o ngā mahi kai a te māori",
        "ka tae mai rātou i te tau",
        "nō te takiwā o ngā tau ka tae ngā tīpuna",
        "he kōrero nā",
    ]
    assert stats["after_dropping_urls"] == 4
    assert stats["english_word_types"] >= 3  # ad, james, belich
