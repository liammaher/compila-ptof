# Contribuire / Contributing

Compila PTOF resta aggiornato grazie alle scuole che lo usano: nulla è ospitato, quindi richieste e
segnalazioni arrivano come issue e pull request. Prima, leggi l'[uso responsabile](docs/responsible-use.md).

Compila PTOF stays current through the schools that use it: nothing is hosted, so requests and reports
come in as issues and pull requests. First, read [responsible use](docs/responsible-use.md).

## Senza scrivere codice / Without writing code

- **Vorrei usarlo nella mia scuola / I'd like to use it at my school:** the
  [issue form](https://github.com/liammaher/compila-ptof/issues/new/choose). No names, no school codes.
- **Il portale è cambiato / The portal changed:** when a run stops because a page is no longer as
  mapped, the same page has a form for it. Structure only (the page, the fields' names and labels),
  never a value the school wrote.
- **Sicurezza / Security:** privately, as [SECURITY.md](SECURITY.md) says.

## Changing the code or the map

**The portal has one real copy of each school's PTOF.** There is no practice draft: never test a choice,
a Salva or anything else on a real school's plan. Changes to the filler are tested on fake pages
(`motore/bench/`, the tests below); choices are tried on offline copies of the pages, never on the portal.

**The map is data.** `motore/mappa/` is what `motore/crawl.js` reads from the portal, with every value of
the school taken out. A changed page is re-crawled, not edited by hand; its fingerprint (`motore/impronte.py`)
tells a change in the Ministry's form from what a school wrote.

**No school's data, ever.** Not in code, comments, tests, fixtures, issues or commits: no names, codici
meccanografici, addresses, projects or answers. Keep your own private-terms list
(`~/.config/compila-ptof/private-terms.txt`, see `motore/private_terms.py`) and check against it before
you push.

**Italian for the head teacher.** What she reads is in Italian, as tu, with no software words. Comments,
docs for contributors and the engine's own messages (which Claude reads) stay in English.

**What never changes.** The engine sends no request of its own to the portal, never presses Pulisci,
Importa or Elimina outside a step the plan names, and never publishes without the head teacher's «sì»
in the chat.

**Tests** (offline, Playwright's Chromium, headless; no network, no portal):

```sh
python3 -m pip install playwright && python3 -m playwright install chromium
python3 motore/test_crawl.py
python3 motore/test_compila.py
```
