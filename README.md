# Relatively Good Regulation site source

Source for [relativelygoodregulation.org](https://relativelygoodregulation.org), working notes by Will Brooke. The site is built with [Quarto](https://quarto.org) from plain Markdown (`.qmd`) files and published by GitHub Pages.

## What's here

| Path | Page |
|---|---|
| `index.qmd` | Cover |
| `contents.qmd` | Contents |
| `short-form.qmd` | The short form |
| `try/small-jobs/index.qmd` | Small jobs |
| `watch/index.qmd` | Watch |
| `use/index.qmd` | Use it: why bother with the short form, when to skip it, and what to add |
| `rgr.qmd` | Relatively Good Regulation: the core statement (working draft) |
| `try/index.qmd` | Try it exercises |
| `notes/index.qmd` | Working notes, newest first. Generates the notes feed at `/notes/index.xml` |
| `notes/earn-permission/index.qmd` | The working note "What Would It Take to Earn Permission to Proceed?" (web page and PDF) |
| `notes/who-decides/index.qmd` | The commentary "Who Decides What Gets Verified?" (web page, no DOI) |
| `notes/delegation-assurance/index.qmd` | The working note "Assuring one delegation" (web page and PDF) |
| `notes/which-saturday/index.qmd` | The working note "Two Ways to Book the Wrong Room" (web page and PDF) |
| `cases/index.qmd` | Tests: the small experiments behind the note |
| `reading.qmd` | Reading: the sources behind the notes and what was taken from each |
| `help.qmd` | Help wanted: the places Will could use outside help, shortest first |
| `records.qmd` | Versions and records: what is frozen and citable, what is live, and how versions work |
| `glossary.qmd` | Glossary: the borrowed assurance terms and what they mean here |
| `cases/calendar-review.qmd` | The calendar-review walkthrough; its script and styles are in `cases/calendar-review/` |
| `cases/study-1-protocol.qmd` | The open Study 1 protocol and Study 2 specification behind the walkthrough |
| `cases/cafe-gate.qmd` | The café date check (Study 2, Stage A); its records are a zip in `cases/cafe-gate/`. `gate.js` is a JavaScript port of the Python gate for the live demo at the top of the page, and `two-checks-record.js` holds the v0.4 record the demo runs on. `parity-test.js` checks `gate.js` against the recorded Python results, against `gate.py` from the zip run on all 38 fixtures, and at every read time the demo's slider can show; it runs before every build (`node cases/cafe-gate/parity-test.js`) |
| `cases/flight-v03.qmd` | The flight contract v0.3 near-miss rule; its records are a zip in `cases/flight-v03/` |
| `contract.qmd` | The generic delegation contract template, linked from the Reading page |
| `about.qmd` | About and contact |
| `404.qmd` | Page-not-found page |
| `_quarto.yml` | Site settings and navigation |
| `_latest.md` | Latest cover note. Update the single entry on Friday. |
| `april.css`, `stories.css` | April pages, navigation and Small jobs |
| `theme.scss` | Fonts and layout shared by both modes |
| `theme-light.scss`, `theme-dark.scss` | Colours for light and dark mode |
| `pdf-links.lua` | Turns links between pages into full web addresses in the PDF |
| `.github/workflows/publish.yml` | Checks and publishes the committed `_site` build on every push to `main` |
| `count.html` | Page-view counter (GoatCounter, no cookies), added to every page |

## Editing and previewing

1. Use Quarto 1.7.32, the version used for the committed build.
2. From this folder, run:

   ```powershell
   quarto preview --to html
   ```

   A browser opens, and it reloads every time a file is saved.
3. Edit the `.qmd` files in any text editor.

Pushes to `main` publish the committed `_site` build. The publish workflow checks it against `_site-manifest.json` first. For site-only changes, render with `quarto render --to html` and preserve the published PDFs in `_site` when updating the committed build.

## Notes and versions

- Each note's front matter carries `date:` and `version:`. The line under the title repeats them, so update both together.
- The first posted version of a note has no version history. From the second version on, add a **Version history** table at the bottom with one row per published version.
- A note keeps one web address. Each version deposited on Zenodo is the frozen copy of that version, and its DOI goes in the line under the title.
- Each note is also built as a PDF from the same file. The `format:` block in the note's front matter controls it.
- To add a note, make a new folder under `notes/` with an `index.qmd`. It appears in the Notes list and RSS feed automatically.
- Link to other pages of the site from the project root, for example `/cases/index.qmd`, so the links also work in the PDF.
