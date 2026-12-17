"""English translations for the map's words: the source file (translations/te-ara-tsne.yaml) and
the JSON the web app loads. The format is explained at the top of the source file.
"""

from __future__ import annotations

from dataclasses import dataclass

STATUSES = ("draft", "reviewed")
KEYS = {"english", "proper", "name", "check"}


class SpecError(ValueError):
    """The translations file is malformed or does not match the map."""


@dataclass
class Translation:
    word: str
    english: str | None = None  # the whole gloss; senses separated by ";"
    proper: bool = False
    about: str | None = None  # a proper noun's description
    name: str | None = None  # how to write a proper noun
    check: bool = False  # the drafter was unsure

    @property
    def short(self) -> str | None:
        """The map label: the first sense of the gloss."""
        if not self.english:
            return None
        return self.english.split(";")[0].strip()


def display_name(word: str) -> str:
    """ngāti_kahu -> Ngāti Kahu."""
    return " ".join(part[:1].upper() + part[1:] for part in word.split("_"))


def parse_entry(word: str, value) -> Translation:
    if isinstance(value, str):
        if not value.strip():
            raise SpecError(f"{word}: empty translation")
        return Translation(word, english=value.strip())
    if not isinstance(value, dict):
        raise SpecError(f"{word}: expected a gloss or a mapping, got {value!r}")
    unknown = set(value) - KEYS
    if unknown:
        raise SpecError(f"{word}: unknown keys {sorted(unknown)}")
    check = value.get("check", False)
    if check is not True and check is not False:
        raise SpecError(f"{word}: check must be true or false")
    if "proper" in value:
        if "english" in value:
            raise SpecError(f"{word}: a proper noun has no english gloss")
        proper = value["proper"]
        if proper is True:
            about = None
        elif isinstance(proper, str) and proper.strip():
            about = proper.strip()
        else:
            raise SpecError(f"{word}: proper must be a description or true")
        name = value.get("name")
        if name is not None and not (isinstance(name, str) and name.strip()):
            raise SpecError(f"{word}: name must be text")
        return Translation(word, proper=True, about=about, name=(name or display_name(word)).strip(), check=check)
    if "name" in value:
        raise SpecError(f"{word}: name is only for proper nouns")
    english = value.get("english")
    if english is not None and not (isinstance(english, str) and english.strip()):
        raise SpecError(f"{word}: english must be text")
    if english is None and not check:
        raise SpecError(f"{word}: no english, proper or check")
    return Translation(word, english=english.strip() if english else None, check=check)


def read_translations(spec: dict, words: list[str]) -> tuple[str, list[Translation]]:
    """The status and one translation per map word, in the map's order."""
    status = spec.get("status")
    if status not in STATUSES:
        raise SpecError(f"status must be one of {', '.join(STATUSES)}")
    entries = spec.get("words") or {}
    if not isinstance(entries, dict):
        raise SpecError("words must be a mapping")
    missing = [w for w in words if w not in entries]
    extra = sorted(set(entries) - set(words))
    if missing or extra:
        raise SpecError(
            "translations do not match the map:"
            + (f" missing {', '.join(missing[:20])}" + (" ..." if len(missing) > 20 else "") if missing else "")
            + (f" not on the map {', '.join(map(str, extra[:20]))}" if extra else "")
        )
    return status, [parse_entry(w, entries[w]) for w in words]


def to_json(t: Translation) -> dict:
    """The web app's entry: only the fields that are set."""
    out: dict = {}
    if t.proper:
        out["name"] = t.name
        if t.about:
            out["about"] = t.about
    elif t.english:
        out["en"] = t.english
        if t.short != t.english:
            out["short"] = t.short
    if t.check:
        out["check"] = True
    return out
