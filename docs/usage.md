# Usage Guide

The end-to-end workflow, screen by screen — everything below is live: Generate and
Grade both drive the real sheet-rendering and OMR pipeline, not a mockup. See the
README's [Roadmap](../README.md#roadmap) for what's still ahead (real deskew for
photographed sheets, multi-select answers).

## 1. Generate answer sheets

Open the **Generate** screen and choose a mode:

- **Anonymous** — fill in the exam details (school, exam name, instructions, question
  count, options per question) and generate. Each sheet gets a sequential ID (e.g.
  `1001`, `1002`, ...) encoded in its barcode — no student data involved at all.
- **Roster** — import a student list (Excel) first. One sheet per student is generated,
  prefilled with their name/ID, with the barcode encoding their student ID instead of a
  sequential count.

Either way, the output is a print-ready PDF: a header with the school/exam name, the
identity barcode and metadata QR, a "how to mark" legend, and the bubble grid itself —
sized and laid out automatically from the question/option counts (see
[Architecture](architecture.md#sheet-layout-fixed-cells-never-shrunk) for how that
sizing works).

![Generate screen](screenshots/generate.png)

## 2. Print, administer, collect

Print the generated sheets, run the exam, collect the filled-in sheets. No special
paper or hardware required — a laser/inkjet printer and a normal scanner or phone
camera are enough.

## 3. Grade

Open the **Grade** screen:

1. Upload the **correction matrix** — an Excel file mapping question number to the
   correct answer letter.
2. Upload the **scanned sheets** — a folder of images or a single multi-page PDF.
3. *(Roster mode, optional)* Upload the **student roster** again here — independent of
   whichever roster was used at generation time — so detected student IDs get matched
   back to names/classes in the final export.
4. Run grading.

Each sheet is read via its barcode (identity) and QR (expected question/option layout),
every bubble is classified by ink-fill ratio, and each question resolves to answered,
blank, or — if more than one option reads as filled — flagged ambiguous for manual
review rather than guessed at. See
[Architecture](architecture.md#omr-how-a-filled-in-sheet-becomes-a-score) for the full
detection pipeline and how its fill threshold was calibrated against real measured
data.

![Grade screen](screenshots/grade.png)

## 4. Export results

Grading writes one Excel workbook, two sheets:

- **`Summary`** — one row per graded sheet: student ID, name (if a roster was
  supplied), total filled/blank/flagged-ambiguous counts, and total correct + score %
  if a correction matrix was used.
- **`Detail`** — one row per sheet, one column per question, holding the detected
  letter(s) (blank if unanswered, multiple letters like `"AD"` if ambiguous) — colored
  green/red per question automatically when a correction matrix was supplied.

The same `Summary` numbers also populate the results table in the Grade screen itself,
so you can sanity-check a batch before opening the spreadsheet. Any sheet whose
barcode/QR couldn't be read is skipped and counted separately rather than aborting the
whole batch.

---

For the reasoning behind these design choices — the sheet-layout algorithm, the OMR
fill-threshold calibration, why identity and metadata live in two separate codes — see
[Architecture](architecture.md).
