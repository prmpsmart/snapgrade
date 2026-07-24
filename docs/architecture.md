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

## Excel I/O: roster, correction matrix, results

Three separate surfaces, each a thin Excel reader/writer over data types that already
exist elsewhere — none of them introduce new domain concepts of their own:

- **Roster import** (`load_roster`, [`sheets/roster.py`](../src/snapgrade/sheets/roster.py))
  reads `Student ID` / `Name` / `Class` into a list of `IdentitySpec`s — the same type
  `SheetMockupRenderer` already takes, so a roster feeds Generate with no adapter layer.
- **Correction-matrix import** (`CorrectionMatrix.from_excel`,
  [`sheets/specs.py`](../src/snapgrade/sheets/specs.py)) reads `Question` / `Answer`
  into the same `CorrectionMatrix` shape `SheetGrader.grade()` already accepts from a
  plain dict — the Excel path is a second constructor, not a second type.
- **Results export** (`export_results`,
  [`grading/export.py`](../src/snapgrade/grading/export.py)) writes a batch of
  `GradingResult`s to one workbook, two sheets:

  | Sheet | Shape |
  |---|---|
  | `Summary` | one row per graded sheet: `Student ID`, `Name`, `Total Filled`, `Flagged (Ambiguous)`, `Total Blank`, `Total Questions`, plus `Total Correct`/`Score %` *if* a correction matrix was supplied |
  | `Detail` | one row per graded sheet, one column per question (`Q1`...`Qn`); each cell holds the detected letter(s) — empty if blank, one letter if answered, multiple (e.g. `"AD"`) if ambiguous |

All three column headers are Title Case with spaces deliberately — these are files a
teacher opens directly in Excel, not a data interchange format for another program.

`Detail` cells are colored using Excel's standard "good"/"bad" fill colors — green for
a correct answer, red for a wrong one — but only when a correction matrix was supplied,
and only for `ANSWERED` questions; `BLANK`/`AMBIGUOUS` cells stay uncolored, since
there's no single answer to judge either way. Rendering an ambiguous cell as `"AD"`
rather than leaving it blank needed to know which options were filled, not just that
more than one was — so `QuestionResult` carries a `filled: list[OptionLetter]` field
(the same list `SheetGrader` already computes internally to decide `AMBIGUOUS` vs
`ANSWERED`) instead of re-deriving fill decisions — and re-implementing the 0.8
threshold — in the export layer.

`debug-marks.png`'s original three marks (Q17 answered, Q3/Q9 blank) never actually
exercised the `AMBIGUOUS` path — Q17's second mark is *crossed*, not filled, so it
correctly resolves to a single clean answer. A fourth mark (Q25: both A and B filled)
was added specifically so the ambiguous-cell rendering has a real fixture behind it,
not just code that looks right — see `export_debug_results.py`.

## Wiring the UI to the engines

`GenerateScreen`/`GradeScreen` ([`ui/screens/`](../src/snapgrade/ui/screens/)) call the
packages above directly from their primary-action buttons — no separate service layer.
A few decisions fell out of actually doing this, not just calling a function on click:

- **Scanned PDFs get rasterized, not just scanned images.** `ScanSourceField` accepts
  either a folder of images or a single PDF, so grading needed a PDF → per-page-image
  step that didn't exist before (`load_scan_images`,
  [`grading/scan_source.py`](../src/snapgrade/grading/scan_source.py), via
  `pypdfium2`). It rasterizes at exactly 150 DPI and forces the output to
  `SheetGeometry.PAGE_W`×`PAGE_H` — "A4 @ 150dpi" is literally what those constants
  mean, and `pdf_export.py` stretches the rendered image to fill a physical A4 page, so
  rasterizing back at that same DPI reproduces the exact pixel grid the grader expects.
  `pypdfium2` over the more commonly-reached-for PyMuPDF specifically to avoid an AGPL
  dependency in a repo with no license file of its own.
- **Exam header text stopped being cosmetic.** The Generate form always had School
  name/Exam name/Instructions fields, but `SheetMockupRenderer` used to hardcode that
  text as class constants. `ExamDetails` ([`sheets/specs.py`](../src/snapgrade/sheets/specs.py))
  makes it a real constructor argument (defaulting to the old hardcoded strings, so
  every caller that doesn't pass one is unaffected).
- **Form state survives a restart.** `GenerateFormState`/`GradeFormState`
  ([`ui/settings.py`](../src/snapgrade/ui/settings.py)) serialize every field to JSON
  under `~/.snapgrade/`, loaded once when a screen is built and saved right before its
  primary action runs — not on every keystroke, not on window close. Both are plain
  dataclasses over a shared `FormState.load()`/`.save()` base that tolerates a
  missing/outdated file by falling back to defaults, so an older settings file from a
  previous version can never crash startup.
- **One bad sheet doesn't fail a whole grading batch.** Each image is graded in its own
  `try/except CodeDecodeError`; an unreadable sheet is skipped and counted, and the
  batch continues — reported as "18/20 graded, 2 unreadable" rather than aborting on
  the first bad scan.
- **The Excel `Summary` row logic isn't duplicated in the UI.** The Grade screen's
  results table needs the exact same per-sheet tallies (`Total Filled`, `Flagged`,
  `Total Correct`, `Score %`, ...) as the `Summary` Excel sheet. Both now call one
  function — `summarize()` → `SummaryRow`
  ([`grading/results.py`](../src/snapgrade/grading/results.py)) — instead of computing
  the same counts twice and risking them drifting apart.
- **Execution is synchronous, deliberately.** A `QApplication.setOverrideCursor` +
  disabled button during the call is the whole responsiveness story — no `QThread`.
  Batches here are small enough (tens–low hundreds of sheets) that this is simpler and
  easier to reason about than threading, at the cost of a briefly frozen UI on a large
  batch.

## Theming: one token set, one template, five looks

The desktop UI's five themes (`src/snapgrade/ui/theme.py`) all render from a single QSS
`string.Template`, filled in with a different `ThemeTokens` dataclass per theme. Adding
a sixth theme is a new set of color values, not a new stylesheet to hand-maintain —
and every widget in `src/snapgrade/ui/widgets/` is a thin class that exists purely as a
QSS selector target (`class Card(QFrame): pass`), so restyling never means touching
Python drawing code.

Two details that only show up once a screen is running for real, not in a quick visual
check:

- **The app's theme, never the OS's.** Qt6 auto-adapts unstyled widget chrome (a
  `QScrollArea`'s viewport, in particular) to the OS's light/dark appearance
  independently of the app's own QSS — so on a dark-mode system, the light Paper theme
  still showed dark patches wherever the stylesheet didn't explicitly reach.
  `ThemeManager.apply()` pins `QGuiApplication.styleHints().setColorScheme()` to the
  *theme's* own `is_dark` flag, not the OS setting, so every widget follows the app's
  chosen theme only.
- **Every screen's content is scrollable.** `GenerateScreen`/`GradeScreen` wrap their
  actual content in a `QScrollArea` rather than laying it directly in the screen widget,
  so a smaller window scrolls instead of compressing every field into an unusable
  height. The scroll area's inner content widget is named `#screenViewport` — the same
  selector `AppShell`'s screen stack already used — so it picks up the existing
  `background-color: $bg` rule instead of needing new QSS.

## Package layout

```
src/snapgrade/
├── app.py                    # QApplication bootstrap / entry point
├── ui/                        # theming, reusable widgets, screens (wired to the engines), settings.py (form-state persistence)
├── sheets/                     # SheetGeometry, SheetSpec/IdentitySpec/ExamDetails/CorrectionMatrix,
│                                 SheetMockupRenderer, pdf_export, roster import, QR/barcode codecs
└── grading/                     # SheetGrader, CodeReader, BubbleClassifier, scan_source (PDF/image loading),
                                    results (incl. summarize/SummaryRow), Excel export

src/sheet-formats/                # design-review scripts:
├── render_mockups.py               # writes sheet PNGs to images/
├── export_pdfs.py                   # images/ -> pdfs/: one PDF per sheet + combined.pdf
├── grade_debug_marks.py              # runs SheetGrader against images/debug-marks.png
├── build_excel_fixtures.py            # writes sample roster.xlsx + correction_matrix.xlsx to excel/
├── export_debug_results.py             # grades debug-marks.png, writes excel/results.xlsx
├── images/                              # rendered sheet PNGs
├── pdfs/                                 # per-sheet PDFs + combined.pdf
└── excel/                                 # sample roster/correction-matrix/results workbooks
```

## Tech stack

| Concern | Library |
|---|---|
| Desktop UI | PySide6 |
| Icons | qtawesome |
| OMR / barcode decoding | OpenCV, pyzbar |
| Sheet generation (QR/barcode) | qrcode, python-barcode |
| Print-ready PDF export | ReportLab |
| Scanned-PDF rasterization | pypdfium2 |
| Excel import/export | openpyxl |
| Packaging | uv |
