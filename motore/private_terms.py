"""The operator's private terms: a list kept outside every repository, one term per line, # for
comments. A text is held to it by line number, never by term, so a message can be logged.

The list is $PTOF_PRIVATE_TERMS, else ~/.config/compila-ptof/private-terms.txt.
"""
import os
import re
from pathlib import Path


def list_path():
    if os.environ.get("PTOF_PRIVATE_TERMS"):
        return Path(os.environ["PTOF_PRIVATE_TERMS"])
    return Path.home() / ".config" / "compila-ptof" / "private-terms.txt"


def load():
    """The terms, one per line (empty when there is no list)."""
    path = list_path()
    if not path.is_file():
        return []
    lines = (l.strip() for l in path.read_text().splitlines())
    return [l for l in lines if l and not l.startswith("#")]


def patterns(terms):
    """A term as a whole word (a number inside a hash doesn't count)."""
    return [re.compile(r"(?<![0-9A-Za-z])" + re.escape(t) + r"(?![0-9A-Za-z])", re.I) for t in terms]


def hits(text, terms, pats=None):
    """The 1-based line numbers of the list whose term is in text: as a whole word, or, for a long
    one, spaced out as a form prints a codice fiscale."""
    pats = pats if pats is not None else patterns(terms)
    flat = re.sub(r"\s+", "", text)
    return [i + 1 for i, p in enumerate(pats) if p.search(text) or (len(terms[i]) >= 9 and p.search(flat))]
