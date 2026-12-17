"""
Numbers for the reports' inline Python (PythonTeX; \\usepackage{pmnumbers}), after controlled-generation-for-ocr's
reports/values.py. Every number, name and word a report prints comes from here: the numbers.json a DVC stage wrote
(outputs/<item>/numbers.json), never typed into the .tex.

    N["themes/te-ara-tsne"]["themes_count"]

N[item] is outputs/<item>/numbers.json's "numbers". Each item a report reads is recorded, and \\provenance
(pmnumbers.sty) prints a table of them: the DVC stage that wrote it, its hash in dvc.lock, and the sources
numbers.json lists, so every number in the PDF leads back to a run. Standard library + PyYAML (the LaTeX
container has both).

Formatters (each returns LaTeX): n integer, f fixed decimals, pct share as a percentage (no % sign).
Text: tex escapes, word prints a vocabulary word (phrase tokens with spaces), code, inline (`spans` as code).

The pipeline's definition: P is params.yaml; stages() lists dvc.yaml's stages with their commands, inputs
and outputs resolved (${...} filled in from params.yaml), so a report describes the pipeline as it is.
"""
import re
import json
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[1]
OUTPUTS = REPO / "outputs"


class Numbers:
    """Lazy {item: numbers} over outputs/**/numbers.json; remembers which items were read."""

    def __init__(self, root=OUTPUTS):
        self.root = root
        self.used = {}

    def __getitem__(self, item):
        if item not in self.used:
            path = self.root / item / "numbers.json"
            if not path.is_file():
                have = sorted(str(p.parent.relative_to(self.root)) for p in self.root.glob("**/numbers.json"))
                raise KeyError(f"no {path} (have: {', '.join(have)}); run make repro")
            self.used[item] = json.loads(path.read_text(encoding="utf-8"))
        return self.used[item]["numbers"]

    def provenance(self):
        """[(item, stage, lock hash, sources)] for every item read, from dvc.lock's outs."""
        lock = yaml.safe_load((REPO / "dvc.lock").read_text(encoding="utf-8"))
        owner = {}
        for stage, entry in lock.get("stages", {}).items():
            for o in entry.get("outs", []):
                owner[o["path"]] = (stage, o.get("md5", "?"))
        rows = []
        for item, data in sorted(self.used.items()):
            rel = (self.root / item).relative_to(REPO)
            stage, md5 = "not in dvc.lock", ""
            for p in [rel, *rel.parents]:  # the out that holds this folder
                if str(p) in owner:
                    stage, md5 = owner[str(p)]
                    break
            rows.append((item, stage, md5, data.get("sources", [])))
        return rows


N = Numbers()


# ---- the pipeline's definition (dvc.yaml, params.yaml)

P = yaml.safe_load((REPO / "params.yaml").read_text(encoding="utf-8"))


def param(dotted):
    """A value from params.yaml: param("stages.word2vec.window") -> 5."""
    value = P
    for key in dotted.split("."):
        value = value[key]
    return value


def resolve(text):
    """Fill dvc.yaml's ${stages.x.y} references from params.yaml."""
    return re.sub(r"\$\{([^}]+)\}", lambda m: str(param(m.group(1).strip())), str(text))


def _entries(items):
    """dvc.yaml outs/metrics: plain paths or {path: {cache: false}}, as (path, options)."""
    for item in items or []:
        if isinstance(item, dict):
            (path, opts), = item.items()
            yield resolve(path), opts or {}
        else:
            yield resolve(item), {}


def stages():
    """dvc.yaml's stages, in order, resolved: name, cmd, module, deps, outs [(path, in_git)], metrics, frozen."""
    spec = yaml.safe_load((REPO / "dvc.yaml").read_text(encoding="utf-8"))["stages"]
    out = []
    for name, st in spec.items():
        cmd = " ".join(resolve(st["cmd"]).split())
        m = re.search(r"-m (\S+)", cmd)
        out.append({
            "name": name,
            "cmd": cmd,
            "module": m.group(1) if m else "",
            "deps": [resolve(d) for d in st.get("deps", [])],
            "params": st.get("params", []),
            "outs": [(path, opts.get("cache", True) is False) for path, opts in _entries(st.get("outs"))],
            "metrics": [path for path, _ in _entries(st.get("metrics"))],
            "frozen": bool(st.get("frozen")),
        })
    return out


def stage(name):
    return next(s for s in stages() if s["name"] == name)


# ---- numbers

def n(x):
    """An integer, thousands separated: n(3560) -> 3{,}560."""
    return f"{int(round(x)):,}".replace(",", "{,}")


def f(x, digits=3):
    """Fixed decimals: f(0.05612) -> 0.056."""
    return f"{x:.{digits}f}"


def pct(x, digits=0):
    """A share as a percentage, without the % sign: pct(0.55) -> 55."""
    return f(100 * x, digits)


# ---- text

_SPECIAL = {
    "\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_",
    "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
}


def tex(text):
    """Escape text for LaTeX (UTF-8 passes through: the reports are compiled with LuaLaTeX)."""
    return "".join(_SPECIAL.get(ch, ch) for ch in str(text))


def word(w):
    """A vocabulary word as printed: phrase tokens (ngāti_porou) with spaces."""
    return tex(w.replace("_", " "))


def words(ws):
    return ", ".join(word(w) for w in ws)


def code(text):
    return r"\code{" + tex(text) + "}"


def inline(text):
    """Escape text whose `backtick spans` are code (the style of pumotomoto.themes.describe_pass)."""
    parts = str(text).split("`")
    return "".join(code(p) if i % 2 else tex(p) for i, p in enumerate(parts))


def provenance_table():
    """The LaTeX table \\provenance prints."""
    col = r">{\raggedright\arraybackslash\footnotesize}p"
    out = [r"\begin{longtable}{@{}" + col + "{4.4cm}" + col + "{3.6cm}" + col + "{7.4cm}@{}}", r"\toprule",
           r"\sffamily\bfseries Numbers from & \sffamily\bfseries DVC stage (hash in dvc.lock) "
           r"& \sffamily\bfseries Its sources \\", r"\midrule"]
    tt = lambda x: r"\code{" + tex(x).replace("/", r"/\allowbreak{}") + "}"
    for item, stage, md5, sources in N.provenance():
        src = ", ".join(tt(x) for x in sources) or "none listed"
        out.append(f"{tt('outputs/' + item + '/numbers.json')} & {tt(stage)}\\newline {tt(md5[:8]) if md5 else ''} "
                   f"& {src} \\\\")
    out += [r"\bottomrule", r"\end{longtable}"]
    return "\n".join(out)


# ---- source files (for reports about the code: line numbers found at build time, never typed)

_SOURCES = {}


def source(path):
    """A repository file's lines (path relative to the repository root)."""
    if path not in _SOURCES:
        _SOURCES[path] = (REPO / path).read_text(encoding="utf-8").splitlines()
    return _SOURCES[path]


def lines(path):
    """How many lines a file has."""
    return len(source(path))


def where(path, needle, nth=1):
    """The line number of the nth line of path containing needle; fails the build if there is none."""
    found = [i + 1 for i, line in enumerate(source(path)) if needle in line]
    if len(found) < nth:
        raise ValueError(f"{needle!r} not found in {path} (the report needs updating)")
    return found[nth - 1]


def loc(path, needle, nth=1):
    """file:line in code font, e.g. \\code{web/src/lib/About.svelte:65}."""
    return code(f"{path}:{where(path, needle, nth)}")
