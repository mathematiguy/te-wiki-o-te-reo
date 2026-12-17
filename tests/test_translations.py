"""Tests for the translations (pumotomoto/translations.py) and the published translations file."""

from pathlib import Path

import pytest
import yaml

from pumotomoto.themes import read_layout
from pumotomoto.translations import SpecError, display_name, parse_entry, read_translations, to_json

ROOT = Path(__file__).resolve().parent.parent


def test_plain_gloss_and_its_map_label():
    t = parse_entry("i", "at, in; (past tense)")
    assert (t.english, t.short, t.proper) == ("at, in; (past tense)", "at, in", False)
    assert to_json(t) == {"en": "at, in; (past tense)", "short": "at, in"}
    assert to_json(parse_entry("o", "of")) == {"en": "of"}


def test_proper_nouns_are_not_translated():
    t = parse_entry("ngāti_kahu", {"proper": "Far North iwi"})
    assert (t.proper, t.english, t.name, t.about) == (True, None, "Ngāti Kahu", "Far North iwi")
    assert to_json(parse_entry("kooti", {"proper": "Ringatū founder", "name": "Te Kooti"})) == {
        "name": "Te Kooti",
        "about": "Ringatū founder",
    }
    assert to_json(parse_entry("rua", {"proper": True})) == {"name": "Rua"}


def test_check_entries():
    assert to_json(parse_entry("x", {"english": "maybe", "check": True})) == {"en": "maybe", "check": True}
    assert to_json(parse_entry("x", {"check": True})) == {"check": True}


@pytest.mark.parametrize(
    "value, message",
    [
        ("", "empty"),
        ({}, "no english"),
        ({"english": "a", "proper": "b"}, "proper noun has no english"),
        ({"english": "a", "name": "A"}, "only for proper"),
        ({"proper": ""}, "description or true"),
        ({"english": "a", "colour": "red"}, "unknown keys"),
        ({"english": "a", "check": "yes"}, "true or false"),
        (3, "expected a gloss"),
    ],
)
def test_bad_entries(value, message):
    with pytest.raises(SpecError, match=message):
        parse_entry("w", value)


def test_every_map_word_needs_exactly_one_entry():
    with pytest.raises(SpecError, match="missing b"):
        read_translations({"status": "draft", "words": {"a": "x"}}, ["a", "b"])
    with pytest.raises(SpecError, match="not on the map c"):
        read_translations({"status": "draft", "words": {"a": "x", "c": "y"}}, ["a"])
    with pytest.raises(SpecError, match="status"):
        read_translations({"status": "done", "words": {"a": "x"}}, ["a"])


def test_display_name():
    assert display_name("ngāti_toarangatira") == "Ngāti Toarangatira"


def test_the_published_file_covers_the_map():
    spec = yaml.safe_load((ROOT / "translations/te-ara-tsne.yaml").read_text(encoding="utf-8"))
    words = [w.word for w in read_layout(ROOT / "web/public/data/te-ara-tsne.csv").words]
    status, translations = read_translations(spec, words)
    assert status in ("draft", "reviewed")
    assert len(translations) == len(words)
