"""Cleaning the Māori-language text of Te Ara, as in notebooks/cleaning-te-ara.ipynb.

The steps, in order:

1. split each line into sentences with NLTK's sent_tokenize;
2. drop the "### New article" markers;
3. drop every sentence that contains one of the corpus's page URLs;
4. find English words (kupu pākehā) with taumahi.kupu_pākehā, over the whole corpus;
5. per sentence: lowercase, remove punctuation, remove the English words, remove digits,
   and collapse whitespace; keep non-empty sentences.

The notebook removed English words with one large regular expression (21 minutes on many cores);
removing whitespace-separated tokens that are in the English word set gives the same result.
"""

from __future__ import annotations

import re
import warnings
from collections import Counter
from collections.abc import Iterable
from unicodedata import category

ARTICLE_MARKER = "### New article"
URL_PATTERN = re.compile(r"http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\(\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+")


def split_sentences(text: str) -> list[str]:
    from nltk.tokenize import sent_tokenize

    return [s.strip() for line in text.split("\n") for s in sent_tokenize(line)]


def remove_punctuation(text: str) -> str:
    return "".join(ch for ch in text if category(ch)[0] != "P")


def normalize(text: str) -> str:
    text = re.sub(r"\s{2,}", " ", text)
    return remove_punctuation(text.lower())


def drop_urls(sentences: list[str]) -> list[str]:
    """Drop sentences containing any URL that starts a sentence somewhere in the corpus."""
    urls = {m.group(0) for s in sentences if (m := URL_PATTERN.match(s))}
    if not urls:
        return sentences
    any_url = re.compile("|".join(re.escape(u) for u in sorted(urls, key=len, reverse=True)))
    return [s for s in sentences if not any_url.search(s)]


def english_words(sentences: Iterable[str]) -> Counter:
    """Count the words taumahi classifies as English (kupu pākehā), ignoring macrons."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", SyntaxWarning)  # old-style regex strings in taumahi
        import taumahi

    return Counter(w for s in sentences for w in taumahi.kupu_pākehā(normalize(s), tohutō=False))


def clean_sentence(sentence: str, english: set[str]) -> str:
    tokens = [t for t in normalize(sentence).split() if t not in english]
    text = re.sub(r"\d+", "", " ".join(tokens))
    return re.sub(r"\s{2,}", " ", text).strip()


def clean_corpus(text: str) -> tuple[list[str], dict]:
    """The cleaned sentences, and counts describing each step (for the stage's log)."""
    sentences = split_sentences(text)
    stats = {"characters": len(text), "sentences": len(sentences)}
    sentences = [s for s in sentences if s != ARTICLE_MARKER]
    stats["after_dropping_markers"] = len(sentences)
    sentences = drop_urls(sentences)
    stats["after_dropping_urls"] = len(sentences)
    english = english_words(sentences)
    stats["english_word_types"] = len(english)
    stats["english_word_tokens"] = sum(english.values())
    cleaned = [c for s in sentences if (c := clean_sentence(s, set(english)))]
    stats["cleaned_sentences"] = len(cleaned)
    return cleaned, stats
