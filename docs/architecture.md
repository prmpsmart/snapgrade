# Architecture

How SnapGrade is put together, and why — the parts worth understanding if you're
reading the code rather than just running it.

## The core idea: one geometry, two consumers

A sheet's layout — where the header sits, how many columns the bubble grid needs, the
exact pixel center of question 47's option C — is computed by exactly one class:
[`SheetGeometry`](../src/snapgrade/sheets/geometry.py). It's a pure function of a
`SheetSpec` (question count, option count, sheet type) and a `Mode` (Anonymous/Roster).
No image, no drawing, no side effects — just numbers.

```python
geometry = SheetGeometry(spec, mode)
geometry.bubble_positions()  # -> [BubblePosition(question, option, center, radius), ...]
```

Two very different pieces of code build one of these:

- **`SheetMockupRenderer`** ([`sheets/mockup_renderer.py`](../src/snapgrade/sheets/mockup_renderer.py))
  constructs a `SheetGeometry` to know where to draw a printable sheet.
- **`SheetGrader`** ([`grading/grader.py`](../src/snapgrade/grading/grader.py)) decodes
  a sheet's metadata QR to learn its `(type, mode, q, opt)`, reconstructs the *exact
  same* `SheetGeometry`, and gets the exact same bubble positions back.

The grader never re-detects *where* a bubble is — it only classifies *what's drawn
there*. This matters because the two halves of the system (generate a sheet, read a
sheet back) are built and change independently over time; if each maintained its own
copy of the layout math, one changing without the other would silently misalign every
bubble on the page. Sharing the computation, not just the constants, makes that class
of bug structurally impossible instead of something to remember to keep in sync.

One consequence worth calling out: `SheetGeometry.qr_box()` and `.barcode_region()` are
`classmethod`s, not instance properties. They depend only on page-level constants
(margin, fixed QR size), not on a specific spec — deliberately, because the grader has
to find and decode the QR *before* it knows the spec, in order to learn the spec from
it. An instance property would have needed a `SheetGeometry` — which needs a spec — just
to find the thing that tells you the spec.

## Sheet layout: fixed cells, never shrunk

Early on, the bubble grid was laid out by taking the available space and dividing it by
however many rows were needed — which meant a sheet with enough questions could shrink
bubbles down to illegible size before ever running out of room. That's backwards for a
form a human has to fill in with a pencil.

`SheetGeometry` instead uses a **fixed physical row height** (28px at the mockup's
render resolution) and derives the column count from it: how many rows of that fixed
height fit the available height decides how many columns are needed, capped by how many
columns physically fit the page width for the sheet's option count (more options per
question → wider columns → fewer fit side by side). If a question/option combination
can't fit even at the maximum column count, `SheetGeometry` raises
`SheetTooDenseError` with the exact capacity, rather than silently degrading quality:

```python
SheetTooDenseError: 106 questions at 4 options don't fit this sheet format:
max is 105 questions (3 columns x 35 rows).
```

## Print output: the rendered image *is* the PDF page

`SheetMockupRenderer.render_pdf()` is the actual print-ready generator, and it's
deliberately simple: render the sheet exactly as before, then drop that single image
onto a full-page ReportLab canvas at real A4 size (`sheets/pdf_export.py`). No separate
vector redrawing of the grid, no per-sheet template/overlay compositing — the image
already *is* the exact, correct layout, so the PDF's only job is to be a printable
container for it.

A production system generating large batches of near-identical sheets (say, a few
hundred Roster copies that only differ by name/ID and a barcode) would do well to
render the constant parts once and stamp only the per-sheet barcode/QR/identity text
onto copies of that template — a real, worthwhile optimization at that scale. At this
project's scale it's unnecessary complexity: rendering each full sheet directly is fast
enough, and one code path (render → embed) is easier to reason about than two
(template-render + per-sheet-overlay + PDF-merge).

## OMR: how a filled-in sheet becomes a score

Two codes carry different information, deliberately split:

- A **linear barcode**, top-right, encodes only *identity* — a sequential number
  (Anonymous mode, counting up from a chosen start) or a student ID (Roster mode).
- A **QR code**, bottom-right, encodes only *metadata* — sheet type, mode, question
  count, option count — enough for the grader to reconstruct the exact `SheetGeometry`
  used to generate it, and to validate that against an uploaded correction matrix
  before it ever looks at a single bubble.

Each bubble is classified by **ink-fill ratio**, not a flat pixel count: crop the
bubble's circle, convert to HSV, and measure what fraction of pixels inside the circle
are dark. A ratio-based measure is far more tolerant of scan lighting and exposure
variance than a fixed pixel-count threshold would be.

The fill threshold wasn't guessed — it was measured. A test fixture
(`debug-marks.png`, rendered with known marks at known questions) gave real numbers:

| Mark state | measured ink ratio |
|---|---|
| empty (unmarked) | ~0.22 |
| crossed-out (an X over an empty bubble) | ~0.42 |
| partial fill | ~0.53 |
| full, deliberate fill | ~1.00 |

The first assumption — "a crossed-out mark is mostly empty, so it'll read as blank" —
was wrong; the X's two lines carry more ink than expected. The fill threshold sits at
**0.8**, comfortably above both a crossed mark and a partial fill, so only a genuinely,
deliberately filled bubble counts as a selected answer. Two filled options on one
question is flagged `AMBIGUOUS` and never guessed at; a filled option that's later
crossed out correctly resolves back to a clean single answer, not a false ambiguous
flag — a real scenario ("I changed my mind and crossed out my first pick") this exact
fixture was built to catch.

## Theming: one token set, one template, five looks

The desktop UI's five themes (`src/snapgrade/ui/theme.py`) all render from a single QSS
`string.Template`, filled in with a different `ThemeTokens` dataclass per theme. Adding
a sixth theme is a new set of color values, not a new stylesheet to hand-maintain —
and every widget in `src/snapgrade/ui/widgets/` is a thin class that exists purely as a
QSS selector target (`class Card(QFrame): pass`), so restyling never means touching
Python drawing code.

## Package layout

```
src/snapgrade/
├── app.py                    # QApplication bootstrap / entry point
├── ui/                        # desktop UI — theming, reusable widgets, screens
├── sheets/                     # SheetGeometry, SheetSpec/IdentitySpec/CorrectionMatrix,
│                                 SheetMockupRenderer, pdf_export, QR/barcode codecs
└── grading/                     # SheetGrader, CodeReader, BubbleClassifier, results

src/sheet-formats/                # design-review scripts:
├── render_mockups.py               # writes sheet PNGs to images/
├── export_pdfs.py                   # images/ -> pdfs/: one PDF per sheet + combined.pdf
├── grade_debug_marks.py              # runs SheetGrader against images/debug-marks.png
├── images/                            # rendered sheet PNGs
└── pdfs/                               # per-sheet PDFs + combined.pdf
```

## Tech stack

| Concern | Library |
|---|---|
| Desktop UI | PySide6 |
| Icons | qtawesome |
| OMR / barcode decoding | OpenCV, pyzbar |
| Sheet generation (QR/barcode) | qrcode, python-barcode |
| Print-ready PDF export | ReportLab |
| Excel import/export | openpyxl *(coming)* |
| Packaging | uv |
