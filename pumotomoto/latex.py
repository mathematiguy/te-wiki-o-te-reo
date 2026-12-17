"""Writing LaTeX: escaping text for the reports the stages generate (compiled by `make reports`)."""

from __future__ import annotations

_SPECIAL = {
    "\\": r"\textbackslash{}",
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}


def tex(text: object) -> str:
    """Escape text for LaTeX (UTF-8 passes through: the reports are compiled with LuaLaTeX)."""
    return "".join(_SPECIAL.get(ch, ch) for ch in str(text))


def word(w: str) -> str:
    """A vocabulary word as printed: phrase tokens (ngāti_porou) shown with spaces."""
    return tex(w.replace("_", " "))


def code(text: object) -> str:
    return r"\code{" + tex(text) + "}"


def inline(text: str) -> str:
    """Escape text whose `backtick spans` are code (the style of describe_pass)."""
    parts = str(text).split("`")
    return "".join(code(p) if i % 2 else tex(p) for i, p in enumerate(parts))
