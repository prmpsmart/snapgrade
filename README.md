# SnapGrade

Generate, scan, and grade multiple-choice exams — without a Scantron machine.

SnapGrade turns a stack of filled-in answer sheets into scored, exportable results in
minutes: print sheets with a barcode/QR baked in, scan or photograph them once filled
out, and get back per-question, per-student results as Excel — no proprietary
hardware, no per-sheet licensing, no manual bubble-counting.

*An independent portfolio project — built solo, from scratch, with public libraries
only.*

> **Status:** early — the UI shell, theming system, and screen layouts are in place;
> the sheet-geometry engine, OMR grading pipeline, and Excel import/export are built
> and validated against a test fixture (see [Architecture](docs/architecture.md));
> wiring the UI to that logic is next. See [Roadmap](#roadmap) below for exactly
> what's live vs. planned.

## Why this exists

Grading multiple-choice exams by hand doesn't scale, and dedicated OMR/Scantron
hardware is expensive, proprietary, and often locked to one paper format. SnapGrade is
the middle ground: any printer, any scanner or phone camera, and a small desktop app
that handles sheet design, optical mark recognition, and results export end to end.

## How it works

Two modes share one generate → grade → export pipeline:

- **Anonymous** — no student data at generation time. Each sheet gets a sequential ID
  encoded in a barcode; grading matches results back to that ID only.
- **Roster** — import a student list first (Excel). Each sheet is prefilled with a
  student's name/ID, and the barcode encodes their student ID instead.

1. **Generate** — fill in exam details (or import a roster for bulk prefilled sheets)
   and produce print-ready sheets. Bubble-grid layout (columns, rows, bubble size) is
   computed automatically from the question/option counts — never shrunk below a
   fillable size, never overflowing the page. Sheets export as individual PDFs or as
   one combined, multi-page PDF for a whole batch/roster in a single print job.
2. **Grade** — upload a correction matrix (Excel) and the scanned/photographed sheets.
   Each sheet's barcode resolves its identity, its QR resolves the exact grid layout to
   expect, and every bubble is classified by ink-fill ratio — calibrated against
   measured data, not guesses. Anything ambiguous (two filled options on one question)
   is flagged for review, never silently guessed.
3. **Export** — one Excel file with per-question results and totals, merged with
   roster data if provided.

Full walkthrough with screens: **[Usage Guide](docs/usage.md)**.
Design decisions and how the OMR pipeline was actually calibrated:
**[Architecture](docs/architecture.md)**.

## Screens

- **Generate** — Anonymous/Roster mode toggle, sheet form, roster import, sheet
  preview.

  ![Generate screen](docs/screenshots/generate.png)

- **Grade** — correction-matrix upload, scanned-sheet upload (folder of images or a
  single PDF), optional roster import, results table, export action.

  ![Grade screen](docs/screenshots/grade.png)

## Tech stack

| Concern | Library |
|---|---|
| Desktop UI | PySide6 |
| Icons | qtawesome |
| OMR / barcode decoding | OpenCV, pyzbar |
| Sheet generation (QR/barcode) | qrcode, python-barcode |
| Print-ready PDF export | ReportLab |
| Excel import/export | openpyxl |
| Packaging | uv |

## Getting started

```bash
uv sync
uv run snapgrade
```

(or `uv run python -m snapgrade`)

## Theming

Five built-in themes — Paper (default), Graphite, Meadow, Chalkboard, Dusk —
switchable live from the sidebar. All are generated from one token set + one QSS
template (`src/snapgrade/ui/theme.py`), so adding a new theme is a new set of color
values, not a new stylesheet.

## Project structure

```
src/snapgrade/
├── app.py                    # QApplication bootstrap / entry point
├── ui/                        # desktop UI — theming, reusable widgets, screens
├── sheets/                     # sheet geometry, specs, mockup renderer, QR/barcode codecs
└── grading/                     # OMR grader, code decoding, bubble classification
```

See [Architecture](docs/architecture.md) for what each package actually does and why
it's shaped this way.

## Roadmap

1. ~~UI foundation~~ — theming, reusable widgets, Generate/Grade screen layouts.
2. ~~Sheet geometry + generation~~ — dynamic bubble-grid layout, barcode/QR design,
   print-ready PDF export.
3. ~~OMR grading core~~ — identity/metadata decoding, ink-ratio bubble classification,
   validated against a calibration fixture.
4. ~~Excel I/O~~ — roster import (prefill at generation, ID matching at export),
   correction-matrix import, and a Summary + per-question Detail results export.
5. Wire the UI to the generation/grading engines (currently static screens) — the one
   remaining piece connecting the built engines to the app.

## Docs

- **[Usage Guide](docs/usage.md)** — the end-to-end workflow, screen by screen.
- **[Architecture](docs/architecture.md)** — how the sheet-geometry engine and OMR
  pipeline actually work, including the real calibration data behind the grading
  thresholds.
