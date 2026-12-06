# The portal's structure

One JSON per page or detail form of SIDI's PTOF app (2025-2028), as crawl.js reads it, with the
school's data taken out: no values, ticks, counts, list rows, notes, attached files, the school's
own reti, percorsi and RAV pairs, or plessi codes (written CODICE).

- `pagine.json`: every page in portal order, with how to open it in the pane.
- `pagine/<key>.json`: the page's fields (`campi`: name `n`, kind `k`, label `l`, group `g`,
  required `req`, limit `max`, options `opt`, a choice's value `v`, row names `righe`), its
  checklist voci (`voci`), actions (`azioni`), hidden inputs and table headers. `fp` is its
  fingerprint as exported; `fpScuola` says whether it equals the fingerprint of the page as the
  school saw it (false: the form showed some of the school's data, such as a plesso code).
- `salva.json`: the messages each page's own Salva shows when a rule is not met, tried offline.
