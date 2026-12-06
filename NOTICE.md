# Notices

## This project

MIT, see [LICENSE](LICENSE).

## Not official

This project is not affiliated with, endorsed by or sponsored by the Ministero dell'Istruzione e del
Merito (MIM) or any school. "SIDI", "PTOF", "RAV" and "Scuola in Chiaro" name the services and
documents the software works with. It fills in forms on the portal with the school's own sign-in and
stops before publishing unless the head teacher says «sì» in the chat; it is not advice on what a PTOF
should say. Check the official sources before acting.

## Third-party material in this repository

What is here that others published, where it came from, and what is known about reusing it
(checked 2026-12-06). "Not checked" means nobody has read the terms yet, not that they allow or forbid it.

| What | Where | Source | Terms |
|---|---|---|---|
| The structure of SIDI's PTOF app (2025-2028): each page's fields, labels, limits, options, checklist voci, actions and the messages its Salva shows | `motore/mappa/` | Read by program (`motore/crawl.js`) from the portal with one school's own sign-in, read only, December 2026; every value, tick, count, list row, name and code of that school taken out | The portal's terms on automated access: not checked. The engine never sends a request of its own to the portal: it uses the page's menus and controls, and blocks every save, deletion, import and publication the plan doesn't allow |
| The Guida Operativa of the PTOF platform | Not included; cited by page number in comments | Ministero dell'Istruzione e del Merito, published in SIDI under Documenti, manuali, FAQ | Not checked; not copied here |

## If you hold rights in any of this

If something here is yours and you want it credited, changed or removed, open an issue on the repository.
