# SnapGrade

A desktop app for generating multiple-choice answer sheets, grading scanned/photographed
sheets with OMR (optical mark recognition), and exporting results — built from scratch with
PySide6 and only public libraries.

SnapGrade is an independent portfolio project, built standalone from public libraries only.

> **Status:** early — the UI shell, theming system, and screen layouts are in place; sheet
> generation, OMR grading, and Excel import/export are not wired up yet. See
> [Roadmap](#roadmap) below.

## What it does (once complete)

Two modes sharing one generate → grade → export pipeline:

- **Anonymous** — each sheet gets a random sheet ID encoded as a barcode/QR; grading
  matches results back to that ID only.
- **Roster** — import a student list first (Excel); each sheet is prefilled with a
  student's name/ID, and results are merged back into the roster on export.

Workflow:

1. **Generate** — fill in exam details (or import a roster for bulk prefilled sheets) and
   produce print-ready PDF answer sheets.
2. **Grade** — upload a correction matrix (Excel) and the scanned/photographed sheets;
   SnapGrade reads each sheet's barcode, detects marked bubbles, and scores it against the
   correction matrix. An optional roster import at this stage matches detected student IDs
   to names for the export.
3. **Export** — a single Excel file with per-question results and totals (merged with
   roster data, if provided).

## Screens

- **Generate** — Anonymous/Roster mode toggle, sheet form, roster import, sheet preview.
- **Grade** — correction-matrix upload, scanned-sheet upload (folder of images or a single
  PDF), optional roster import, results table, export action.

_(Screenshots coming once the screens are wired to real data.)_

## Tech stack

- **PySide6** — desktop UI
- **qtawesome** — icons
- **OpenCV + pyzbar** — OMR and barcode/QR reading (grading phase)
- **ReportLab + qrcode** — sheet generation (generation phase)
- **openpyxl** — Excel import/export
- **uv** — dependency management and packaging (Python 3.13.3)

## Getting started

```bash
uv sync
uv run snapgrade
```

(or `uv run python -m snapgrade`)

## Theming

Five built-in themes — Paper (default), Graphite, Meadow, Chalkboard, Dusk — switchable
live from the sidebar. All are generated from one token set + one QSS template
(`src/snapgrade/ui/theme.py`), so adding a new theme is a new set of color values, not a
new stylesheet.

## Project structure

```
src/snapgrade/
├── app.py                  # QApplication bootstrap / entry point
└── ui/
    ├── theme.py             # design tokens, QSS template, theme registry
    ├── assets.py             # icon loading (qtawesome)
    ├── widgets/               # reusable, theme-aware widgets (buttons, cards, inputs, ...)
    ├── shell/                 # sidebar, topbar, app shell + navigation
    └── screens/                # Generate and Grade screens
```

## Roadmap

1. ~~UI foundation~~ — theming, reusable widgets, Generate/Grade screen layouts.
2. Sheet generation/rendering (PDF, barcode/QR).
3. Sheet grading (OMR).
4. Student-data import (roster) — prefill at generation, ID matching at export.
5. Correction-matrix import.
