# Security

Compila PTOF fills a school's PTOF on the Ministry's SIDI portal from Claude's built-in browser, with the
school's own sign-in, and can publish it. A flaw here can save, delete or publish something a school
didn't decide, so please report it privately.

## How to report

Use GitHub's private vulnerability reporting:
[Security tab, "Report a vulnerability"](https://github.com/liammaher/compila-ptof/security/advisories/new).
Please don't open a public issue or pull request for a vulnerability, and don't put a school's real data
in a report: made-up values show the problem just as well.

This is a free, volunteer-run project. There is no bounty and no guaranteed response time, but every
report is read.

## What counts

- **The guard (`motore/sidi.js`):** any save, deletion, import, publication, fetch or XHR it lets through
  without a one-shot allow for exactly that; an allow that outlives its one click.
- **The filler (`motore/compila.js`):** publishing without the head teacher's «sì» given in the chat;
  filling a page whose fingerprint doesn't match the map; writing to another school's or another
  year's plan.
- **The loader (`motore/sidi_paste.py --carica`):** running a script whose bytes don't match their
  checksum.
- **Data:** a password, a session token or a school's answers reaching a report, a note or a log.

## What doesn't

- An attacker who already controls the computer or the SIDI account.
- The portal itself: report its flaws to the SIDI help desk.
- A Claude session that someone lets read a page or a file they were told to keep private.

## Supported versions

The latest commit on `main` only.
