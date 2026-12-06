# compila-ptof

Tools to fill a school's PTOF (Piano Triennale dell'Offerta Formativa) on the Ministry's SIDI
portal from Claude's built-in browser: a guard that blocks anything that saves, deletes, imports
or publishes unless one step of a plan allows it, a crawler that maps every page of the PTOF app,
a filler that sets values through the page's own controls and reads them back, and a structural
map of the portal.

*Strumenti per compilare il PTOF di una scuola sul portale SIDI dal browser integrato di Claude.
Non è un prodotto del Ministero dell'Istruzione e del Merito né è collegato ad esso.*

The landing page, in Italian and English: [site/index.html](site/index.html) (not published yet).
Before using it, read [responsible use](docs/responsible-use.md).

## Status

Step 1 of 3: the engine. It is **not usable end to end yet**:

1. **Engine** (this repository): the in-page guard, crawler and filler; the paste and loader; the
   run record; fingerprints and drift; the portal's structure.
2. **School pack**: the format that says, for one school, which value goes in which box and which
   facts to ask the head teacher; and a generator that drafts a pack from the school's own PTOF and
   its RAV (public on Scuola in Chiaro). Not here yet.
3. **Plugin**: the Claude plugin that runs a pack with the engine.

The engine was built and tested on one school's PTOF 2025-2028 (update 2026/27), December 2026.

## Layout

    motore/sidi.js       the guard and the page readers (SIDI.*)
    motore/crawl.js      the crawler (SIDI.crawl, the catalogue in localStorage, its export)
    motore/compila.js    the filler (COMPILA.*)
    motore/dove.js       where the pane is, what to do next
    motore/sidi_paste.py the scripts ready to paste, and the loader that keeps them in the page
    motore/scuola.py     where the engine finds the school: $PTOF_SCUOLA, else ./scuola/
                         (a folder with scuola.json: {"codice": "<codice meccanografico>", "nome": "…"})
    motore/corsa.py      the run record: entry by entry, resume, the note when a run stops
    motore/impronte.py   fingerprints (the Ministry's form apart from the school's data), drift,
                         menu and attachment readers, the text export's rebuild
    motore/mappa/        the portal's structure, one JSON per page (see mappa/README.md)
    motore/test_*.py     tests on fake pages, offline

## Rules the engine keeps

- Nothing on the portal is called directly: no fetch, no XHR. On this portal a GET can write.
- Every save, deletion, import and publication is blocked unless a one-shot allow covers exactly
  that click; the person signs in to SIDI themselves, and publishing needs their explicit yes.
- Before filling a page the filler compares the page's fingerprint with the map's: if the
  Ministry changed the form, the run stops.

## Tests

    python3 -m pip install playwright && python3 -m playwright install chromium
    mkdir -p scuola && echo '{"codice": "PROVA", "nome": "Scuola di prova"}' > scuola/scuola.json
    python3 motore/test_crawl.py
    python3 motore/test_compila.py

## Private terms

`motore/private_terms.py` holds text to a list kept outside the repository
(`~/.config/compila-ptof/private-terms.txt` or `$PTOF_PRIVATE_TERMS`): names, codes, anything that
must never be committed.

## Contributing, security, notices

[CONTRIBUTING.md](CONTRIBUTING.md) (no school's data, ever; never test on a real school's plan),
[SECURITY.md](SECURITY.md) (report privately), [NOTICE.md](NOTICE.md) (not official; where the map
comes from).

## Licence

MIT, see [LICENSE](LICENSE).
