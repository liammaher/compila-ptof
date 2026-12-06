#!/usr/bin/env python3
"""Where the school's files are: the one place the engine asks.

The engine (the page scripts, the question and plan engines, the catalogue's readers, the run record)
is the same for every school. What belongs to one school lives in its folder, laid out as the engine
reads it:

    scuola.json                          the school's facts (below)
    motore/dizionario_scuola.json       which guide section fills each box of its pages
    motore/domande/<guide>.py           the pre-flight questions, one module per guide
    motore/piano/<guide>.py             the plan's recipes, one module per guide
    motore/catalogo/pagine/*.json       its pages as crawled (fields, voci, fingerprints)
    motore/catalogo/drift.json          the last crawls
    motore/*.md                         notes the dictionary cites
    materiale/guida-compilazione/*.md    the guides: what to write on each page
    mappa-sidi.md                        the map of its portal

scuola.json: {"codice": the codice meccanografico picked in Scelta contesto, "nome": as said to the
user, "percorsi_nuovi" / "reti_nuove": {name: [question id, answer that creates it]} (piano),
"parole_chiave": [words pdf_check looks for]}.

The folder is, first found: $PTOF_SCUOLA; `scuola/` in the current folder (the user's PTOF folder,
where the skill runs); else the engine's own parent, when it holds a scuola.json (this repository,
or a plugin built with a school inside). A folder named by $PTOF_SCUOLA without scuola.json is an
error, never a silent fallback.

    python3 motore/scuola.py      the school found, or «manca» and where it looked (exit 1)
"""
import json
import os
import sys
from pathlib import Path

MOTORE = Path(__file__).resolve().parent     # the engine's motore/


def _radice():
    env = os.environ.get("PTOF_SCUOLA")
    if env:
        p = Path(env).expanduser().resolve()
        if not (p / "scuola.json").is_file():
            sys.exit(f"PTOF_SCUOLA={env}: no scuola.json there")
        return p
    qui = Path.cwd() / "scuola"
    if (qui / "scuola.json").is_file():
        return qui.resolve()
    return MOTORE.parent


RADICE = _radice()
PORTALE = RADICE / "portale"
GUIDE = RADICE / "materiale" / "guida-compilazione"
CATALOGO = PORTALE / "catalogo"
MAPPA = RADICE / "mappa-sidi.md"
SCHEDA = RADICE / "scuola.json"


def presente():
    return SCHEDA.is_file()


def fatti():
    """scuola.json, or {} when there is no school (the engine alone)."""
    return json.loads(SCHEDA.read_text()) if presente() else {}


def codice():
    return fatti().get("codice", "")


def dove():
    return f"cercata in $PTOF_SCUOLA, {Path.cwd() / 'scuola'}, {MOTORE.parent}"


def richiedi():
    """What can't run without a school (the questions, the plan, the loader) stops here, plainly."""
    if not presente():
        sys.exit(f"manca: nessuna scuola ({dove()})")


def monta(pacchetto, nome):
    """The school's modules of package `nome` (domande, piano) join the engine's: the package's
    __path__ gets the school's folder, so `from domande import Q` in a school module and
    importlib.import_module("domande.<guide>") work as if they sat beside the engine."""
    cartella = str(PORTALE / nome)
    if cartella not in pacchetto.__path__:   # first: a school module never resolves to the engine folder's
        pacchetto.__path__.insert(0, cartella)
    return cartella


# the school's motore/ holds dizionario.py: importable wherever the engine runs from
if str(PORTALE) not in sys.path:
    sys.path.insert(1, str(PORTALE))


if __name__ == "__main__":
    if not presente():
        print(f"manca: nessuna scuola ({dove()})")
        sys.exit(1)
    f = fatti()
    print(f"scuola: {f.get('nome', '?')} ({f.get('codice', '?')}), in {RADICE}")
